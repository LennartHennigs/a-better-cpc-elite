#!/usr/bin/env python3
"""128K disc routine: DIRECT_DRAW against the bitmap build, for 320 placements of a disc (planet, sun) around and across the edges of the view.

usage (from work/xray, absolute script path):
  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_discs128.py disk/elite128.dsk disk/elite128_bitmap.dsk
At a handleEntitys stop in flight the view is cleared and `todoDrawFilledCircle` is called with circleOffsetY, circleOffsetXlo, the flag byte and the radius set (all 16 flag
combinations, five y offsets, two x offsets, two radii). The view (lines 1-126; the frame overdraws lines 0 and 127) is hashed and must equal the bitmap build's. The second disk is
the build with `DEFINE DIRECT_DRAW` commented out in `config.inc` (see tools/tests/README.md, test_scenes128). A disc that reaches past the bottom of the view used to be dropped
near the edge (the row check of the right-hand scanline end allowed lines 2-125 only), so the planet vanished instead of coming in from the bottom: this test was made for that.
Runs about two minutes per disk. Prints `ALL OK` or `FAIL`.
"""
import asyncio
import hashlib
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from symfile import read_sym      # noqa: E402

sym = read_sym(ROOT / "work/elite128/c128.sym", "handleEntitys", "todoDrawFilledCircle", "ClearBitmap", "circleOffsetY")
TRAP = 0x9F00
DIRECT_DISK, BITMAP_DISK = sys.argv[1], sys.argv[2]


async def sweep(disk, direct):
    res = {}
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

            async def call(addr):
                sp = (await c("registers_get"))["sp"] - 2
                await c("memory_write", {"address": sp, "data": "%02X %02X" % (TRAP & 255, TRAP >> 8)})
                await c("registers_set", {"values": {"sp": sp, "pc": addr}})
                return await c("run", {"max_us": 2_000_000, "timeout_s": 60})

            async def rd(addr, n):
                return bytes.fromhex((await c("memory_read", {"address": addr, "length": n}))["hex"])

            await c("disk_insert", {"drive": "A", "path": disk})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            await c("type_text", {"text": 'RUN"ELITE128\n', "wait": False})
            await c("run", {"max_us": 30_000_000, "timeout_s": 120})
            await tap("n", 1.4, 6)
            await tap("space", 1.4, 10)
            await tap("1", 1.4, 14)           # launch
            await c("breakpoint_add", {"address": sym["handleEntitys"], "kind": "pc"})
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert isinstance(rep, dict) and rep.get("reason") == "breakpoint", rep
            await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
            for flags in range(16):
                for y in (0x20, 0x50, 0x70, 0xA0, 0xFF):
                    for x in (0x30, 0x90):
                        for radius in (0x40, 0x69):
                            await call(sym["ClearBitmap"])
                            await c("memory_write", {"address": sym["circleOffsetY"], "data": "%02X %02X %02X %02X" % (y, x, flags, radius)})
                            await call(sym["todoDrawFilledCircle"])
                            if direct:      # screen layout: line y at &4000 + (y & 7) * &800 + (y >> 3) * &40
                                v = b"".join([(await rd(0x4000 + 0x800 * blk, 0x400)) + b"\0" * 0x400 for blk in range(8)])
                                rows = [v[(ln & 7) * 0x800 + (ln >> 3) * 0x40 + 2:(ln & 7) * 0x800 + (ln >> 3) * 0x40 + 62] for ln in range(128)]
                            else:           # the linear bitmap at &A000, 64 bytes a line
                                v = b"".join([await rd(0xA000 + 0x800 * k, 0x800) for k in range(4)])
                                rows = [v[ln * 64 + 2:ln * 64 + 62] for ln in range(128)]
                            res[f"{flags},{y},{x},{radius}"] = hashlib.md5(b"".join(rows[1:127])).hexdigest()[:8]
    return res


async def main():
    on = await sweep(DIRECT_DISK, True)
    off = await sweep(BITMAP_DISK, False)
    bad = [k for k in on if on[k] != off[k]]
    for k in bad[:10]:
        print("FAIL flags,y,x,radius =", k)
    print(f"{len(on) - len(bad)} of {len(on)} placements equal the bitmap build")
    print("ALL OK" if not bad else "FAIL")
    sys.exit(1 if bad else 0)


asyncio.run(main())
