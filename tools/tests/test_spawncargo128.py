#!/usr/bin/env python3
"""128K free-floating cargo (SPAWN_CARGO, spawnRockOrCargo in commonxx.asm): the asteroid branch of the spawn roll makes a cargo canister (type 4) in 1 of 16 cases, an escape pod (type 2) in one of eight of those, else the asteroid (type 6).
Calls spawnRockOrCargo N times (default 800), the game's random generator stirred a random number of times between the calls (every call eats the same number of values, and sampled at a fixed stride the generator is far from uniform: 2 of 1200 without the stirring) with IX = a slot, tells the type by the blueprint pointer (IX+35, IX+36) learnt from spawnShip 6, 4 and 2, and checks the counts: canister + pod 40..120 per 1200 calls (expected 75), pods 1..25 (expected 9), no other type. Prints ALL OK.
usage (from work/xray): cpcxray's python -I test_spawncargo128.py [N]. Needs output/flight128.sna of the current build (test_flight128.py) and disk/elite128.dsk.
"""
import asyncio
import os
import json
import re
import random
import sys
from pathlib import Path
BAD = []

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

TRAP = 0x9F00
SYM = {m.group(1): int(m.group(2), 16) for m in (re.match(r"(\w+):\s+EQU\s+0x([0-9A-Fa-f]+)", l) for l in open(os.environ.get("SYM128", Path(__file__).resolve().parents[2] / "work/elite128/c128.sym"))) if m}      # the build's own symbols: fixed addresses went stale
TYPES = [int(a) for a in sys.argv[1:]] or list(range(19))
POS = [int(v, 0) for v in os.environ.get("POS", "0,0,0").split(",")]      # position (x, y, z, 16 bit each) of the spawned ship; z 0 = the default for the type
FAR = {0: 0x0700, 15: 0x0300, 11: 0x0300, 10: 0x0300, 6: 0x0200, 7: 0x0200}      # z high byte word: stations and big hulls farther away



N = int(sys.argv[1]) if len(sys.argv) > 1 else 800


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
                rep = await c("run", {"max_us": 2_000_000, "timeout_s": 60})
                assert (await c("registers_get"))["pc"] == TRAP, rep

            async def bp(ix):
                d = bytes.fromhex((await c("memory_read", {"address": ix + 35, "length": 2}))["hex"])
                return d[0] | d[1] << 8

            await c("disk_insert", {"drive": "A", "path": os.environ.get("DISK128", "disk/elite128.dsk")})
            await c("sna_load", {"path": os.environ.get("SNA", "output/flight128.sna")})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            safe = (await c("breakpoint_add", {"address": SYM["handleEntitys"], "kind": "pc"}))["id"]
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert rep.get("reason") == "breakpoint", rep
            await c("breakpoint_remove", {"breakpoint_id": safe})
            await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
            await call(SYM["lookforFreeSlot"])
            ix = (await c("registers_get"))["ix"]
            ptr = {}
            for t in (6, 4, 2):
                await call(SYM["spawnShip"], a=t, ix=ix)
                ptr[await bp(ix)] = t
            assert len(ptr) == 3, ptr
            count = {6: 0, 4: 0, 2: 0}
            for n in range(N):
                for _ in range(random.randrange(1, 8)):
                    await call(SYM["getRandomNumber"])
                await call(SYM["spawnRockOrCargo"], ix=ix)
                p = await bp(ix)
                assert p in ptr, f"call {n}: blueprint {p:04X} is none of the three types {ptr}"
                count[ptr[p]] += 1
            cargo = count[4] + count[2]
            print(f"{N} calls: asteroid {count[6]}, canister {count[4]}, pod {count[2]}", flush=True)
            ok = 40 <= cargo * 1200 // N <= 120 and 1 <= count[2] * 1200 // N <= 25
            print("ALL OK" if ok else "FAIL: counts outside the expected range (canister + pod 1/16, pod 1/128 of the calls)")
            sys.exit(0 if ok else 1)


asyncio.run(main())
