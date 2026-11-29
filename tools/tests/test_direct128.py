#!/usr/bin/env python3
"""DIRECT_DRAW (128K, src/elite128/direct_draw.asm, fillhull.asm) in cpcxray, from output/flight128.sna (test_flight128.py 3).

usage (from work/xray, absolute script path):  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_direct128.py
Four checks, `ALL OK` at the end:
  1. scrRowAddr: the screen address of every pixel line 0-127 against &4000 + (y & 7) * &800 + (y >> 3) * &40, BC kept.
  2. plotYStep, patched for a step down and for a step up the way manipulate_drawroutine1/2 do it: every line and some columns; the step stays on line 127 (down) and on line 0 (up).
  3. The hull fill after what docking, launch and the dashboard stash do to &A600-&BFFF: a Cobra is on screen, the tables, the record buffer and the module are overwritten, and the
     ship comes back (fillFetch reinstalls them: signature bytes at DD_FILLEDB and the first byte of the module) with about the same number of drawn pixels.
  4. dbWaitLatch: with the latch set it returns within 8 interrupts and the vsync interrupt has cleared it.
Runs in well under a minute.
Skips with `ALL OK (skipped: ...)` when the disk was not built with DIRECT_DRAW.
"""
import asyncio
import json
import re
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
CONFIG = (ROOT / "src/elite128/config.inc").read_text()
if not re.search(r"^\s*DEFINE DIRECT_DRAW\b", CONFIG, re.M):
    print("ALL OK (skipped: config.inc does not define DIRECT_DRAW)")
    sys.exit(0)

inc = {}
for m in re.finditer(r"^(DD_\w+)\s+equ\s+([^;\n]+)", (ROOT / "src/elite128/direct_draw.inc").read_text(), re.M):      # NAME equ number or NAME + number
    inc[m.group(1)] = eval(m.group(2), {}, dict(inc))
sys.path.insert(0, str(ROOT / "tools"))
from symfile import read_sym      # noqa: E402

sym = read_sym(ROOT / "work/elite128/c128.sym", "handleEntitys", "cleanShipSlots", "lookforFreeSlot", "spawnShip", "setDirectionofEntity", "dbPend", "dbWaitLatch")
DISK = "disk/elite128.dsk"
SNA = "output/flight128.sna"
TRAP = 0x9F00
FRAME = sym["handleEntitys"]


def want(y):
    return 0x4000 + (y & 7) * 0x800 + (y >> 3) * 0x40


def view_pixels(sna):
    """bytes of the 8 scan-line blocks' view rows (rows 0-15) in both screen banks that are not the background &0F"""
    d = Path(sna).read_bytes()
    n = 0
    for bank in (1, 3):
        b = d[0x100 + bank * 0x4000:0x100 + (bank + 1) * 0x4000]
        for blk in range(8):
            row = b[blk * 0x800:blk * 0x800 + 0x400]
            n += sum(1 for x in row if x != 0x0F)
    return n


async def main():
    ok = True
    async with stdio_client(StdioServerParameters(command="cpcxray", args=["mcp", "--config", "config/cpc6128.toml"])) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()

            async def c(n, a=None):
                x = await s.call_tool(n, a or {})
                t = "".join(getattr(i, "text", "") for i in x.content)
                try:
                    return json.loads(t)
                except ValueError:
                    return t

            async def call(addr, **regs):
                sp = (await c("registers_get"))["sp"] - 2
                await c("memory_write", {"address": sp, "data": "%02X %02X" % (TRAP & 255, TRAP >> 8)})
                await c("registers_set", {"values": {"sp": sp, "pc": addr, **regs}})
                return await c("run", {"max_us": 2_000_000, "timeout_s": 60})

            def check(name, good, detail=""):
                nonlocal ok
                print(("ok   " if good else "FAIL ") + name + (("  " + detail) if detail else ""), flush=True)
                ok = ok and good

            await c("disk_insert", {"drive": "A", "path": DISK})
            await c("sna_load", {"path": SNA})
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            fid = (await c("breakpoint_add", {"address": FRAME, "kind": "pc"}))["id"]
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert isinstance(rep, dict) and rep.get("reason") == "breakpoint", rep
            saved = await c("registers_get")
            trap = (await c("breakpoint_add", {"address": TRAP, "kind": "pc"}))["id"]

            # 1. scrRowAddr
            bad = []
            for y in range(128):
                await call(inc["DD_SCRROW"], af=y << 8, bc=0x1234)
                g = await c("registers_get")
                if g["hl"] != want(y) or g["bc"] != 0x1234:
                    bad.append(y)
            check("scrRowAddr, 128 lines", not bad, f"wrong lines: {bad[:8]}" if bad else "")

            # 2. plotYStep, patched like manipulate_drawroutine1/2 (opcode bytes C6/D6 add/sub, 24/25 inc/dec h)
            for name, ops, ydelta in (("down", (0xC6, 0xC6, 0x24), 1), ("up", (0xD6, 0xD6, 0x25), -1)):
                for addr, v in zip((inc["DD_YSADD8"], inc["DD_YSADD40"], inc["DD_YSINC"]), ops):
                    await c("memory_write", {"address": addr, "data": "%02X" % v})
                bad = []
                for y in range(128):
                    for x in (0, 63):
                        await call(inc["DD_YSTEP"], hl=want(y) + x)
                        got = (await c("registers_get"))["hl"]
                        ny = min(127, max(0, y + ydelta))
                        if got != want(ny) + x:
                            bad.append((y, x, got))
                check(f"plotYStep {name}, every line, 2 columns (clamped at the view edge)", not bad, f"first wrong: {bad[:2]}" if bad else "")
            await c("memory_write", {"address": inc["DD_YSADD8"], "data": "C6"})      # leave it patched for a step down: any state is valid, the next line sets it

            # 3. the hull fill after the tables and the module are overwritten
            await call(sym["cleanShipSlots"])
            await call(sym["lookforFreeSlot"])
            ix = (await c("registers_get"))["ix"]
            await call(sym["spawnShip"], a=12, ix=ix)
            ix = (await c("registers_get"))["ix"]
            await c("memory_write", {"address": ix, "data": "00 00 00 00 00 00 00 06 00"})
            await c("memory_write", {"address": ix + 27, "data": "00"})
            await c("memory_write", {"address": ix + 37, "data": "7F"})
            flag = (await c("memory_read", {"address": ix + 32, "length": 1}))["hex"]
            await c("memory_write", {"address": ix + 32, "data": "%02X" % (int(flag, 16) & ~0x40)})
            await call(sym["setDirectionofEntity"], ix=ix)
            await c("breakpoint_remove", {"breakpoint_id": trap})
            await c("breakpoint_remove", {"breakpoint_id": fid})
            await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc", "af_", "bc_", "de_", "hl_") if k in saved}})
            tmp = tempfile.mkdtemp(prefix="direct128_")
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            await c("sna_save", {"path": f"{tmp}/a.sna"})
            before = view_pixels(f"{tmp}/a.sna")
            lo, hi = inc["DD_FILLVARS"], 0xBA00
            await c("memory_write", {"address": lo, "data": "00 " * (hi - lo)})      # variables, tables, record buffer and module: a dock and a launch do this
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            sig = bytes.fromhex((await c("memory_read", {"address": inc["DD_FILLEDB"], "length": 3}))["hex"])
            end = (await c("memory_read", {"address": inc["DD_FILLEDB"] + 512, "length": 1}))["hex"]
            mod = (await c("memory_read", {"address": inc["DD_FILLMOD"], "length": 1}))["hex"]
            await c("sna_save", {"path": f"{tmp}/b.sna"})
            after = view_pixels(f"{tmp}/b.sna")
            check("hull fill tables and module reinstalled after being overwritten", sig == bytes([0x7C, 0x12, 0x1C]) and end.upper() == "C9" and mod.upper() == "21", f"signature {sig.hex()} {end} module byte {mod}")
            check("the ship is drawn again", before > 200 and abs(after - before) <= 0.2 * before, f"pixel bytes before {before}, after {after}")

            # 4. dbWaitLatch
            await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
            await c("memory_write", {"address": sym["dbPend"], "data": "01"})
            t0 = (await c("machine_status"))["clock_us"]
            await call(sym["dbWaitLatch"])
            t1 = (await c("machine_status"))["clock_us"]
            pend = (await c("memory_read", {"address": sym["dbPend"], "length": 1}))["hex"]
            check("dbWaitLatch returns within 8 interrupts and the vsync interrupt clears the latch", (t1 - t0) <= 30_000 and pend == "00", f"{(t1 - t0) / 1000:.1f} ms, dbPend {pend}")
    print("ALL OK" if ok else "FAIL")


asyncio.run(main())
