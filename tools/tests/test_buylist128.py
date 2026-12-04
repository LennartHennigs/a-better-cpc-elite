#!/usr/bin/env python3
"""The numbered buy list of the 128K build (BUY_LIST, overlay B: src/elite128/missions_overlay_b.asm) in cpcxray.

Build first:  python3 -I tools/build_dsk128.py && cp build/elite128.dsk work/xray/disk/, and make output/docked128.sna with tools/tests/snap_docked128.py (the snapshot holds LARGEAXX).
usage (from work/xray):  ~/.local/share/uv/tools/cpcxray/bin/python -I <this file> [disk/elite128.dsk]

Starts from output/docked128.sna with plenty of cash and 40 t of hold, opens the buy screen (key 2) and checks: all 17 goods are rows (row n = good n - 1, the empty ones with a dash),
then picks row 2 (the key 2) and row 10 (the keys 1 and 0) in turn and buys the most with A: the held amount of that good is min(stock, 40) for a good counted in tonnes (stock for kg and g goods), and the screen is the list again
(the bought good has less stock); a third run first picks a good that is not for sale (a beep, no prompt, nothing bought) and then row 2. Screenshots output/buylist_*.png.
"""
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]

DISK = sys.argv[1] if len(sys.argv) > 1 else "disk/elite128.dsk"
HOLD, CASH, SPACE, STOCK = 0x38E2, 0x38DD, 0x38F3, 0x3915


async def main():
    params = StdioServerParameters(command="cpcxray", args=["mcp", "--config", "config/cpc6128.toml"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()

            async def c(n, a=None):
                x = await s.call_tool(n, a or {})
                t = "".join(getattr(i, "text", "") for i in x.content)
                try:
                    return json.loads(t)
                except ValueError:
                    return t

            async def rd(addr, n=1):
                return bytes.fromhex((await c("memory_read", {"address": addr, "length": n}))["hex"])

            async def tap(key, secs=0.25, after=0.8):
                await c("key_press", {"key": key})
                await c("run", {"max_us": int(secs * 1e6), "timeout_s": 60})
                await c("key_release", {"key": key})
                await c("run", {"max_us": int(after * 1e6), "timeout_s": 60})

            await c("disk_insert", {"drive": "A", "path": DISK})
            ok = True
            for row, empty_first in ((2, False), (10, False), (2, True)):     # one digit finishes at once; a 1 waits for the second digit; an empty row first beeps and changes nothing
                await c("sna_load", {"path": "output/docked128.sna"})
                await c("memory_write", {"address": HOLD, "data": " ".join(["00"] * 17)})
                await c("memory_write", {"address": CASH, "data": "4C 00 40 4B"})        # 5,000,000 (high word first)
                await c("memory_write", {"address": SPACE, "data": "28"})
                stock = list(await rd(STOCK, 17))
                await tap("2", 0.25, 1.0)
                tag = f"{row}{'e' if empty_first else ''}"
                await c("screen_image", {"path": f"output/buylist_list_{tag}.png"})
                good = (await rd(0x3E4E))[0] == 17          # all 17 goods were listed (the row loop ended at 17), empty ones too
                ok &= good
                print(f"{'ok  ' if good else 'FAIL'} list: all 17 rows drawn, goods in stock {[g for g in range(17) if stock[g]]}", flush=True)
                if empty_first:
                    e = stock.index(0)
                    await tap(str(e + 1), 0.08, 0.8)            # the number of a good that is not for sale (single digit here)
                    good = (await rd(0x3E4E))[0] == 17 and list(await rd(HOLD, 17)) == [0] * 17
                    ok &= good
                    print(f"{'ok  ' if good else 'FAIL'} row {e + 1} (good {e}, no stock): no prompt, nothing bought", flush=True)
                g = row - 1
                if not stock[g]:
                    continue
                for d in str(row):
                    await tap(d, 0.08, 0.6)                 # a longer hold repeats the key (the key delay is short): 1 would become 11
                await c("screen_image", {"path": f"output/buylist_prompt_{tag}.png"})
                await c("key_press", {"key": "a"})
                await c("run", {"max_us": 250_000, "timeout_s": 60})
                await c("key_release", {"key": "a"})
                await c("run", {"max_us": 6_000_000, "timeout_s": 60})
                await c("screen_image", {"path": f"output/buylist_after_{tag}.png"})
                held = (await rd(HOLD + g))[0]
                tonnes = g < 13 or g == 16
                expect = min(stock[g], 40) if tonnes else stock[g]
                good = held == expect
                ok &= good
                print(f"{'ok  ' if good else 'FAIL'} row {row} = good {g} (stock {stock[g]}, {'t' if tonnes else 'kg/g'}): bought {held}, expected {expect}", flush=True)
                stock2 = list(await rd(STOCK, 17))
                good = stock2[g] == stock[g] - held and (await rd(0x3E4E))[0] == 17
                ok &= good
                print(f"{'ok  ' if good else 'FAIL'} the list was drawn again: stock of good {g} {stock[g]} -> {stock2[g]}", flush=True)
            # the digits 2 to 9 at the quantity prompt buy at once, as on the equipment screen, even when a two-digit quantity would be possible: Liquor/Wines, stock 39, the digit 3
            await c("sna_load", {"path": "output/docked128.sna"})
            await c("memory_write", {"address": HOLD, "data": " ".join(["00"] * 17)})
            await c("memory_write", {"address": CASH, "data": "4C 00 40 4B"})
            await c("memory_write", {"address": SPACE, "data": "28"})
            stock = list(await rd(STOCK, 17))
            await tap("2", 0.25, 1.0)
            await tap("5", 0.08, 0.8)                      # row 5: Liquor/Wines
            await tap("3", 0.08, 2.5)                      # 3 t: bought at once (30 would have been possible)
            held = (await rd(HOLD + 4))[0]
            good = held == 3 and stock[4] >= 30 and (await rd(0x3E4E))[0] == 17
            ok &= good
            print(f"{'ok  ' if good else 'FAIL'} the digit 3 at the quantity prompt (stock {stock[4]}) bought {held} t without Return", flush=True)
            print("ALL OK" if ok else "FAILURES")
            sys.exit(0 if ok else 1)


asyncio.run(main())
