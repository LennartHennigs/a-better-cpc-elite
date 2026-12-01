#!/usr/bin/env python3
"""64K docking approach: is there an empty frame between the last picture of the station and the docking tunnel? The 64K side of tools/tests/test_dock128.py (a measurement first, see TODO.md).

usage (from work/xray, absolute script path):
  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_dock64.py [en|de|fr] [margin] [SPEED]
Starts from output/firebird_in_flight.sna on disk/Elite_UK_Firebird_cracked_trainer.dsk (the stock English game just launched; de and fr: tools/tests/snap_flight64.py; `margin`: the -DEXACT_CLIP -DDOCK_MARGIN bytes are written into memory first). Stages the station straight ahead (nose towards us, roof up, no roll),
sets the player's speed (default 30) and runs frame by frame. The frame is complete when `transferBuffertoScreen` is entered (the view is drawn in the buffer at &A000, 64 bytes per line); at
each such stop the station's z and the number of pixels of pen 2 or 3 in the view (the wireframe sets the high plane bit; stars and the crosshair do not) are printed; `EnterStation` is watched
with a breakpoint. The wireframe adds only about 200 pixels to the 6330 of the empty view (label and frame), so a frame counts as EMPTY at 6340 pixels or less. Prints `ALL OK` when no frame between the start and the entry is empty, else `FAIL`
and the number of empty frames (measured 2026-11-30 on the stock disk at speed 30: two, at z &C8 and &AE; the last frame with the station starts at z &E2).
Saves output/dock64_docked.png after the tunnel (look at it).
"""
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from symfile import assemble      # noqa: E402
sys.path.insert(0, str(ROOT / "tools/tests"))
from patch64 import flag_patch, lang_setup      # noqa: E402

LANG = next((a for a in sys.argv[1:] if a in ("en", "de", "fr")), "en")
TREE, DISK, SNA = lang_setup(LANG)
L = assemble(ROOT / TREE / "commonxx.asm")[0]      # the default build has the stock addresses
PATCH = flag_patch(ROOT, TREE, ["-DEXACT_CLIP", "-DDOCK_MARGIN"]) if "margin" in sys.argv[1:] else []      # with `margin`: the bytes of the build with the docking margin are written into the snapshot
SYM = {n: L[n] for n in ("handleEntitys", "cleanShipSlots", "lookforFreeSlot", "spawnShip", "setDirectionofEntity", "movementspeed", "posDataPlanet", "posDataSun", "EnterStation",
                         "transferBuffertoScreen")}
TRAP = 0x9F00
SPEED = next((int(a, 0) for a in sys.argv[1:] if a.isdigit()), 30)
Z0 = 0x0600
MAXFRAMES = 80
EMPTY = 6340      # pixels of the empty view (6330) plus a little


def station_pixels(buf):
    """pixels of pen 2 or 3 (the hi plane bit set) in the view (columns 9-245, rows 1-125) of the buffer at &A000 (y * 64 + byte column)"""
    n = 0
    for y in range(1, 126):
        for xb in range(2, 62):
            b = buf[y * 0x40 + xb]
            for p in range(4):
                if b & (0x80 >> p) and 9 <= xb * 4 + p <= 245:
                    n += 1
    return n


async def main():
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

            await c("disk_insert", {"drive": "A", "path": DISK})
            await c("sna_load", {"path": SNA})
            for addr, data in PATCH:
                await c("memory_write", {"address": addr, "data": " ".join("%02X" % b for b in data)})
            await c("run", {"max_us": 1_000_000, "timeout_s": 60})
            fid = (await c("breakpoint_add", {"address": SYM["handleEntitys"], "kind": "pc"}))["id"]
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert rep.get("reason") == "breakpoint", rep
            saved = await c("registers_get")
            trap = (await c("breakpoint_add", {"address": TRAP, "kind": "pc"}))["id"]
            await call(SYM["cleanShipSlots"])
            await call(SYM["lookforFreeSlot"])
            ix = (await c("registers_get"))["ix"]
            await call(SYM["spawnShip"], a=0, ix=ix)
            ix = (await c("registers_get"))["ix"]
            await c("memory_write", {"address": ix, "data": "00 00 00 00 00 00 %02X %02X 00" % (Z0 & 255, Z0 >> 8)})
            await c("memory_write", {"address": ix + 27, "data": "00"})
            await call(SYM["setDirectionofEntity"], ix=ix)
            await c("memory_write", {"address": ix + 9, "data": "00 00 00 00 00 E0  00 00 00 60 00 00  00 60 00 00 00 00"})
            await c("memory_write", {"address": ix + 28, "data": "00 00 00"})
            flags = (await rd(ix + 38, 1))[0]
            await c("memory_write", {"address": ix + 38, "data": "%02X" % (flags | 0x04)})      # bit 2: the station
            await c("memory_write", {"address": SYM["movementspeed"], "data": "%02X" % SPEED})
            await c("memory_write", {"address": SYM["posDataPlanet"], "data": "00 FF 80  00 00 00  B6 7C 01"})
            await c("memory_write", {"address": SYM["posDataSun"], "data": "27 08 01 2A 4D 8F C4 94 85"})
            await c("breakpoint_remove", {"breakpoint_id": trap})
            await c("breakpoint_remove", {"breakpoint_id": fid})
            await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc", "af_", "bc_", "de_", "hl_") if k in saved}})
            for addr in (SYM["EnterStation"], SYM["handleEntitys"], SYM["transferBuffertoScreen"]):
                await c("breakpoint_add", {"address": addr, "kind": "pc"})
            log = []
            entered, z, frame = None, 0, -1
            for _ in range(3 * MAXFRAMES):
                rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
                assert isinstance(rep, dict) and rep.get("reason") == "breakpoint", rep
                pc = (await c("registers_get"))["pc"]
                if pc == SYM["EnterStation"]:
                    entered = frame
                    break
                if pc == SYM["handleEntitys"]:
                    frame += 1
                    zb = await rd(ix + 6, 2)
                    z = zb[0] | zb[1] << 8
                elif pc == SYM["transferBuffertoScreen"]:
                    px = station_pixels(await rd(0xA000, 0x2000))
                    log.append((frame, z, px))
                    print(f"frame {frame:2d}: station z &{z:04X}, station pixels {px}", flush=True)
            if entered is not None:
                await c("run", {"max_us": 20_000_000, "timeout_s": 120})
                await c("screen_image", {"path": "output/dock64_docked.png"})
    print("entered the station at frame", entered)
    empty = [(f, z) for f, z, px in log[1:] if px <= EMPTY]
    print("empty frames:", ", ".join(f"{f} (z &{z:04X})" for f, z in empty) or "none")
    ok = entered is not None and len(log) > 6 and not empty
    print("ALL OK" if ok else "FAIL")
    sys.exit(0 if ok else 1)


asyncio.run(main())
