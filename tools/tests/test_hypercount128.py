#!/usr/bin/env python3
"""The hyperspace count in the header corner (128K, CountDowntoHyperJump in common2x.asm), in cpcxray from output/docked128.sna (snap_docked128.py).

usage (from work/xray, absolute script path):  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_hypercount128.py
Launches, opens the galactic chart (a view that is not redrawn every frame), sets the count to 20 and samples the cell of the count (text row 1, column 2) while it ticks down:
every sample must be exactly one digit 1-9 drawn in pen 3 (the glyph of the font in the window page, each pixel byte doubled into both planes), which fails when the digits pile up
(the old smear: the cell was never cleared). Then the front view: the digit shows there too. `ALL OK` at the end. Needs disk/elite128.dsk and output/docked128.sna of the current build.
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
from symfile import read_sym      # noqa: E402

SYM = read_sym(os.environ.get("SYM128", ROOT / "work/elite128/c128.sym"), "CountDownNumberForHyperspace")
COUNT, CELL, FONT = SYM["CountDownNumberForHyperspace"], 0x4044, 0x5600       # the counter byte, the cell (row 1, column 2 in the 0-based cells), the font of the window page (code 0x20 first, 8 bytes each)


def expand(g):
    return bytes([(g & 0xF0) | (g >> 4), (g & 0x0F) | ((g & 0x0F) << 4)])


async def main():
    ok = True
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

            async def rd(addr, n, view="ram:1"):
                return bytes.fromhex((await c("memory_read", {"address": addr, "length": n, "view": view}))["hex"])

            async def tap(key, secs, after=1.0):
                await c("key_press", {"key": key})
                await c("run", {"max_us": int(secs * 1e6), "timeout_s": 60})
                await c("key_release", {"key": key})
                await c("run", {"max_us": int(after * 1e6), "timeout_s": 60})

            def check(name, good, detail=""):
                nonlocal ok
                print(("ok   " if good else "FAIL ") + name + (("  " + detail) if detail else ""), flush=True)
                ok = ok and good

            async def cell():
                return b"".join([(await rd(CELL + k * 0x800, 2)) for k in range(8)])

            await c("disk_insert", {"drive": "A", "path": "disk/elite128.dsk"})
            await c("sna_load", {"path": "output/docked128.sna"})
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            glyphs = {}
            font = await rd(FONT, 0x300)
            for d in range(1, 10):
                g = font[(0x30 + d - 0x20) * 8:(0x30 + d - 0x20) * 8 + 8]
                glyphs[d] = b"".join(expand(b) for b in g)

            await tap("1", 0.3, 25)                                   # launch
            await tap("5", 0.2, 2)                                    # the galactic chart in flight
            await c("memory_write", {"address": COUNT, "data": "14"})
            seen = set()
            bad = 0
            for _ in range(10):
                await c("run", {"max_us": 250_000, "timeout_s": 60})
                cb = await cell()
                hit = [d for d, gl in glyphs.items() if gl == cb]
                if hit:
                    seen.add(hit[0])
                else:
                    bad += 1
                    print("   cell", cb.hex(), flush=True)
            check("chart: every sample of the count cell is exactly one digit (no pile-up)", bad == 0, f"{bad} bad samples")
            check("chart: the digit changes while it counts down", len(seen) >= 2, str(sorted(seen)))
            await tap("1", 0.2, 1.5)                                  # front view again
            await c("memory_write", {"address": COUNT, "data": "1E"})
            await c("run", {"max_us": 400_000, "timeout_s": 60})
            cb = await cell()
            check("front view: the digit shows, in pen 3 or on the view", any(b for b in cb))
    print("ALL OK" if ok else "FAILURES")
    raise SystemExit(0 if ok else 1)


asyncio.run(main())
