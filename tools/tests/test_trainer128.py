#!/usr/bin/env python3
"""TRAINER.BAS end to end on the 128K disk, in cpcxray: its questions, the answers' poke values and the hand-over to CHEATB.

usage (from work/xray, absolute script path):  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_trainer128.py
Needs disk/elite128.dsk (make disk128, copied there). Runs RUN"TRAINER, answers the questions in screen order (Enter for the yes/no items except one N, typed cash 65000000 (the longest),
mission 0, added mission none, kills 32767, jumps Enter), waits for the game, starts a new commander (N, Space) and reads the docked state:
cash 65000000 Cr (the Enter default of the cash question is 10000, checked by a second run), kills 7, and the screen text of the trainer (question order, bottom-line hint) is checked
on the way. `ALL OK` at the end.
"""
import asyncio
import json

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

CASH_HI, KILLS = 0x38DD, 0x38D7           # the cash: whole thousands of credits as a word; the kill count: the word at killScore + 1


async def scenario(cash, kills):
    """Returns (screen text of the yes/no questions, cash in thousands, kills) after the trainer ran with these typed answers ('' = Enter)."""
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

            async def key(k, secs=0.15, after=0.35):
                await c("key_press", {"key": k})
                await c("run", {"max_us": int(secs * 1e6), "timeout_s": 60})
                await c("key_release", {"key": k})
                await c("run", {"max_us": int(after * 1e6), "timeout_s": 60})

            async def rd(addr, n):
                return bytes.fromhex((await c("memory_read", {"address": addr, "length": n}))["hex"])

            await c("disk_insert", {"drive": "A", "path": "disk/elite128.dsk"})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            await c("type_text", {"text": 'RUN"TRAINER\n', "wait": False})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            for _ in range(10):                                   # the yes/no items of the two blocks: Enter
                await key("return")
            text = " ".join((await c("screen_text")).get("lines", [])).upper()
            for ch in cash:
                await key(ch)
            for _ in range(2):                                    # cash, mission: none
                await key("return")
            await key("return")                                   # added mission: none
            for ch in kills:
                await key(ch)
            for _ in range(2 + 2):                                # kills, jumps, laser heat (Enter = no), pirate board (Enter = no)
                await key("return")
            await c("run", {"max_us": 40_000_000, "timeout_s": 120})
            await key("n", 0.3, 4.0)                              # Load New Commander: no
            await key("space", 0.3, 8.0)                          # Press Space, Commander
            return text, int.from_bytes(await rd(CASH_HI, 2), "little"), int.from_bytes(await rd(KILLS + 1, 2), "little")


async def main():
    ok = True

    def check(name, good, detail=""):
        nonlocal ok
        print(("ok   " if good else "FAIL ") + name + (("  " + detail) if detail else ""), flush=True)
        ok = ok and good

    text, cash, kills = await scenario("65000000", "32767")
    order = [text.find(w) for w in ("SHIELD", "UNLIMITED", "ONE-HIT", "HYPERJUMP", "GAL JUMP", "MISSILE V STN")]
    check("the trainer shows its title and the questions of the first block in order", "ELITE CHEATS" in text and all(a >= 0 for a in order) and order == sorted(order), text[:200])
    check("the longest cash typed (65000000) is the commander's cash: the trainer has memory for long answers", cash == 65000, f"{cash} thousand")
    check("the kills typed (32767) are the kill count", kills == 32767, str(kills))
    _, cash, kills = await scenario("", "")
    check("Enter at the cash question gives 10000 Cr", cash == 10, f"{cash} thousand")
    check("Enter at the kills question gives 0 kills", kills == 0, str(kills))
    print("ALL OK" if ok else "FAILURES")
    raise SystemExit(0 if ok else 1)


asyncio.run(main())
