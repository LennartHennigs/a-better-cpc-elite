#!/usr/bin/env python3
"""Byte coverage of the 128K build in flight (cpcxray): which instruction bytes run while random keys are pressed (2 s of play per chunk, a CSV trace per chunk, merged into COVDIR/covered.json).
usage (from work/xray, own python, absolute path): COVDIR=/abs/dir cover128.py [CHUNKS=40] [SEED=1]. Needs output/flight128.sna and disk/elite128.dsk (SNA= another start state). About 12 s per chunk.
Then tools/cover128_report.py (listings: sjasmplus --lst of src/elite128/commonxx.asm and common2x.asm into COVDIR as cx.lst and c2.lst). docs/_cold_code_survey.md.
"""
import asyncio, json, os, random, re, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
S = os.environ.get("COVDIR", "work/cover128")
os.makedirs(S, exist_ok=True)
CHUNKS = int(sys.argv[1]) if len(sys.argv) > 1 else 40
random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
KEYS = list("abcdefghijklmnopqrstuvwxyz0123456789") + ["space", "enter", "cursor_left", "cursor_right", "cursor_up", "cursor_down", "tab"]
LINE = re.compile(r"^([0-9A-F]{4})  ((?:[0-9A-F]{2} ?){1,4})")
covered = {}
async def main():
    async with stdio_client(StdioServerParameters(command="cpcxray", args=["mcp","--config","config/cpc6128.toml"])) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize()
            async def c(n,a=None):
                x=await s.call_tool(n,a or {}); t="".join(getattr(i,"text","") for i in x.content)
                try: return json.loads(t)
                except ValueError: return t
            await c("disk_insert",{"drive":"A","path":"disk/elite128.dsk"})
            await c("sna_load",{"path":os.environ.get("SNA","output/flight128.sna")})
            for k in range(CHUNKS):
                key = random.choice(KEYS)
                await c("trace_start",{"start":0,"end":0xFFFF,"path":S+"/cov.csv"})
                await c("key_press",{"key":key})
                await c("run",{"max_us":random.choice([300_000,600_000]),"timeout_s":60})
                await c("key_release",{"key":key})
                await c("run",{"max_us":1_700_000,"timeout_s":60})
                await c("trace_stop",{})
                n = 0
                with open(S+"/cov.csv") as f:
                    for line in f:
                        m = LINE.match(line)
                        if m:
                            pc = int(m.group(1), 16); ln = len(m.group(2).split())
                            if covered.get(pc, 0) < ln: covered[pc] = ln
                            n += 1
                os.remove(S+"/cov.csv")
                print(f"chunk {k} key {key}: {n} instructions, {len(covered)} distinct", flush=True)
                json.dump(covered, open(S+"/covered.json","w"))
            print("DONE", flush=True)
asyncio.run(main())
