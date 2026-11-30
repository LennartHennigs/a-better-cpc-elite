#!/usr/bin/env python3
"""Stage the space station close up and turning in the 64K game (stock addresses) and save frames: the 64K side of tools/tests/test_station128.py.

usage (from work/xray, absolute script path):  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_station64.py OUTDIR
Starts from output/firebird_in_flight.sna on disk/Elite_UK_Firebird_cracked_trainer.dsk (the 64K game just launched), stops at handleEntitys (&5066), empties the slots, spawns the station
(type 0) at z = &200, writes its orientation (nose towards us), roll rate 5, speed 0, and saves eight pictures three frames apart: OUTDIR/s64_00.png ... A look, not a pass/fail test.
Seen 2026-11-30: wireframe edges with long diagonals to the corners of the view (the stock clipper and the 8-bit saturating projection), docs/_todo_notes.md.
"""
import asyncio, json, sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
SYM = {"handleEntitys": 0x5066, "cleanShipSlots": 0x737E, "lookforFreeSlot": 0x816B, "spawnShip": 0x80CD, "setDirectionofEntity": 0x82B8}
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
TRAP = 0x9F00
async def main():
    async with stdio_client(StdioServerParameters(command="cpcxray", args=["mcp", "--config", "config/cpc6128.toml"])) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            async def c(n, a=None):
                x = await s.call_tool(n, a or {})
                t = "".join(getattr(i, "text", "") for i in x.content)
                try: return json.loads(t)
                except ValueError: return t
            async def call(addr, **regs):
                sp = (await c("registers_get"))["sp"] - 2
                await c("memory_write", {"address": sp, "data": "%02X %02X" % (TRAP & 255, TRAP >> 8)})
                await c("registers_set", {"values": {"sp": sp, "pc": addr, **regs}})
                return await c("run", {"max_us": 2_000_000, "timeout_s": 60})
            async def frames(n):
                bp = (await c("breakpoint_add", {"address": SYM["handleEntitys"], "kind": "pc"}))["id"]
                for _ in range(n):
                    await c("run", {"max_us": 10_000_000, "timeout_s": 60})
                await c("breakpoint_remove", {"breakpoint_id": bp})
            await c("disk_insert", {"drive": "A", "path": "disk/Elite_UK_Firebird_cracked_trainer.dsk"})
            await c("sna_load", {"path": "output/firebird_in_flight.sna"})
            await c("run", {"max_us": 1_000_000, "timeout_s": 60})
            fid = (await c("breakpoint_add", {"address": SYM["handleEntitys"], "kind": "pc"}))["id"]
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert isinstance(rep, dict) and rep.get("reason") == "breakpoint", rep
            saved = await c("registers_get")
            trap = (await c("breakpoint_add", {"address": TRAP, "kind": "pc"}))["id"]
            await call(SYM["cleanShipSlots"]); await call(SYM["lookforFreeSlot"])
            ix = (await c("registers_get"))["ix"]
            await call(SYM["spawnShip"], a=0, ix=ix)
            ix = (await c("registers_get"))["ix"]
            await c("memory_write", {"address": ix, "data": "00 00 00 00 00 00 00 02 00"})
            await c("memory_write", {"address": ix + 27, "data": "00"})
            await call(SYM["setDirectionofEntity"], ix=ix)
            await c("memory_write", {"address": ix + 9, "data": "00 00 00 00 00 E0  00 00 00 60 00 00  00 60 00 00 00 00"})
            await c("memory_write", {"address": ix + 29, "data": "05"})
            await c("memory_write", {"address": 0x1C05, "data": "00"})
            await c("breakpoint_remove", {"breakpoint_id": trap}); await c("breakpoint_remove", {"breakpoint_id": fid})
            await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc", "af_", "bc_", "de_", "hl_") if k in saved}})
            await frames(2)
            for k in range(8):
                await c("screen_image", {"path": str(OUT / f"s64_{k:02d}.png")}); await frames(3)
    print("CAPTURED")
asyncio.run(main())
