#!/usr/bin/env python3
"""128K hull fill (DIRECT_DRAW) on a real hull: the staged station close up, against an exact clip of its own triangles.

usage (from work/xray, absolute script path):
  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_fillhull128.py [disk/elite128.dsk [MAXRATIO]]
Stages the station straight ahead (turning, roll rate 5) at z = &600, &300, &220, &1A0 and takes three poses at each. At a `handleEntitys` stop the projected vertices (`hullVertexBuf`) and the
triangle record (&B700) of the hull just drawn are the real ones: every triangle is made solid (pattern 2), the view is cleared and the fill module (`fillDraw`, &B800) runs on the record.
The reference is the union of the true front facing triangles (cross product from the vertices as the game keeps them, up to 254 pixels out) clipped to the columns 9-245 and rows 1-125,
rasterised row by row. Pixels in only one of the two, over the pixels of the reference, must stay below MAXRATIO (default 0.01; this fill gives 0.000 to 0.002 at the four distances, the stock fill, which clamps
the vertices, up to 0.087 at z = &300 and &220). Also at least one triangle must be drawn at every pose that has a front facing one.
Prints `ALL OK` or `FAIL`.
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

sym = read_sym(ROOT / "work/elite128/c128.sym", "handleEntitys", "cleanShipSlots", "lookforFreeSlot", "spawnShip", "setDirectionofEntity", "movementspeed", "posDataPlanet", "posDataSun", "ClearBitmap", "hullVertexBuf")
TRAP = 0x9F00
FILLMOD, RECBUF = 0xB800, 0xB700
DISK = sys.argv[1] if len(sys.argv) > 1 else "disk/elite128.dsk"
MAXRATIO = float(sys.argv[2]) if len(sys.argv) > 2 else 0.01
ZS = (0x600, 0x300, 0x220, 0x1A0)


def abs_xy(xm, ym, f):
    return 127 + (-xm if f & 2 else xm), 63 + (ym if f & 1 else -ym)


def cover(tris, verts):
    """set of (x, y) of the union of the front facing triangles, columns 9-245, rows 1-125"""
    pix = set()
    drawn = 0
    for a, b, c, _ in tris:
        vs = [verts[a], verts[b], verts[c]]
        if any(v[2] & 0x80 for v in vs):
            continue
        p = [abs_xy(*v) for v in vs]
        cr = (p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[2][0] - p[0][0]) * (p[1][1] - p[0][1])
        if cr <= 0:
            continue
        drawn += 1
        for y in range(max(1, min(q[1] for q in p)), min(125, max(q[1] for q in p)) + 1):
            xs = []
            for i in range(3):
                (xa, ya), (xb, yb) = p[i], p[(i + 1) % 3]
                if ya != yb and min(ya, yb) <= y <= max(ya, yb):
                    xs.append(xa + (xb - xa) * (y - ya) / (yb - ya))
            if xs and max(xs) >= 9 and min(xs) <= 245:
                lo, hi = max(9, round(min(xs))), min(245, round(max(xs)))
                pix.update((x, y) for x in range(lo, hi + 1))
    return pix, drawn


async def main():
    results = []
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

            async def rd(addr, n):
                return bytes.fromhex((await c("memory_read", {"address": addr, "length": n}))["hex"])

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
            for z in ZS:
                await c("memory_write", {"address": ix, "data": "00 00 00 00 00 00 %02X %02X 00" % (z & 255, z >> 8)})
                await frames(3)
                for pose in range(3):
                    await frames(3)
                    # at a handleEntitys stop: the vertices and the record of the hull drawn in the last frame
                    rec = await rd(RECBUF, 2)
                    ntri = rec[0]
                    rec = await rd(RECBUF, 2 + 4 * ntri)
                    vb = await rd(sym["hullVertexBuf"], 3 * 64)
                    verts = [tuple(vb[i:i + 3]) for i in range(0, len(vb), 3)]
                    tris = [tuple(rec[2 + 4 * k:6 + 4 * k]) for k in range(ntri)]
                    solid = bytearray(rec)
                    for k in range(ntri):
                        solid[2 + 4 * k + 3] = (solid[2 + 4 * k + 3] & 0x1F) | 0x40      # pattern 2: solid pen 3
                    await c("memory_write", {"address": RECBUF, "data": " ".join("%02X" % b for b in solid)})
                    trap = (await c("breakpoint_add", {"address": TRAP, "kind": "pc"}))["id"]
                    await call(sym["ClearBitmap"])
                    await call(FILLMOD)
                    got = set()
                    for blk in range(8):
                        v = await rd(0x4000 + 0x800 * blk, 0x400)
                        for row in range(16):
                            y = blk + 8 * row
                            for col in range(64):
                                b = v[row * 64 + col]
                                for k in range(4):
                                    if b & (0x80 >> k) and 9 <= col * 4 + k <= 245 and 1 <= y <= 125:
                                        got.add((col * 4 + k, y))
                    await c("breakpoint_remove", {"breakpoint_id": trap})
                    ref, nfront = cover(tris, verts)
                    diff = len(ref ^ got)
                    ratio = diff / max(1, len(ref | got))
                    results.append((z, pose, ntri, nfront, len(ref), len(got), ratio))
                    print(f"z=&{z:03X} pose {pose}: {ntri} triangles, {nfront} front facing, reference {len(ref)} pixels, drawn {len(got)}, differ {diff} ({ratio:.3f})", flush=True)
    bad = [x for x in results if x[6] > MAXRATIO or (x[3] and x[5] == 0)]
    for x in bad:
        print(f"FAIL z=&{x[0]:03X} pose {x[1]}: ratio {x[6]:.3f}, drawn {x[5]} pixels")
    print("ALL OK" if not bad else "FAIL")
    sys.exit(1 if bad else 0)


asyncio.run(main())
