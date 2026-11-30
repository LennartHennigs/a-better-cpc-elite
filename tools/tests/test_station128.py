#!/usr/bin/env python3
"""Stage the space station close up and turning in the 128K build and save frames, to look at the stock distortion of big hulls (docs/_todo_notes.md, "Line plotter overshoot").

usage (from work/xray, absolute script path):
  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_station128.py disk/elite128.dsk OUTDIR [Z]
Boots the disk, starts a commander, launches, and at a handleEntitys stop in flight empties the ship slots, spawns the station (type 0) straight ahead at z = Z (default &200), writes
its orientation (nose towards us, roof up, side right; 16-bit sign-magnitude, &6000 is 1.0), speed 0, roll rate 5 (`ix+29`), pins the planet and sun, then saves ten pictures three
frames apart: OUTDIR/stn_00.png ... A look, not a pass/fail test (the picture of a turning station changes with the frame count; run the direct build and the bitmap build and compare by eye).
Symbols come from work/elite128/c128.sym (labels below &A000 are the same with DIRECT_DRAW on and off).
"""
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from symfile import read_sym      # noqa: E402

sym = read_sym(ROOT / "work/elite128/c128.sym", "handleEntitys", "cleanShipSlots", "lookforFreeSlot", "spawnShip", "setDirectionofEntity", "movementspeed", "posDataPlanet", "posDataSun")
TRAP = 0x9F00
DISK, OUT = sys.argv[1], Path(sys.argv[2])
Z = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x200
OUT.mkdir(parents=True, exist_ok=True)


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

            async def tap(key, hold=0.25, after=2.5):
                await c("key_press", {"key": key})
                await c("run", {"max_us": int(hold * 1e6), "timeout_s": 120})
                await c("key_release", {"key": key})
                await c("run", {"max_us": int(after * 1e6), "timeout_s": 120})

            async def call(addr, **regs):
                sp = (await c("registers_get"))["sp"] - 2
                await c("memory_write", {"address": sp, "data": "%02X %02X" % (TRAP & 255, TRAP >> 8)})
                await c("registers_set", {"values": {"sp": sp, "pc": addr, **regs}})
                return await c("run", {"max_us": 2_000_000, "timeout_s": 60})

            async def frames(n):
                bp = (await c("breakpoint_add", {"address": sym["handleEntitys"], "kind": "pc"}))["id"]
                for _ in range(n):
                    rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
                    assert isinstance(rep, dict) and rep.get("reason") == "breakpoint", rep
                await c("breakpoint_remove", {"breakpoint_id": bp})

            await c("disk_insert", {"drive": "A", "path": DISK})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            await c("type_text", {"text": 'RUN"ELITE128\n', "wait": False})
            await c("run", {"max_us": 30_000_000, "timeout_s": 120})
            await tap("n", 1.4, 6)
            await tap("space", 1.4, 10)
            await tap("1", 1.4, 14)           # launch
            fid = (await c("breakpoint_add", {"address": sym["handleEntitys"], "kind": "pc"}))["id"]
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert isinstance(rep, dict) and rep.get("reason") == "breakpoint", rep
            saved = await c("registers_get")
            trap = (await c("breakpoint_add", {"address": TRAP, "kind": "pc"}))["id"]
            await call(sym["cleanShipSlots"])
            await call(sym["lookforFreeSlot"])
            ix = (await c("registers_get"))["ix"]
            await call(sym["spawnShip"], a=0, ix=ix)
            ix = (await c("registers_get"))["ix"]
            await c("memory_write", {"address": ix, "data": "00 00 00 00 00 00 %02X %02X 00" % (Z & 255, Z >> 8)})
            await c("memory_write", {"address": ix + 27, "data": "00"})
            await call(sym["setDirectionofEntity"], ix=ix)
            await c("memory_write", {"address": ix + 9, "data": "00 00 00 00 00 E0  00 00 00 60 00 00  00 60 00 00 00 00"})
            await c("memory_write", {"address": ix + 29, "data": "05"})
            await c("memory_write", {"address": sym["movementspeed"], "data": "00"})
            await c("memory_write", {"address": sym["posDataPlanet"], "data": "00 00 00 00 00 00 2E 74 01"})
            await c("memory_write", {"address": sym["posDataSun"], "data": "27 08 01 2A 4D 8F C4 94 85"})
            await c("breakpoint_remove", {"breakpoint_id": trap})
            await c("breakpoint_remove", {"breakpoint_id": fid})
            await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc", "af_", "bc_", "de_", "hl_") if k in saved}})
            await frames(2)
            for k in range(10):
                await c("screen_image", {"path": str(OUT / f"stn_{k:02d}.png")})
                await frames(3)
    print("CAPTURED")


asyncio.run(main())
