#!/usr/bin/env python3
"""128K hull fill (DIRECT_DRAW): triangles that reach past the view, against an exact polygon clip.

usage (from work/xray, absolute script path):
  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_fillclip128.py [disk/elite128.dsk [N]]
Stages the station in flight (so that the fill module is installed), clears the view and runs the fill module (`fillDraw`, &B800) on one triangle at a time: three vertices written to
the projected vertex buffer as the game keeps them (x magnitude, y magnitude, flag bits 0 = below, 1 = left; x = 127 -/+ xmag, y = 63 +/- ymag), a record of one solid triangle. N random
triangles (default 150, seed 5) with vertices from inside the view to 254 pixels out, turned to front facing. For every row 1-125 the drawn span (high plane bit set) must lie within
2 pixels of the span of the true triangle clipped to the columns 9-245 (where the whole row of the triangle is beyond a side, nothing or one pixel on that side is fine). A triangle
fails when more than 2 rows are off. A triangle the fill does not draw at all although the true one covers 5 rows or more is counted as `missing` (the back-face test works on the
clamped vertices): it is reported, not a failure. Prints `ALL OK` or `FAIL`.
"""
import asyncio
import json
import random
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
N = int(sys.argv[2]) if len(sys.argv) > 2 else 150
rng = random.Random(5)


def vertex():
    kind = rng.random()
    lim = 119 if kind < 0.3 else 254
    limy = 63 if kind < 0.3 else 254
    return rng.randrange(lim), rng.randrange(limy), rng.randrange(4)


def abs_xy(v):
    xm, ym, f = v
    return 127 + (-xm if f & 2 else xm), 63 + (ym if f & 1 else -ym)


def cross(p):
    (x0, y0), (x1, y1), (x2, y2) = p
    return (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)


def span_at(p, y):
    """(left, right) of the true triangle on the line y (a float), or None"""
    xs = []
    for a in range(3):
        (xa, ya), (xb, yb) = p[a], p[(a + 1) % 3]
        if ya != yb and min(ya, yb) <= y <= max(ya, yb):
            xs.append(xa + (xb - xa) * (y - ya) / (yb - ya))
    return (min(xs), max(xs)) if xs else None


def ref_rows(p):
    """row -> (left, right) of the true triangle at that row (rows 1-125), unclamped. A shallow edge turns a row of rounding into many pixels, so each end is a band: the extremes of
    the spans at y - 0.75, y and y + 0.75"""
    rows = {}
    ys = [q[1] for q in p]
    for y in range(max(1, min(ys)), min(125, max(ys)) + 1):
        sp = [t for t in (span_at(p, y + d) for d in (-0.75, 0, 0.75)) if t]
        if sp:
            rows[y] = ((min(t[0] for t in sp), max(t[0] for t in sp)), (min(t[1] for t in sp), max(t[1] for t in sp)), span_at(p, y))
    return rows


async def main():
    bad, missing, drawn, rowsbad = [], 0, 0, 0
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
            await c("memory_write", {"address": ix, "data": "00 00 00 00 00 00 00 06 00"})
            await c("memory_write", {"address": ix + 27, "data": "00"})
            await call(sym["setDirectionofEntity"], ix=ix)
            await c("memory_write", {"address": ix + 9, "data": "00 00 00 00 00 E0  00 00 00 60 00 00  00 60 00 00 00 00"})
            await c("memory_write", {"address": sym["movementspeed"], "data": "00"})
            await c("memory_write", {"address": sym["posDataPlanet"], "data": "00 00 00 00 00 00 2E 74 01"})
            await c("memory_write", {"address": sym["posDataSun"], "data": "27 08 01 2A 4D 8F C4 94 85"})
            await c("breakpoint_remove", {"breakpoint_id": trap})
            await c("breakpoint_remove", {"breakpoint_id": fid})
            await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc", "af_", "bc_", "de_", "hl_") if k in saved}})
            await frames(3)
            await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
            for n in range(N):
                vs = [vertex() for _ in range(3)]
                p = [abs_xy(v) for v in vs]
                if cross(p) == 0:
                    continue
                if cross(p) < 0:          # front facing is a positive cross product (clockwise on screen)
                    vs[1], vs[2] = vs[2], vs[1]
                    p = [abs_xy(v) for v in vs]
                await call(sym["ClearBitmap"])
                await c("memory_write", {"address": sym["hullVertexBuf"], "data": " ".join("%02X %02X %02X" % v for v in vs)})
                await c("memory_write", {"address": RECBUF, "data": "01 00 00 01 02 40"})      # one triangle, pattern 2 (solid pen 3)
                await call(FILLMOD)
                got = {}
                for blk in range(8):
                    v = bytes.fromhex((await c("memory_read", {"address": 0x4000 + 0x800 * blk, "length": 0x400}))["hex"])
                    for row in range(16):
                        y = blk + 8 * row
                        xs = [col * 4 + k for col in range(64) for k in range(4) if v[row * 64 + col] & (0x80 >> k)]
                        if xs:
                            got[y] = xs
                ref = ref_rows(p)
                want = {y: lr for y, lr in ref.items() if lr[2] and lr[2][1] >= 9 and lr[2][0] <= 245}      # rows where the triangle touches the columns 9-245
                if not got and len(want) >= 5:
                    missing += 1
                    continue
                if not got:
                    continue
                drawn += 1
                off = []
                for y in range(1, 126):
                    xs = [x for x in got.get(y, []) if 8 <= x <= 247]
                    if y in want:
                        cl = lambda v: max(9, min(245, round(v)))
                        (l0, l1), (r0, r1) = want[y][0], want[y][1]      # the bands of the left and the right end
                        lo, hi = (cl(l0), cl(l1)), (cl(r0), cl(r1))
                        if not xs or not (lo[0] - 2 <= min(xs) <= lo[1] + 2) or not (hi[0] - 2 <= max(xs) <= hi[1] + 2):
                            off.append((y, (min(xs), max(xs)) if xs else None, (lo, hi)))
                    elif xs and (max(xs) - min(xs) > 1):
                        off.append((y, (min(xs), max(xs)), None))
                for y in got:
                    if y < 1 or y > 125:
                        if any(8 <= x <= 247 for x in got[y]):
                            off.append((y, "outside the rows", None))
                rowsbad += len(off)
                if len(off) > 2:
                    bad.append((n, vs, off[:4]))
    for n, vs, off in bad[:10]:
        print(f"FAIL triangle {n} {vs}: {len(off)}+ rows off, first (row, drawn, wanted) {off}")
    print(f"{drawn} triangles drawn, {len(bad)} failed (more than 2 rows off), {rowsbad} rows off in all, {missing} missing (not drawn although they cover 5 rows or more)")
    print("ALL OK" if not bad else "FAIL")
    sys.exit(1 if bad else 0)


asyncio.run(main())
