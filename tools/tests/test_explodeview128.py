#!/usr/bin/env python3
"""A particle explosion belongs to the view it happened in (128K, explode.asm: the signature in ix+10 carries the view): a cloud started in the front view must not show in the rear view.

usage (from work/xray, absolute script path):  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_explodeview128.py [TYPE]
Needs output/flight128.sna of the current build and disk/elite128.dsk. Two runs from the same snapshot, a control (the ship stays alive) and a kill (bit 4 of ix+32 and energy &FF, as test_explode128.py does),
both in the front view with the ship at the upper right. Checks: in the kill run the cloud shows in the front view (at least 12 pen 0 pixels more in the upper right of the view than before the kill); then
the view is switched to the rear (Viewdirection = 1) for two frames and the pen 0 pixels of the same quadrant must equal the control's (within 3): the cloud is not drawn there; back in the front view
the cloud is there again (at least 12 more than the control). Prints ALL OK.
"""
import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from symfile import read_sym      # noqa: E402

SYM = read_sym(os.environ.get("SYM128", ROOT / "work/elite128/c128.sym"), "handleEntitys", "lookforFreeSlot", "spawnShip", "setDirectionofEntity", "mxFlightDraw", "Viewdirection")
TRAP = 0x9F00
TYPE = int(sys.argv[1], 0) if len(sys.argv) > 1 else 11
X, Y, Z = 0x0180, 0x00C0, 0x0400
FRAMES = 20
VIEW = int(os.environ.get("VIEW", "0"))      # 0 front, 1 rear: the ships are put behind the player (z sign set) and the picture is mirrored left to right
PICTURE_FRAME = 2
X, Y, Z = 0x0180, 0x00C0, 0x0400
QUAD = (1, 1)      # (right, up): the screen quadrant of the ship and its cloud


def pen0_quadrants(screen):
    """pixels of pen 0 in the view (columns 9-245, rows 1-125), counted as {(right, up): n}; the screen layout is &4000 + (y & 7) * &800 + (y >> 3) * &40 + byte column"""
    n = {(r, u): 0 for r in (0, 1) for u in (0, 1)}
    for y in range(1, 126):
        base = (y & 7) * 0x800 + (y >> 3) * 0x40
        for xb in range(2, 62):
            b = screen[base + xb]
            for p in range(4):
                if not b & (0x88 >> p):
                    x = xb * 4 + p
                    if 9 <= x <= 245:
                        n[(int(x >= 128), int(y < 64))] += 1
    return n


async def run(kill):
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

            async def rd(addr, n):
                out = b""
                while n > 0:
                    k = min(n, 4096)
                    out += bytes.fromhex((await c("memory_read", {"address": addr, "length": k}))["hex"])
                    addr, n = addr + k, n - k
                return out

            async def frames(n):
                for _ in range(n):
                    await c("run_until", {"address": SYM["handleEntitys"], "max_us": 5_000_000})

            async def count():
                """the pen 0 pixels of the frame drawn so far (stops at mxFlightDraw, where the cloud is already in the draw bank): the upper right quadrant"""
                await c("run_until", {"address": SYM["mxFlightDraw"], "max_us": 5_000_000})
                return pen0_quadrants(await rd(0x4000, 0x4000))[QUAD]

            await c("disk_insert", {"drive": "A", "path": os.environ.get("DISK128", "disk/elite128.dsk")})
            await c("sna_load", {"path": os.environ.get("SNA", "output/flight128.sna")})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            await c("breakpoint_add", {"address": SYM["handleEntitys"], "kind": "pc"})
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert rep.get("reason") == "breakpoint", rep
            saved = await c("registers_get")
            await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
            await c("memory_write", {"address": 0x1C2F, "data": "00 FF 80  00 00 00  B6 7C 01"})      # planet far to the left
            await c("memory_write", {"address": SYM["Viewdirection"], "data": "00"})
            await call(SYM["lookforFreeSlot"])
            ix = (await c("registers_get"))["ix"]
            await call(SYM["spawnShip"], a=TYPE, ix=ix)
            ix = (await c("registers_get"))["ix"]
            for off, val in ((0, X & 255), (1, X >> 8), (2, 0), (3, Y & 255), (4, Y >> 8), (5, 0), (6, Z & 255), (7, Z >> 8), (8, 0), (27, 0), (37, 0x7F)):
                await c("memory_write", {"address": ix + off, "data": "%02X" % val})
            flag = (await c("memory_read", {"address": ix + 32, "length": 1}))["hex"]
            await c("memory_write", {"address": ix + 32, "data": "%02X" % (int(flag, 16) & ~0xC0)})
            await call(SYM["setDirectionofEntity"], ix=ix)
            await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc", "af_", "bc_", "de_", "hl_") if k in saved}})
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            await frames(1)
            before = await count()
            await frames(1)
            if kill:
                flag = int((await c("memory_read", {"address": ix + 32, "length": 1}))["hex"], 16)
                await c("memory_write", {"address": ix + 32, "data": "%02X" % (flag | 0x10)})
                await c("memory_write", {"address": ix + 34, "data": "FF"})
            await frames(2)
            front = await count()
            await c("memory_write", {"address": SYM["Viewdirection"], "data": "01"})      # the rear view
            await frames(2)
            rear = await count()
            await c("memory_write", {"address": SYM["Viewdirection"], "data": "00"})      # and back
            await frames(1)
            back = await count()
            return before, front, rear, back


async def main():
    ctl = await run(False)
    kil = await run(True)
    print("control (before, front, rear, back):", ctl)
    print("kill    (before, front, rear, back):", kil)
    checks = [("the cloud shows in the front view", kil[1] - ctl[1] >= 12),
              ("no cloud in the rear view", abs(kil[2] - ctl[2]) <= 3),
              ("the cloud is back in the front view", kil[3] - ctl[3] >= 12)]
    for name, ok in checks:
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
    good = all(ok for _, ok in checks)
    print("ALL OK" if good else "FAIL")
    sys.exit(0 if good else 1)


asyncio.run(main())
