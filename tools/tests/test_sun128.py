#!/usr/bin/env python3
"""The sun close to the ship in the 128K build (crash found 2026-12-04: a disc that starts beyond the view ran the scan past the last line into the gaps of the screen page and overwrote resident code).

Starts from output/flight128.sna (test_flight128.py), writes the sun's position posDataSun (&1C26) and then the planet's (posDataPlanet, &1C2F) as 00 00 00  00 00 00  00 HH 00 (z high byte HH) for HH in a list that crashed before the fix
(&A0 to &A7, &C0, &D0) and others, runs 3 s and checks that the game is still running: the interrupt vector (&0038: jp &2815) and the first byte of myVBL (&2815: di) are intact and the program
counter is not in the firmware. Close positions end in "Game Over" (the sun burns the ship): that is fine. Screenshots output/sun128_HH.png. Prints ALL OK.
usage (from work/xray): cpcxray's python -I test_sun128.py. Needs output/flight128.sna of the current build and disk/elite128.dsk.
"""
import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

POS = (0x40, 0x80, 0xA0, 0xA4, 0xA7, 0xA8, 0xB0, 0xC0, 0xD0, 0xE0, 0xF0)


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

            await c("disk_insert", {"drive": "A", "path": os.environ.get("DISK128", "disk/elite128.dsk")})
            for what, addr, z in [("sun", 0x1C26, z) for z in POS] + [("planet", 0x1C2F, z) for z in POS]:      # the planet goes through the same disc routine
                await c("sna_load", {"path": os.environ.get("SNA", "output/flight128.sna")})
                await c("run", {"max_us": 1_200_000, "timeout_s": 60})
                await c("memory_write", {"address": addr, "data": "00 00 00 00 00 00 00 %02X 00" % z})
                await c("run", {"max_us": 3_000_000, "timeout_s": 60})
                vec = bytes.fromhex((await c("memory_read", {"address": 0x38, "length": 3}))["hex"])
                vbl = bytes.fromhex((await c("memory_read", {"address": 0x2815, "length": 1}))["hex"])
                pc = (await c("registers_get"))["pc"]
                await c("screen_image", {"path": f"output/{what}128_{z:02X}.png"})
                good = vec == bytes([0xC3, 0x15, 0x28]) and vbl == b"\xF3" and (pc >= 0x1A40 or pc == 0x38)      # 0x38 is the interrupt entry, a valid place for the sample
                ok &= good
                print(f"{'ok  ' if good else 'FAIL'} {what} z high byte &{z:02X}: vector {vec.hex()} myVBL {vbl.hex()} pc &{pc:04X}", flush=True)
    print("ALL OK" if ok else "FAILURES")
    sys.exit(0 if ok else 1)


asyncio.run(main())
