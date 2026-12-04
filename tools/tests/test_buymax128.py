#!/usr/bin/env python3
"""The A key at the quantity prompt of the buy screen buys the most (BUY_MAX, overlay B: src/elite128/missions_overlay_b.asm) on the 128K build, in cpcxray.

Build first:  python3 -I tools/build_dsk128.py && cp build/elite128.dsk work/xray/disk/, and make output/docked128.sna with tools/tests/snap_docked128.py (the snapshot holds LARGEAXX).
usage (from work/xray):  ~/.local/share/uv/tools/cpcxray/bin/python -I <this file> [disk/elite128.dsk [nolist]]

Starts from output/docked128.sna, opens the buy screen (key 2; with the numbered list the key 1 then picks the first row) and presses A at the quantity prompt of Food (counted in tonnes). The price is the cash difference per unit.
Cases: rich with 20 t free -> min(stock, 20); stock 3 -> 3; poor -> as many as the cash pays (n * price <= cash < (n + 1) * price); no free hold -> nothing bought, cash unchanged.
"""
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

DISK = sys.argv[1] if len(sys.argv) > 1 else "disk/elite128.dsk"
LIST = len(sys.argv) < 3 or sys.argv[2] != "nolist"      # the buy screen is the numbered list (BUY_LIST on); pass `nolist` for a build without it
HOLD, CASH, SPACE, STOCK0 = 0x38E2, 0x38DD, 0x38F3, 0x3915      # the cash is two words, the high one first (&38DD, then &38DF); STOCK0: the stock of the first good (the pointer starts at &3914 and steps before it reads)
# name: (cash, free hold, stock of the first good or None)
CASES = {"rich_20t": (5_000_000, 20, None), "stock_3": (5_000_000, 20, 3), "poor": (60, 20, None), "no_space": (5_000_000, 0, None)}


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

            async def tap(key, secs=0.5, after=0.6):
                await c("key_press", {"key": key})
                await c("run", {"max_us": int(secs * 1e6), "timeout_s": 60})
                await c("key_release", {"key": key})
                await c("run", {"max_us": int(after * 1e6), "timeout_s": 60})

            await c("disk_insert", {"drive": "A", "path": DISK})
            ok = True
            for name, (cash0, space, stock) in CASES.items():
                await c("sna_load", {"path": "output/docked128.sna"})
                await c("memory_write", {"address": HOLD, "data": " ".join(["00"] * 17)})
                await c("memory_write", {"address": CASH, "data": " ".join("%02X" % b for b in (cash0 >> 16).to_bytes(2, "little") + (cash0 & 0xFFFF).to_bytes(2, "little"))})
                await c("memory_write", {"address": SPACE, "data": "%02X" % space})
                if stock is not None:
                    await c("memory_write", {"address": STOCK0, "data": "%02X" % stock})
                stock0 = (await rd(STOCK0))[0]
                await tap("2", 0.25)                        # the buy screen: the first prompt waits for a key (a key held longer is read as the first quantity digit)
                if LIST:
                    await tap("1", 0.08, 0.5)                   # BUY_LIST: the first row (Food) opens its quantity prompt (a 1 waits for a second digit when there are 10 rows or more: Return)
                    await tap("enter", 0.08, 0.8)
                await c("screen_image", {"path": f"output/buymax_{name}_menu.png"})
                await c("key_press", {"key": "a"})
                await c("run", {"max_us": 250_000, "timeout_s": 60})
                await c("key_release", {"key": "a"})
                await c("run", {"max_us": 5_000_000, "timeout_s": 60})
                await c("screen_image", {"path": f"output/buymax_{name}_after.png"})
                n = (await rd(HOLD))[0]
                raw = await rd(CASH, 4)
                cash1 = (int.from_bytes(raw[:2], "little") << 16) | int.from_bytes(raw[2:], "little")
                if n:
                    price = (cash0 - cash1) // n
                    if name == "rich_20t":
                        good = n == min(stock0, 20) and price > 0
                    elif name == "stock_3":
                        good = n == 3
                    elif name == "poor":
                        good = n * price <= cash0 < (n + 1) * price and n <= min(stock0, space)
                    else:
                        good = False
                else:
                    price = 0
                    good = name == "no_space" and cash1 == cash0
                ok &= good
                print(f"{'ok  ' if good else 'FAIL'} {name:9s} stock {stock0:3d} space {space:2d}: bought {n} t, cash {cash0}->{cash1} (price {price})", flush=True)
            print("ALL OK" if ok else "FAILURES")
            sys.exit(0 if ok else 1)


asyncio.run(main())
