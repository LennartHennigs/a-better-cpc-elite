#!/usr/bin/env python3
"""LASER_SOUND (128K): laserSfx (commonxx.asm) copies the sound of laser type 1-4 into effect 4 (sfxRegFunc5, sfxFunc5), in cpcxray from output/flight128.sna.

usage (from work/xray, absolute script path):  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_lasersound128.py
Calls laserSfx with C = 1..4 (and 0 and 9, which count as mining) and compares E, D, period and the opcode of sfxFunc5 with the table; BC and DE must be kept and bit 4 of
sfxFlags1Bitmap set. `ALL OK` at the end; skips with `ALL OK (skipped: ...)` without LASER_SOUND in config.inc. Needs disk/elite128.dsk and work/elite128/c128.sym (check_src128.sh).
"""
import asyncio
import json
import re
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
if not re.search(r"^\s*DEFINE LASER_SOUND\b", (ROOT / "src/elite128/config.inc").read_text(), re.M):
    print("ALL OK (skipped: config.inc does not define LASER_SOUND)")
    sys.exit(0)
sys.path.insert(0, str(ROOT / "tools"))
from symfile import read_sym      # noqa: E402

sym = read_sym(ROOT / "work/elite128/c128.sym", "handleEntitys", "laserSfx", "sfxRegFunc5", "sfxFunc5", "sfxFlags1Bitmap")
DISK = "disk/elite128.dsk"
SNA = "output/flight128.sna"
TRAP = 0x9F00
TAB = {1: (25, 7, 100, 0x2B), 2: (20, 14, 241, 0x23), 3: (20, 14, 326, 0x23), 4: (20, 14, 173, 0x23)}   # E, D, period, opcode (dec hl / inc hl)
TAB[0] = TAB[9] = TAB[4]                                  # a type outside 1-4 counts as mining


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

            async def rd(addr, n):
                return bytes.fromhex((await c("memory_read", {"address": addr, "length": n}))["hex"])

            await c("disk_insert", {"drive": "A", "path": DISK})
            await c("sna_load", {"path": SNA})
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            await c("breakpoint_add", {"address": sym["handleEntitys"], "kind": "pc"})
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert isinstance(rep, dict) and rep.get("reason") == "breakpoint", rep
            await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
            for t in (1, 2, 3, 4, 0, 9):
                sp = (await c("registers_get"))["sp"] - 2
                await c("memory_write", {"address": sp, "data": "%02X %02X" % (TRAP & 255, TRAP >> 8)})
                await c("memory_write", {"address": sym["sfxFlags1Bitmap"], "data": "00"})
                await c("registers_set", {"values": {"sp": sp, "pc": sym["laserSfx"], "bc": 0x1200 + t, "de": 0x3456}})
                await c("run", {"max_us": 500_000, "timeout_s": 60})
                g = await c("registers_get")
                reg = await rd(sym["sfxRegFunc5"], 7)
                got = (reg[1], reg[3], reg[5] | reg[6] << 8, (await rd(sym["sfxFunc5"], 1))[0])
                flag = (await rd(sym["sfxFlags1Bitmap"], 1))[0] & 0x10
                good = got == TAB[t] and g["pc"] == TRAP and g["bc"] == 0x1200 + t and g["de"] == 0x3456 and flag
                print(("ok   " if good else "FAIL ") + f"type {t}: E,D,period,opcode = {got}, want {TAB[t]}, flag {flag}", flush=True)
                ok = ok and good
    print("ALL OK" if ok else "FAIL")


asyncio.run(main())
