#!/usr/bin/env python3
"""Special cargo jobs (128K, SPECIAL_CARGO in config.inc; docs/_special_cargo_plan.md), in cpcxray from output/docked128.sna (snap_docked128.py).

usage (from work/xray, absolute script path):  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_specialcargo128.py
Steps so far: 1. key 2 (Buy Cargo), key M at the quantity prompt: the overlay J is copied from RAM bank 5 to mxOverlayBase and run (a pc breakpoint there fires, the bytes at
mxOverlayBase equal the J overlay, nothing past &1A3F is touched). `ALL OK` at the end; skips with `ALL OK (skipped: ...)` without SPECIAL_CARGO.
Needs disk/elite128.dsk (make disk128, copied) and work/elite128/c128.sym (check_src128.sh).
"""
import asyncio
import json
import re
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
if not re.search(r"^\s*DEFINE SPECIAL_CARGO\b", (ROOT / "src/elite128/config.inc").read_text(), re.M):
    print("ALL OK (skipped: config.inc does not define SPECIAL_CARGO)")
    sys.exit(0)
sys.path.insert(0, str(ROOT / "tools"))
from symfile import assemble      # noqa: E402

L, J_BYTES = None, None
labels, raw = assemble(ROOT / "src/elite128/largeaxx.asm", ["-DOVL_J"])
BASE, END = labels["mxOverlayBase"], labels["mxOverlayEnd"]
J_BYTES = raw[BASE - 0x840:END - 0x840]
DISK, SNA = "disk/elite128.dsk", "output/docked128.sna"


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

            async def tap(key, secs):
                await c("key_press", {"key": key})
                await c("run", {"max_us": int(secs * 1e6), "timeout_s": 60})
                await c("key_release", {"key": key})
                await c("run", {"max_us": 500_000, "timeout_s": 60})

            def check(name, good, detail=""):
                nonlocal ok
                print(("ok   " if good else "FAIL ") + name + (("  " + detail) if detail else ""), flush=True)
                ok = ok and good

            await c("disk_insert", {"drive": "A", "path": DISK})
            await c("sna_load", {"path": SNA})
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            await tap("2", 0.6)                                   # Buy Cargo: the first prompt waits for a key
            before = await rd(BASE, len(J_BYTES))
            tail_before = await rd(0x1A40, 0x40)
            bp = (await c("breakpoint_add", {"address": BASE, "kind": "pc"}))["id"]
            await c("key_press", {"key": "m"})
            rep = await c("run", {"max_us": 2_000_000, "timeout_s": 60})
            await c("key_release", {"key": "m"})
            hit = isinstance(rep, dict) and rep.get("reason") == "breakpoint" and int(rep.get("pc", "0"), 16) == BASE
            check("M at the buy prompt runs the overlay at mxOverlayBase", hit, str(rep)[:120])
            if hit:
                check("the overlay bytes are J", await rd(BASE, len(J_BYTES)) == J_BYTES)
                check("nothing past &1A3F was written", await rd(0x1A40, 0x40) == tail_before)
            await c("breakpoint_remove", {"breakpoint_id": bp})
    print("ALL OK" if ok else "FAIL")


asyncio.run(main())
