#!/usr/bin/env python3
"""128K scene capture for the direct-draw pixel diff: boots DISK, plays a fixed script and writes screenshots to OUTDIR (compare them with tools/tests/compare_scenes128.py).

usage (from work/xray, absolute script path):
  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_scenes128.py disk/elite128.dsk /scratch/scenes_on
Scenes: the docked screens (galactic and local chart, planet data, market, status, inventory: deterministic, compared pixel for pixel), then a launch and the flight: a staged Cobra, a chart
trip in flight (key 5, back with key 1: the dashboard stash at &AE00 is written and the hull fill tables are reinstalled over it) and the Cobra again, twice, to see the dashboard stay intact.
Long (several minutes of real time): start it detached. Symbols come from work/elite128/c128.sym (labels below &A000 are the same with DIRECT_DRAW on and off).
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

DISK, OUT = sys.argv[1], Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
sym = read_sym(ROOT / "work/elite128/c128.sym", "handleEntitys", "cleanShipSlots", "lookforFreeSlot", "spawnShip", "setDirectionofEntity", "movementspeed", "posDataPlanet", "posDataSun")
TRAP = 0x9F00
DOCKED = [("5", "galactic"), ("6", "local"), ("7", "data"), ("8", "market"), ("9", "status"), ("0", "inventory")]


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

            async def shot(name):
                await c("screen_image", {"path": str(OUT / f"{name}.png")})
                print("shot", name, flush=True)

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
                """run n game frames (stops at handleEntitys): the pictures of both builds then show the same game state, whatever their speed"""
                bp = (await c("breakpoint_add", {"address": sym["handleEntitys"], "kind": "pc"}))["id"]
                for _ in range(n):
                    rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
                    assert isinstance(rep, dict) and rep.get("reason") == "breakpoint", rep
                await c("breakpoint_remove", {"breakpoint_id": bp})

            async def stage_cobra(tag):
                """at a handleEntitys stop: no other ships, one still Cobra straight ahead, the player's speed 0; then run on for a few frames"""
                fid = (await c("breakpoint_add", {"address": sym["handleEntitys"], "kind": "pc"}))["id"]
                rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
                assert isinstance(rep, dict) and rep.get("reason") == "breakpoint", rep
                saved = await c("registers_get")
                trap = (await c("breakpoint_add", {"address": TRAP, "kind": "pc"}))["id"]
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
                await c("memory_write", {"address": sym["movementspeed"], "data": "00"})
                await c("memory_write", {"address": sym["posDataPlanet"], "data": "00 00 00 00 00 00 2E 74 01"})      # the planet and the sun as the launch left them (x, y, z as lo, hi, sign): their place at the stop depends on the frame count; pin it
                await c("memory_write", {"address": sym["posDataSun"], "data": "27 08 01 2A 4D 8F C4 94 85"})
                await c("breakpoint_remove", {"breakpoint_id": trap})
                await c("breakpoint_remove", {"breakpoint_id": fid})
                await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc", "af_", "bc_", "de_", "hl_") if k in saved}})
                await frames(5)
                await shot(tag)

            await c("disk_insert", {"drive": "A", "path": DISK})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            await c("type_text", {"text": 'RUN"ELITE128\n', "wait": False})
            await c("run", {"max_us": 30_000_000, "timeout_s": 120})
            await tap("n", 1.4, 6)
            await tap("space", 1.4, 10)
            await shot("docked")
            for key, name in DOCKED:
                await tap(key)
                await shot("docked_" + name)
            await tap("1", 1.4, 14)           # launch
            await shot("launch")
            await stage_cobra("flight_cobra")
            await tap("5", 0.25, 2.5)         # a chart in flight: the dashboard is saved to &AE00-&BDFF
            await shot("flight_chart")
            await tap("1", 0.25, 2.0)         # back to the front view: the dashboard is restored from the stash
            await shot("flight_back")
            await stage_cobra("flight_after_chart")      # the hull fill reinstalls its tables over the stash
            await frames(5)
            await shot("flight_after_chart2")
            await tap("2", 0.25, 2.0)         # rear view and back: no stash involved
            await tap("1", 0.25, 2.0)
            await stage_cobra("flight_after_views")
    print("CAPTURED")


asyncio.run(main())
