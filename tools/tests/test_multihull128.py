#!/usr/bin/env python3
"""128K hull queue: every queued hull is drawn with ITS OWN orientation table. The draw of a hull is deferred (hullDeferEntry) and the queue is flushed far to near, so the ship
calculation table (tableUnkownFacedata, built by SUB_ram_761a from the ship's matrix) must be built when the hull is drawn, not when it is queued: it holds only the ship built last.
Bug seen: a station next to a second ship in the same frame was rotated with the other ship's matrix (a valid but wrong rotation), the screen winding of its triangles flipped and the fill drew the back face.

usage (from work/xray, absolute script path):
  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_multihull128.py
Needs output/flight128.sna (tools/tests/test_flight128.py 3) made with the build under test, and disk/elite128.dsk. Stages the station straight ahead (entry face towards the player,
nearest hull, slot 0) and a second ship farther away with a different matrix (built last), then reads the fill record and the vertex buffer of the last drawn hull (the station):
the entry face (group 0) must be front facing. Prints `ALL OK` or `FAIL`.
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
sys.path.insert(0, str(ROOT / "tools/tests"))
from symfile import read_sym      # noqa: E402
from fillref128 import abs_xy, cross      # noqa: E402

SYM = read_sym(os.environ.get("SYM128", ROOT / "work/elite128/c128.sym"), "handleEntitys", "cleanShipSlots", "lookforFreeSlot", "spawnShip", "setDirectionofEntity", "movementspeed",
               "posDataPlanet", "posDataSun", "mxFlightDraw", "hullVertexBuf", "hullQ")
TRAP = 0x9F00
RECBUF = 0xB700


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
                return bytes.fromhex((await c("memory_read", {"address": addr, "length": n}))["hex"])

            await c("disk_insert", {"drive": "A", "path": os.environ.get("DISK128", "disk/elite128.dsk")})
            await c("sna_load", {"path": os.environ.get("SNA", "output/flight128.sna")})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            fid = (await c("breakpoint_add", {"address": SYM["handleEntitys"], "kind": "pc"}))["id"]
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert rep.get("reason") == "breakpoint", rep
            saved = await c("registers_get")
            trap = (await c("breakpoint_add", {"address": TRAP, "kind": "pc"}))["id"]
            await call(SYM["cleanShipSlots"])
            slots = []
            for typ in (0, 5):
                await call(SYM["lookforFreeSlot"])
                ix = (await c("registers_get"))["ix"]
                await call(SYM["spawnShip"], a=typ, ix=ix)
                ix = (await c("registers_get"))["ix"]
                slots.append(ix)
            st, other = slots
            z0, z1 = 0x0600, 0x0A00
            await c("memory_write", {"address": st, "data": "00 00 00 00 00 00 %02X %02X 00" % (z0 & 255, z0 >> 8)})
            await c("memory_write", {"address": st + 27, "data": "00"})
            await call(SYM["setDirectionofEntity"], ix=st)
            await c("memory_write", {"address": st + 9, "data": "00 00 00 00 00 E0  00 00 00 60 00 00  00 60 00 00 00 00"})
            await c("memory_write", {"address": st + 28, "data": "00 00 00"})
            await c("memory_write", {"address": st + 38, "data": "%02X" % ((await rd(st + 38, 1))[0] | 0x04)})
            await c("memory_write", {"address": other, "data": "00 02 00 00 00 00 %02X %02X 00" % (z1 & 255, z1 >> 8)})
            await c("memory_write", {"address": other + 27, "data": "00"})
            await call(SYM["setDirectionofEntity"], ix=other)
            await c("memory_write", {"address": other + 9, "data": "00 00 00 60 00 00  00 00 00 00 00 60  00 00 00 E0 00 00"})      # a different orientation: a table of this ship rotates the station wrongly
            await c("memory_write", {"address": other + 28, "data": "00 00 00"})
            await c("memory_write", {"address": SYM["movementspeed"], "data": "00"})
            await c("memory_write", {"address": SYM["posDataPlanet"], "data": "00 FF 80  00 00 00  B6 7C 01"})
            await c("memory_write", {"address": SYM["posDataSun"], "data": "27 08 01 2A 4D 8F C4 94 85"})
            await c("breakpoint_remove", {"breakpoint_id": trap})
            await c("breakpoint_remove", {"breakpoint_id": fid})
            await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc", "af_", "bc_", "de_", "hl_") if k in saved}})
            await c("breakpoint_add", {"address": SYM["mxFlightDraw"], "kind": "pc"})
            for _ in range(4):
                rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
                assert rep.get("reason") == "breakpoint", rep
            rec = await rd(RECBUF, 0x100)
            vb = await rd(SYM["hullVertexBuf"], 192)
            verts = [tuple(vb[i:i + 3]) for i in range(0, 192, 3)]
            st0 = set()
            for i in range(rec[0]):
                a, b, cc, pg = rec[2 + 4 * i:6 + 4 * i]
                vs = [verts[a], verts[b], verts[cc]]
                if pg & 31 == 0 and not any(v[2] & 0x80 for v in vs):
                    st0.add("F" if cross([abs_xy(*v) for v in vs]) > 0 else "b")
            print("hull queue", (await rd(SYM["hullQ"], 24)).hex())
            print(f"hull in the record: {rec[0]} triangles; entry face (group 0) triangles: {''.join(sorted(st0)) or 'none seen'} (F = front, b = back)")
            ok = st0 == {"F"}
    print("ALL OK" if ok else "FAIL")
    sys.exit(0 if ok else 1)


asyncio.run(main())
