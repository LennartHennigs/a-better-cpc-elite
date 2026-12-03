#!/usr/bin/env python3
"""A special cargo job survives the disk menu's save and load (128K, docs/_special_cargo_plan.md): the five job bytes at &3928 are written into the file and read back, and the game's own
default (a new game, or a file without a job) fails the check byte. Drives FileMenu as test_parked_save128.py does, on a writable copy of the disk.
usage (from work/xray, absolute script path):  PATH=$HOME/.local/bin:$PATH <cpcxray python> -I /ABS/tools/tests/test_jobsave128.py        prints ALL OK
"""
import asyncio
import itertools
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import special_cargo_model as sc  # noqa: E402
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

MARK = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0xAA
LO, HI = 0xA600, 0xC000
OUT = Path("output")
DISK = "disk/jobsave128.dsk"


async def main():
    shutil.copy("disk/elite128.dsk", DISK)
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

            async def key(k, hold=250_000, after=12_000_000):
                await c("key_press", {"key": k})
                await c("run", {"max_us": hold, "timeout_s": 60})
                await c("key_release", {"key": k})
                await c("run", {"max_us": after, "timeout_s": 120})

            async def typ(t):
                await c("type_text", {"text": t, "wait": False})
                await c("run", {"max_us": 6_000_000, "timeout_s": 120})
                await c("run", {"max_us": 15_000_000, "timeout_s": 120})

            async def rd(a, n):
                return bytes.fromhex((await c("memory_read", {"address": a, "length": n}))["hex"])

            ok = True

            def check(name, good, detail=""):
                nonlocal ok
                print(("ok   " if good else "FAIL ") + name + (("  " + detail) if detail else ""), flush=True)
                ok = ok and good

            await c("disk_insert", {"drive": "A", "path": DISK, "writable": True})
            await c("sna_load", {"path": "output/docked128.sna"})
            await c("run", {"max_us": 500_000, "timeout_s": 60})
            default = await rd(0x3928, 7)
            check("the default sun bytes are not a job", not sc.job_valid(list(default)), default.hex())
            job = bytes([0x93, 0x40, 0x07, 0x85, sc.check_byte(0x93, 0x40, 0x07, 0x85), 0x02, 0x07])
            await c("memory_write", {"address": 0x3928, "data": job.hex()})
            sp = (await c("registers_get"))["sp"] - 2
            await c("memory_write", {"address": sp, "data": "00 9F"})
            await c("registers_set", {"values": {"sp": sp, "pc": 0x0D28}})      # FileMenu
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            await key("2")                                   # save
            await typ("TEST\n")
            files = [f["name"] for f in (await c("disk_catalog", {"drive": "A"}))["files"]]
            check("the save worked", "2.BIN" in files, str(files))
            check("saving left the job bytes alone", await rd(0x3928, 7) == job, (await rd(0x3928, 7)).hex())
            await c("memory_write", {"address": 0x3928, "data": "00 00 00 00 00 00 00"})
            await key("1")                                   # load
            await key("del", after=500_000)
            await typ("2")
            await key("return")
            got = await rd(0x3928, 7)
            check("the load brought the job back", got == job, got.hex())
    print("ALL OK" if ok else "FAIL")


asyncio.run(main())
