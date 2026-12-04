#!/usr/bin/env python3
"""128K enemy laser start (regression, 2026-12-03): IY (the blueprint pointer) must be the same after the filled-hull draw as before it, because the ship draw reads the gun vertex number from (iy+20) afterwards; the direct-draw fill module changes IY, which made lasers start at a random vertex. Spawns a ship (type argument, default 11) at 36 positions and facings with its laser flag set, compares IY at hullDraw and at drawEnemyLaser. Prints ALL OK.
usage (from work/xray): python3 -I with cpcxray's python: test_laservertex128.py [TYPE]. Needs output/flight128.sna from the current build (test_flight128.py) and disk/elite128.dsk. Derived from test_hulls128.py.
"""
import asyncio
import os
import json
import re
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

            await c("disk_insert", {"drive": "A", "path": os.environ.get("DISK128", "disk/elite128.dsk")})
            await c("sna_load", {"path": os.environ.get("SNA", "output/flight128.sna")})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            safe = (await c("breakpoint_add", {"address": SYM["handleEntitys"], "kind": "pc"}))["id"]
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert rep.get("reason") == "breakpoint", rep
            await c("breakpoint_remove", {"breakpoint_id": safe})
            saved = await c("registers_get")
            trap_bp = (await c("breakpoint_add", {"address": TRAP, "kind": "pc"}))["id"]
            await c("memory_write", {"address": 0x1C2F, "data": "00 FF 80  00 00 00  B6 7C 01"})      # planet far to the left
            if os.environ.get("CBLOB"):      # type 19 (Constrictor) lives in flight image C: put that image's tail (&9D9E-&9FFF, assembled with -DFL_C) in place
                await c("memory_write", {"address": 0x9D9E, "data": open(os.environ["CBLOB"], "rb").read().hex()})
            for n, t in enumerate(TYPES):
                await call(SYM["lookforFreeSlot"])
                ix = (await c("registers_get"))["ix"]
                await call(SYM["spawnShip"], a=t, ix=ix)
                ix = (await c("registers_get"))["ix"]
                z = FAR.get(t, 0x0180)
                for off, val in ((0, POS[0] & 255), (1, POS[0] >> 8), (2, 0), (3, POS[1] & 255), (4, POS[1] >> 8), (5, 0), (6, (POS[2] or z) & 255), (7, (POS[2] or z) >> 8), (8, 0), (27, 0), (37, 0x7F)):
                    await c("memory_write", {"address": ix + off, "data": "%02X" % val})
                flag = (await c("memory_read", {"address": ix + 32, "length": 1}))["hex"]
                await c("memory_write", {"address": ix + 32, "data": "%02X" % (int(flag, 16) & ~0xC0)})
                await call(SYM["setDirectionofEntity"], ix=ix)
                await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc", "af_", "bc_", "de_", "hl_") if k in saved}})
                await c("run", {"max_us": 300_000, "timeout_s": 60})
                DEL = 0xD761 - 0x5860
                LASER = 0x57F3 + DEL
                print("code at laser:", (await c("memory_read", {"address": LASER, "length": 3}))["hex"], flush=True)
                bp = (await c("breakpoint_add", {"address": LASER, "kind": "pc"}))["id"]
                def w(a, v): return c("memory_write", {"address": a, "data": v})
                await c("run_until", {"address": SYM["handleEntitys"], "max_us": 3_000_000})
                saved = await c("registers_get")
                for facing in ("away", "toward"):
                    for z in (0x0100, 0x0180, 0x0300, 0x0600, 0x0A00, 0x1400):
                        for x in (0, 0x0050, 0x0100):
                            await w(ix + 0, "%02X %02X 00" % (x & 255, x >> 8))
                            await w(ix + 6, "%02X %02X 00" % (z & 255, z >> 8))
                            await w(ix + 3, "00 00 00")
                            await call(SYM["setDirectionofEntity"], ix=ix)
                            if facing == "toward":
                                await w(ix + 14, "E0"); await w(ix + 22, "E0")
                            await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc") if k in saved}})
                            await w(0xD761, "77 33 00 " * 42)
                            fl = int((await c("memory_read", {"address": ix + 32, "length": 1}))["hex"], 16)
                            await w(ix + 32, "%02X" % ((fl | 8) & ~0xC0))
                            hd = (await c("breakpoint_add", {"address": SYM["hullDraw"], "kind": "pc"}))["id"]
                            rep = await c("run", {"max_us": 300_000, "timeout_s": 60})
                            iy_in = None
                            if rep.get("reason") == "breakpoint":
                                r0 = await c("registers_get")
                                if r0["pc"] == SYM["hullDraw"]:
                                    iy_in = r0["iy"]
                                    rep = await c("run", {"max_us": 300_000, "timeout_s": 60})
                            await c("breakpoint_remove", {"breakpoint_id": hd})
                            if rep.get("reason") != "breakpoint":
                                print(f"{t} {facing:6s} z={z:04X} x={x:04X}: no laser drawn (ship not drawn?)", flush=True)
                                await c("run_until", {"address": SYM["handleEntitys"], "max_us": 3_000_000})
                                saved = await c("registers_get")
                                continue
                            r = await c("registers_get")
                            d, e, cc = (r["de"] >> 8) & 255, r["de"] & 255, r["bc"] & 255
                            bl = (await c("memory_read", {"address": r["iy"], "length": 24}))["hex"]
                            tb = (await c("memory_read", {"address": 0xD761, "length": 48}))["hex"]
                            print("   IY at hullDraw:", None if iy_in is None else hex(iy_in), " IY at laser:", hex(r["iy"]), "SAME" if iy_in == r["iy"] else "*** CHANGED ***")
                            if iy_in is not None and iy_in != r["iy"]: BAD.append((facing, z, x))
                            if 0: print(bl, " table:", tb, " pc-path sp:", hex(r["sp"]), flush=True)
                            st = "STALE" if (d, e) == (0x77, 0x33) else ("INVALID(flag FF)" if cc == 0xFF else "ok")
                            print(f"{t} {facing:6s} z={z:04X} x={x:04X}: start x={d:02X} y={e:02X} c={cc:02X} {st}", flush=True)
                            await c("run_until", {"address": SYM["handleEntitys"], "max_us": 3_000_000})
                            saved = await c("registers_get")
                await c("breakpoint_remove", {"breakpoint_id": bp})
                reg = await c("registers_get")
                print(f"type {t:2d}: pc=&{reg['pc']:04X} sp=&{reg['sp']:04X}", flush=True)
                await c("memory_write", {"address": ix + 34, "data": "00"})                              # empty the slot
                await c("run", {"max_us": 300_000, "timeout_s": 60})
                rep = await c("run_until", {"address": SYM["handleEntitys"], "max_us": 3_000_000})
                saved = await c("registers_get")


asyncio.run(main())
print("ALL OK" if not BAD else f"FAILED: IY changed by the hull draw in {len(BAD)} cases: {BAD}")
sys.exit(1 if BAD else 0)
