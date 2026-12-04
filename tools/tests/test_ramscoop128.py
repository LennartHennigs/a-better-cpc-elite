#!/usr/bin/env python3
"""128K ramming and fuel scoops (RAM_DAMAGE, SCOOP_MOVING; ramHit and scoopMoving in commonxx.asm, docs/_collision_plan.md).
Ram: for hull types (Sidewinder 16, Python 11, Cobra 10, asteroid 6) at speeds 0, 10, 20, 40 spawns a ship in a free slot and calls ApplyCollisionDamage with IX = the slot, IY = its blueprint.
Expected: ram force F = 15 + 2 * speed; the ship dies (energy 0) when its energy is below F, else it keeps energy - F, is thrown 256 units out along z (z high byte + 1) and the player's speed becomes 1;
the front shield damage grows by half the blueprint's size byte (+01) in every case.
Scoop: ScoopFuel with fuel scoops fitted and fuel 30: speed 0 leaves the fuel alone, speed 10 adds one tenth of a light year.
usage (from work/xray): cpcxray's python -I test_ramscoop128.py. Needs output/flight128.sna of the current build (test_flight128.py) and disk/elite128.dsk. Prints ALL OK or FAIL.
"""
import asyncio
import os
import json
import re
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import symfile

TRAP = 0x9F00
SYM = {m.group(1): int(m.group(2), 16) for m in (re.match(r"(\w+):\s+EQU\s+0x([0-9A-Fa-f]+)", l) for l in open(os.environ.get("SYM128", ROOT / "work/elite128/c128.sym"))) if m}
LAB, _ = symfile.assemble(ROOT / "src/elite128/common2x.asm", cwd=ROOT / "src/elite128", wanted=("ApplyCollisionDamage", "ScoopFuel"))
SPEED, FUEL, SCOOPS, DFRONT = 0x1C05, SYM["fuel"], SYM["fuelScoops"], SYM["damageToFrontShield"]
fails = []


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
                await c("run", {"max_us": 2_000_000, "timeout_s": 60})
                assert (await c("registers_get"))["pc"] == TRAP

            async def rd(a, n=1):
                return bytes.fromhex((await c("memory_read", {"address": a, "length": n}))["hex"])

            await c("disk_insert", {"drive": "A", "path": os.environ.get("DISK128", "disk/elite128.dsk")})
            await c("sna_load", {"path": os.environ.get("SNA", "output/flight128.sna")})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            bp = (await c("breakpoint_add", {"address": SYM["handleEntitys"], "kind": "pc"}))["id"]
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert rep.get("reason") == "breakpoint", rep
            await c("breakpoint_remove", {"breakpoint_id": bp})
            await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
            await call(SYM["lookforFreeSlot"])
            ix = (await c("registers_get"))["ix"]
            for t in (16, 11, 10, 6):
                for sp in (0, 10, 20, 40):
                    await call(SYM["spawnShip"], a=t, ix=ix)
                    d = await rd(ix, 40)
                    bpr = d[35] | d[36] << 8
                    size = (await rd(bpr + 1))[0]
                    energy0 = d[34]
                    await c("memory_write", {"address": ix + 8, "data": "00"})        # in front: the front shield takes the damage
                    await c("memory_write", {"address": SPEED, "data": "%02X" % sp})
                    await c("memory_write", {"address": DFRONT, "data": "00"})
                    zhi = (await rd(ix + 7))[0]
                    await call(LAB["ApplyCollisionDamage"], ix=ix, iy=bpr)
                    e = (await rd(ix + 34))[0]
                    z2 = (await rd(ix + 7))[0]
                    spd = (await rd(SPEED))[0]
                    dmg = (await rd(DFRONT))[0]
                    force = 15 + 2 * sp
                    if energy0 < force:
                        ok = e == 0
                    else:
                        ok = e == energy0 - force and z2 == (zhi + 1) & 255 and spd == 1
                    ok = ok and dmg == size // 2
                    print(f"type {t:2d} energy {energy0:3d} speed {sp:2d}: force {force:3d} -> energy {e:3d}, z hi {zhi}->{z2}, speed {spd}, shield damage {dmg} (size {size})", "ok" if ok else "FAIL", flush=True)
                    if not ok:
                        fails.append((t, sp))
            await c("memory_write", {"address": SCOOPS, "data": "FF"})
            for sp, want in ((0, 30), (10, 31)):
                await c("memory_write", {"address": FUEL, "data": "1E"})
                await c("memory_write", {"address": SPEED, "data": "%02X" % sp})
                await call(LAB["ScoopFuel"])
                f = (await rd(FUEL))[0]
                print(f"scoop at speed {sp:2d}: fuel 30 -> {f}", "ok" if f == want else "FAIL", flush=True)
                if f != want:
                    fails.append(("scoop", sp))
    print("ALL OK" if not fails else f"FAIL {fails}")
    sys.exit(1 if fails else 0)


asyncio.run(main())
