#!/usr/bin/env python3
"""64K line routine: `SUB_ram_7c45` (a wire edge, pixels set in the high bit plane) for 600 lines and `drawLaserLine` (pixels cleared in the low plane) for 200, drawn into the buffer at &A000 and checked against the ideal line, as tools/tests/test_lines128.py does for the 128K build.

usage (from work/xray, absolute script path):
  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_lines64.py [en|de|fr] [clip]
Starts from output/firebird_in_flight.sna (the stock English game just launched; de and fr: output/flight64_de.sna and flight64_fr.sna, made by snap_flight64.py), stops at handleEntitys and calls the routines with the registers the game passes (HL = (x1, y1), DE = (x2, y2) as magnitudes, C = the sign bits).
With `clip` every byte that the -DEXACT_CLIP build changes (the stock clipper's two blocks and the call operands that point into the moved line drawing; src/elite/exactclip.inc) is written into memory, assembled here: without it the stock clipper is tested (it fails for about a fifth of the lines).
Same checks as the 128K test: every pixel on the view proper (x 8-247, y 1-126) within two pixels of the ideal line; the pixels reach within three pixels of both visible ends; a line that misses the view draws at most two pixels. Prints `ALL OK` or `FAIL`.
"""
import asyncio
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from symfile import assemble, read_sym      # noqa: E402

LANG = next((a for a in sys.argv[1:] if a in ("en", "de", "fr")), "en")
TREE, DISK, SNA = {"en": ("src/elite", "disk/Elite_UK_Firebird_cracked_trainer.dsk", "output/firebird_in_flight.sna"),
                   "de": ("src/elite_de", "disk/Elite_DE_cracked.dsk", "output/flight64_de.sna"),      # the snapshots of the German and French games: tools/tests/snap_flight64.py
                   "fr": ("src/elite_fr", "disk/Elite_FR_firebird.dsk", "output/flight64_fr.sna")}[LANG]
LAB = assemble(ROOT / TREE / "commonxx.asm")[0]      # the default build has the stock addresses
sym = {n: LAB[n] for n in ("handleEntitys", "ClearBitmap", "SUB_ram_7c45", "drawLaserLine")}
CLIP = "clip" in sys.argv[1:]
HOLES = []      # (address, bytes): every byte that the -DEXACT_CLIP build changes (the clipper's two blocks and the operands that point into the moved line drawing: check_src.sh proves that is all)
if CLIP:
    _tmp = tempfile.mkdtemp(prefix="lines64_")
    for name, flags in (("o", []), ("c", ["-DEXACT_CLIP"])):
        subprocess.run(["sjasmplus", "--nologo", *flags, f"--raw={_tmp}/{name}.bin", "commonxx.asm"], cwd=ROOT / TREE, check=True, capture_output=True)
    a, b = Path(_tmp, "c.bin").read_bytes(), Path(_tmp, "o.bin").read_bytes()
    assert len(a) == len(b)
    k = 0
    while k < len(a):      # runs of consecutive differing bytes
        if a[k] == b[k]:
            k += 1
            continue
        m = k
        while m < len(a) and a[m] != b[m]:
            m += 1
        HOLES.append((0x1A40 + k, a[k:m]))
        k = m
TRAP = 0x9F00
rng = random.Random(7)
LINES = []      # (H, L, D, E, C)
for _ in range(100):
    LINES.append((rng.randrange(0x78), rng.randrange(0x3F), rng.randrange(0x78), rng.randrange(0x3F), rng.randrange(16)))
for _ in range(300):
    LINES.append((rng.randrange(256), rng.randrange(256), rng.randrange(256), rng.randrange(256), rng.randrange(16)))
for _ in range(200):
    q, r = rng.randrange(4), rng.randrange(256)
    LINES.append((255 - r, r, rng.randrange(0x78), rng.randrange(0x3F), ((~q) & 3) | (q << 2)))


def ends(h, l, d, e, c):
    """pixel coordinates of both ends: x = 127 -/+ magnitude (bit set: minus), y = 63 +/- magnitude (bit set: plus)"""
    x1 = 127 + (-h if c & 2 else h)
    y1 = 63 + (l if c & 1 else -l)
    x2 = 127 + (-d if c & 8 else d)
    y2 = 63 + (e if c & 4 else -e)
    return x1, y1, x2, y2


def clipped(x1, y1, x2, y2):
    """Liang-Barsky against the view proper, x 8-246 (the stock plotter leaves out the right end of a line with equal x signs; columns 2-61), y 1-126 (the frame overdraws lines 0 and 127; the margin columns are not cleared between lines): the visible part or None"""
    t0, t1 = 0.0, 1.0
    dx, dy = x2 - x1, y2 - y1
    for p, q in ((-dx, x1 - 8), (dx, 246 - x1), (-dy, y1 - 1), (dy, 126 - y1)):
        if p == 0:
            if q < 0:
                return None
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
    if t0 > t1:
        return None
    return (x1 + t0 * dx, y1 + t0 * dy, x1 + t1 * dx, y1 + t1 * dy)


def dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    n = dx * dx + dy * dy
    t = 0 if n == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / n))
    return ((px - (x1 + t * dx)) ** 2 + (py - (y1 + t * dy)) ** 2) ** 0.5


async def main():
    bad = []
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

            await c("disk_insert", {"drive": "A", "path": DISK})
            await c("sna_load", {"path": SNA})
            await c("run", {"max_us": 1_000_000, "timeout_s": 60})
            await c("breakpoint_add", {"address": sym["handleEntitys"], "kind": "pc"})
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert isinstance(rep, dict) and rep.get("reason") == "breakpoint", rep
            await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
            for addr, data in HOLES:
                await c("memory_write", {"address": addr, "data": " ".join("%02X" % b for b in data)})
            jobs = [(n, ln, "SUB_ram_7c45") for n, ln in enumerate(LINES)] + [(n, ln, "drawLaserLine") for n, ln in enumerate(LINES) if n >= 400]
            for n, (h, l, d, e, cc), entry in jobs:
                await call(sym["ClearBitmap"])
                await call(sym[entry], hl=(h << 8) | l, de=(d << 8) | e, bc=cc)
                v = b"".join([bytes.fromhex((await c("memory_read", {"address": 0xA000 + 0x800 * k, "length": 0x800}))["hex"]) for k in range(4)])      # the buffer: 64 bytes per line, line y at y * 64
                pix = []
                for y in range(128):
                    for col in range(64):
                        b = v[y * 64 + col]
                        for k in range(4):
                            if (b & (0x80 >> k)) if entry == "SUB_ram_7c45" else not (b & (0x08 >> k)):      # a wire pixel sets the high plane bit, a laser pixel clears the low plane bit of the &0F background
                                pix.append((col * 4 + k, y))
                x1, y1, x2, y2 = ends(h, l, d, e, cc)
                why = None
                pix = [p for p in pix if 8 <= p[0] <= 247 and 1 <= p[1] <= 126]      # the view proper: the margins and the frame lines are the frame routine's
                far = [p for p in pix if dist(p[0], p[1], x1, y1, x2, y2) > 2.0]
                if far:
                    why = f"{len(far)} pixels off the line, first {far[0]}"
                cl = clipped(x1, y1, x2, y2)
                if not why:
                    if cl is None or (abs(cl[2] - cl[0]) < 2 and abs(cl[3] - cl[1]) < 2):
                        if cl is None and len(pix) > 2:      # a line that grazes a corner may leave a pixel or two
                            why = f"the line misses the view but {len(pix)} pixels were drawn"
                    else:
                        for ex, ey in ((cl[0], cl[1]), (cl[2], cl[3])):
                            if not any(((p[0] - ex) ** 2 + (p[1] - ey) ** 2) ** 0.5 <= 3.0 for p in pix):
                                why = f"nothing within 3 pixels of the visible end ({ex:.0f}, {ey:.0f})"
                                break
                if why:
                    bad.append((n, (h, l, d, e, cc), (x1, y1, x2, y2), entry + ": " + why))
    for n, args, e, why in bad[:12]:
        print(f"FAIL line {n} HL/DE/C={args} ends {e}: {why}")
    print(f"{len(jobs) - len(bad)} of {len(jobs)} drawings as the ideal line")
    print("ALL OK" if not bad else "FAIL")
    sys.exit(1 if bad else 0)


asyncio.run(main())
