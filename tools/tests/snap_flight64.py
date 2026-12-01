#!/usr/bin/env python3
"""Make the start state of the 64K flight tests for the German and French stock games: boot the original disk, start a new commander, launch and save `output/flight64_LANG.sna` (the game just launched, like
output/firebird_in_flight.sna for the English one) and a picture `output/flight64_LANG.png`.

usage (from work/xray, absolute script path):  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/snap_flight64.py de|fr
Needs work/xray/disk/Elite_DE_cracked.dsk (German) or work/xray/disk/Elite_FR_firebird.dsk (French), copies of the disks in disks/. The keys are the same in both games (N = no saved commander, Space, F1 = launch);
the French game starts with RUN"EL, the German one with RUN"ELITE.
"""
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

LANG = sys.argv[1] if len(sys.argv) > 1 else "de"
DISK, RUN = {"de": ("disk/Elite_DE_cracked.dsk", 'RUN"ELITE\\n'), "fr": ("disk/Elite_FR_firebird.dsk", 'RUN"EL\\n')}[LANG]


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

            async def press(key, hold=1.4, after=6):
                await c("key_press", {"key": key})
                await c("run", {"max_us": int(hold * 1e6), "timeout_s": 120})
                await c("key_release", {"key": key})
                await c("run", {"max_us": int(after * 1e6), "timeout_s": 120})

            await c("disk_insert", {"drive": "A", "path": DISK})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            await c("type_text", {"text": RUN.replace("\\n", "\n"), "wait": False})
            await c("run", {"max_us": 30_000_000, "timeout_s": 120})
            await c("screen_image", {"path": f"output/flight64_{LANG}_title.png"})
            await press("n", 1.4, 6)
            await press("space", 1.4, 10)
            await c("screen_image", {"path": f"output/flight64_{LANG}_docked.png"})
            await press("f1", 1.4, 12)
            await c("screen_image", {"path": f"output/flight64_{LANG}.png"})
            await c("sna_save", {"path": f"output/flight64_{LANG}.sna"})
            print(f"saved output/flight64_{LANG}.sna", flush=True)


asyncio.run(main())
