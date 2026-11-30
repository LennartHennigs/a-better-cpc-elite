#!/usr/bin/env python3
"""128K docking approach: no empty frame between the last picture of the station and the docking tunnel. NOT in `run_all.py`: it FAILS today, the gap is a known open item (TODO_128K.md). A first fix (docking in the frame that accepts the approach, a call at the end of `handleEntitys`) passed this test but left the first docked screen corrupted in play (reverted 2026-11-30), so after any change also look at output/dock128_docked.png.

usage (from work/xray, absolute script path):
  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_dock128.py [SPEED]
Needs output/flight128.sna (tools/tests/test_flight128.py 3) and disk/elite128.dsk. Stages the station straight ahead (nose towards us, roof up, side right, no roll: the slot faces the
player), sets the player's speed (default 30) and runs frame by frame. At each frame the station's z and the
number of pixels of pen 2 or 3 in the view (the station; stars and the crosshair are pen 0; the empty view has about 6300 for the label and the frame) are printed; `EnterStation` is watched
with a breakpoint. The last frame drawn before the game enters the station must still show the station: at least 80% of the pixels of the best of the five frames before it. The sequence
used to be slot filling the view, one empty frame with stars (the station already too close to draw, the collision test accepting the approach in the same frame), tunnel.
Prints `ALL OK` or `FAIL`; saves output/dock128_docked.png (look at it: the pixel count does not see a corrupted dashboard).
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
from symfile import assemble, read_sym      # noqa: E402

SYM = read_sym(os.environ.get("SYM128", ROOT / "work/elite128/c128.sym"), "handleEntitys", "cleanShipSlots", "lookforFreeSlot", "spawnShip", "setDirectionofEntity", "movementspeed",
               "posDataPlanet", "posDataSun", "mxFlightDraw")
C2 = assemble(ROOT / "src/elite128/common2x.asm")[0]      # bank 7 labels (c128.sym has only the ones commonxx.asm uses)
TRAP = 0x9F00
SPEED = int(sys.argv[1], 0) if len(sys.argv) > 1 else 30
Z0 = 0x0600
MAXFRAMES = 80


def station_pixels(screen):
    """pixels of pen 2 or 3 (the hi plane bit set) in the view (columns 9-245, rows 1-125); the screen layout is &4000 + (y & 7) * &800 + (y >> 3) * &40 + byte column"""
    n = 0
    for y in range(1, 126):
        base = (y & 7) * 0x800 + (y >> 3) * 0x40
        for xb in range(2, 62):
            b = screen[base + xb]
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

            await c("disk_insert", {"drive": "A", "path": os.environ.get("DISK128", "disk/elite128.dsk")})
            await c("sna_load", {"path": os.environ.get("SNA", "output/flight128.sna")})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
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
            await c("memory_write", {"address": ix + 28, "data": "00 00 00"})      # no roll, no pitch: the orientation stays as written
            flags = (await rd(ix + 38, 1))[0]
            await c("memory_write", {"address": ix + 38, "data": "%02X" % (flags | 0x04)})      # bit 2: the station (spawnShip gives it none, so the collision test would only hurt the player)
            await c("memory_write", {"address": SYM["movementspeed"], "data": "%02X" % SPEED})
            await c("memory_write", {"address": SYM["posDataPlanet"], "data": "00 FF 80  00 00 00  B6 7C 01"})      # the planet far to the left: no disc fills the view behind the station
            await c("memory_write", {"address": SYM["posDataSun"], "data": "27 08 01 2A 4D 8F C4 94 85"})
            await c("breakpoint_remove", {"breakpoint_id": trap})
            await c("breakpoint_remove", {"breakpoint_id": fid})
            await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc", "af_", "bc_", "de_", "hl_") if k in saved}})
            for addr in (C2["EnterStation"], SYM["handleEntitys"], SYM["mxFlightDraw"]):
                await c("breakpoint_add", {"address": addr, "kind": "pc"})
            log = []      # (frame, z, station pixels) of each drawn frame
            entered, z, frame = None, 0, -1
            for _ in range(3 * MAXFRAMES):
                rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
                assert isinstance(rep, dict) and rep.get("reason") == "breakpoint", rep
                pc = (await c("registers_get"))["pc"]
                if pc == C2["EnterStation"]:
                    entered = frame
                    break
                if pc == SYM["handleEntitys"]:      # the start of a frame: where the station is
                    frame += 1
                    zb = await rd(ix + 6, 2)
                    z = zb[0] | zb[1] << 8
                elif pc == SYM["mxFlightDraw"]:      # the frame is drawn (in the draw bank at &4000)
                    px = station_pixels(await rd(0x4000, 0x4000))
                    log.append((frame, z, px))
                    print(f"frame {frame:2d}: station z &{z:04X}, station pixels {px}", flush=True)
            if entered is not None:      # let the tunnel and the docked screen finish: the first docked picture (and its dashboard area) must be clean
                await c("run", {"max_us": 20_000_000, "timeout_s": 120})
                await c("screen_image", {"path": "output/dock128_docked.png"})
    print("entered the station at frame", entered)
    ok = entered is not None and len(log) > 6 and log[-1][2] >= 0.8 * max(px for _, _, px in log[-6:-1])
    print("ALL OK" if ok else "FAIL")
    sys.exit(0 if ok else 1)


asyncio.run(main())
