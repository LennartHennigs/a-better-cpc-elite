#!/usr/bin/env python3
"""Scenario coverage of the 128K build (cpcxray), merged into the covered.json of tools/cover128.py: launch from the docked snapshot, a forced kill (bit 4 of ix+32), a ram (a ship at z 0x10 to 0x30), the game over flag, todoMisJump and someHyperSpaceFunctions called, combat (planet and sun staged ahead, two Cobras, fire held, one very close for a ram), death (energy banks zeroed), EnterStation called, hyperspace key.
usage (from work/xray, own python, absolute path): P=/abs/COVDIR scen.py [launch|combat|death|dock|jump|kill|ram|over|misjump|disc ...]. Needs output/docked128.sna, output/flight128.sna, disk/elite128.dsk, COVDIR/covered.json (cover128.py) and work/elite128/c128.sym. The jump and death scenarios did not reach new code in the 2026-12-04 run (no target system, energy write ignored): see docs/_cold_code_survey.md. The address of EnterStation (&E61A) is from that build: look it up again.
"""
import asyncio, json, os, re, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
S = os.environ.get("P") or os.environ.get("COVDIR", "work/cover128")
SYM = {m.group(1): int(m.group(2), 16) for m in (re.match(r"(\w+):\s+EQU\s+0x([0-9A-Fa-f]+)", l) for l in open("/Users/lennart/Documents/repos/cpc elite/work/elite128/c128.sym")) if m}
TRAP = 0x9F00
LINE = re.compile(r"^([0-9A-F]{4})  ((?:[0-9A-F]{2} ?){1,4})")
covered = {int(k): v for k, v in json.load(open(S + "/covered.json")).items()}
only = sys.argv[1:]
async def main():
    async with stdio_client(StdioServerParameters(command="cpcxray", args=["mcp","--config","config/cpc6128.toml"])) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize()
            async def c(n,a=None):
                x=await s.call_tool(n,a or {}); t="".join(getattr(i,"text","") for i in x.content)
                try: return json.loads(t)
                except ValueError: return t
            async def traced(us, name):
                await c("trace_start",{"start":0,"end":0xFFFF,"path":S+"/cov.csv"})
                rep = await c("run",{"max_us":us,"timeout_s":120})
                await c("trace_stop",{})
                await merge(name)
                return rep
            async def merge(name):
                n = 0
                with open(S+"/cov.csv") as f:
                    for line in f:
                        m = LINE.match(line)
                        if m:
                            pc = int(m.group(1), 16); ln = len(m.group(2).split())
                            if covered.get(pc, 0) < ln: covered[pc] = ln
                            n += 1
                os.remove(S+"/cov.csv")
                json.dump(covered, open(S+"/covered.json","w"))
                print(f"{name}: {n} instructions, {len(covered)} distinct", flush=True)
            async def load(sna):
                await c("disk_insert",{"drive":"A","path":"disk/elite128.dsk"})
                await c("sna_load",{"path":sna})
                await c("run",{"max_us":1_500_000,"timeout_s":60})
            async def call(addr, **regs):
                sp = (await c("registers_get"))["sp"] - 2
                await c("memory_write", {"address": sp, "data": "%02X %02X" % (TRAP & 255, TRAP >> 8)})
                await c("registers_set", {"values": {"sp": sp, "pc": addr, **regs}})
                return await c("run", {"max_us": 2_000_000, "timeout_s": 60})
            async def stop_at_loop():
                bp = (await c("breakpoint_add", {"address": SYM["handleEntitys"], "kind": "pc"}))["id"]
                rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
                await c("breakpoint_remove", {"breakpoint_id": bp})
                return rep
            if not only or "launch" in only:
                await load("output/docked128.sna")
                await c("key_press",{"key":"1"}); await traced(400_000,"launch press"); await c("key_release",{"key":"1"})
                for k in range(3): await traced(4_000_000,f"launch run {k}")
            if not only or "combat" in only:
                await load("output/flight128.sna")
                await stop_at_loop()
                saved = await c("registers_get")
                trap = (await c("breakpoint_add", {"address": TRAP, "kind": "pc"}))["id"]
                await c("memory_write", {"address": 0x1C2F, "data": "00 00 00  00 00 00  00 20 00"})   # planet ahead
                await c("memory_write", {"address": 0x1C26, "data": "00 10 00  00 10 80  00 30 00"})   # sun ahead, up-left
                for z, t in ((0x0300, 10), (0x0040, 16)):
                    await call(SYM["lookforFreeSlot"])
                    ix = (await c("registers_get"))["ix"]
                    await call(SYM["spawnShip"], a=t, ix=ix)
                    ix = (await c("registers_get"))["ix"]
                    for off, val in ((0,0),(1,0),(2,0),(3,0),(4,0),(5,0),(6,z&255),(7,z>>8),(8,0)):
                        await c("memory_write", {"address": ix+off, "data": "%02X" % val})
                    await call(SYM["setDirectionofEntity"], ix=ix)
                    await c("registers_set", {"values": {k: saved[k] for k in ("af","bc","de","hl","ix","iy","sp","pc") if k in saved}})
                    await c("breakpoint_remove", {"breakpoint_id": trap})
                    await c("key_press",{"key":"space"})
                    for k in range(3): await traced(3_000_000, f"combat z={z:04X} {k}")
                    await c("key_release",{"key":"space"})
                    trap = (await c("breakpoint_add", {"address": TRAP, "kind": "pc"}))["id"]
                    await stop_at_loop(); saved = await c("registers_get")
            if not only or "death" in only:
                await load("output/flight128.sna")
                await c("memory_write", {"address": SYM["shipEnergyBank1"], "data": "00 00 00 00 00 00 00"})
                for k in range(4): await traced(3_000_000, f"death {k}")
            if not only or "dock" in only:
                await load("output/flight128.sna")
                await stop_at_loop()
                await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
                await c("trace_start",{"start":0,"end":0xFFFF,"path":S+"/cov.csv"})
                await call(0xE61A)    # EnterStation
                await c("trace_stop",{}); await merge("EnterStation")
                for k in range(3): await traced(4_000_000, f"after EnterStation {k}")
            if not only or "jump" in only:
                await load("output/flight128.sna")
                await c("key_press",{"key":"h"}); await traced(500_000,"hyperspace press"); await c("key_release",{"key":"h"})
                for k in range(4): await traced(4_000_000,f"hyperspace run {k}")
            async def stage(t, x, y, z, flagset=0):
                await call(SYM["lookforFreeSlot"])
                ix = (await c("registers_get"))["ix"]
                await call(SYM["spawnShip"], a=t, ix=ix)
                ix = (await c("registers_get"))["ix"]
                for off, val in ((0,x&255),(1,x>>8),(2,0),(3,y&255),(4,y>>8),(5,0),(6,z&255),(7,z>>8),(8,0)):
                    await c("memory_write", {"address": ix+off, "data": "%02X" % val})
                await call(SYM["setDirectionofEntity"], ix=ix)
                return ix
            if not only or "kill" in only:
                await load("output/flight128.sna")
                await stop_at_loop()
                saved = await c("registers_get")
                await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
                ix = await stage(10, 0, 0, 0x0300)
                fl = int((await c("memory_read", {"address": ix+32, "length": 1}))["hex"], 16)
                await c("memory_write", {"address": ix+32, "data": "%02X" % ((fl | 0x10) & ~0xC0)})
                await c("memory_write", {"address": ix+34, "data": "FF"})
                await c("registers_set", {"values": {k: saved[k] for k in ("af","bc","de","hl","ix","iy","sp","pc") if k in saved}})
                for k in range(3): await traced(2_000_000, f"kill {k}")
            if not only or "ram" in only:
                for z in (0x0010, 0x0020, 0x0030):
                    await load("output/flight128.sna")
                    await stop_at_loop()
                    saved = await c("registers_get")
                    await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
                    ix = await stage(10, 0, 0, z)
                    await c("memory_write", {"address": ix+27, "data": "00"})
                    await c("registers_set", {"values": {k: saved[k] for k in ("af","bc","de","hl","ix","iy","sp","pc") if k in saved}})
                    await traced(1_500_000, f"ram z={z:04X}")
            if not only or "over" in only:
                await load("output/flight128.sna")
                await c("memory_write", {"address": 0x1C3B, "data": "01"})
                for k in range(5): await traced(3_000_000, f"game over {k}")
            if not only or "misjump" in only:
                await load("output/flight128.sna")
                await stop_at_loop()
                await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
                for name, addr in (("todoMisJump", 0xCBEC), ("someHyperSpaceFunctions", 0xCBB7)):
                    await c("trace_start",{"start":0,"end":0xFFFF,"path":S+"/cov.csv"})
                    await call(addr)
                    await c("trace_stop",{}); await merge(name)
            if not only or "disc" in only:
                await load("output/flight128.sna")
                await stop_at_loop()
                await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
                await c("trace_start",{"start":0,"end":0xFFFF,"path":S+"/cov.csv"})
                for entry in ("todoDrawFilledCircle", "CircleEntrypoint1", "clearCircle"):
                    for flags in range(16):
                        for y in (0x20, 0x70, 0xFF):
                            for x in (0x30, 0x90):
                                for radius in (0x40, 0x69):
                                    await c("memory_write", {"address": SYM["circleOffsetY"], "data": "%02X %02X %02X %02X" % (y, x, flags, radius)})
                                    await call(SYM[entry])
                await c("trace_stop",{}); await merge("discs")
            print("DONE", flush=True)
asyncio.run(main())
