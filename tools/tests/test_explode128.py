#!/usr/bin/env python3
"""128K particle explosions (-DPARTICLE_EXPLOSION, src/elite128/explode.asm): a killed ship stays as a growing cloud of dots for 13 frames.

usage (from work/xray, absolute script path):
  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_explode128.py [TYPE]
Needs output/flight128.sna (tools/tests/test_flight128.py 3) and disk/elite128.dsk. For each of the four quadrants of the view a TYPE ship (default 11, a Cobra) is spawned there
(x = +-&180, y = +-&C0, z = &400, as test_hulls128.py spawns), then bit 4 of ix+32 (killed) and energy &FF are set, as a laser kill leaves them, and the game runs for 20 frames:
 - state: the slot lives 13 frames in the exploding state (bit 5), then its energy goes to 0 (the kill accounting ran);
 - picture: at frame 2 of the cloud, at `mxFlightDraw` (the cloud is in the draw bank), the pixels of pen 0 (the star colour the dots use) are counted per quadrant of the view and the
   count of the frame before the kill is taken off: the new dots must lie in the quadrant of the ship, at least 12 of them and twice as many as in any other quadrant (a mirrored
   sign in the centre of the cloud fails this).
Screenshots output/explode128_<quadrant>.png. VIEW=1 (tools/tests/test_explode128rear.py) does the same in the rear view. Prints `ALL OK` or `FAIL`.
"""
import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from symfile import read_sym      # noqa: E402

SYM = read_sym(os.environ.get("SYM128", ROOT / "work/elite128/c128.sym"), "handleEntitys", "lookforFreeSlot", "spawnShip", "setDirectionofEntity", "mxFlightDraw", "Viewdirection")
TRAP = 0x9F00
TYPE = int(sys.argv[1], 0) if len(sys.argv) > 1 else 11
X, Y, Z = 0x0180, 0x00C0, 0x0400
FRAMES = 20
VIEW = int(os.environ.get("VIEW", "0"))      # 0 front, 1 rear: the ships are put behind the player (z sign set) and the picture is mirrored left to right
PICTURE_FRAME = 2
QUADRANTS = [("right_up", 1, 1), ("left_up", -1, 1), ("right_down", 1, -1), ("left_down", -1, -1)]


def pen0_quadrants(screen):
    """pixels of pen 0 (both plane bits clear) in the view (columns 9-245, rows 1-125), counted as {(right, up): n}; the screen layout is &4000 + (y & 7) * &800 + (y >> 3) * &40 + byte column"""
    n = {(r, u): 0 for r in (0, 1) for u in (0, 1)}
    for y in range(1, 126):
        base = (y & 7) * 0x800 + (y >> 3) * 0x40
        for xb in range(2, 62):
            b = screen[base + xb]
            for p in range(4):
                if not b & (0x88 >> p):
                    x = xb * 4 + p
                    if 9 <= x <= 245:
                        n[(int(x >= 128), int(y < 64))] += 1
    return n


async def main():
    results = []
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

            async def call(addr, **regs):
                sp = (await c("registers_get"))["sp"] - 2
                await c("memory_write", {"address": sp, "data": "%02X %02X" % (TRAP & 255, TRAP >> 8)})
                await c("registers_set", {"values": {"sp": sp, "pc": addr, **regs}})
                return await c("run", {"max_us": 2_000_000, "timeout_s": 60})

            async def rd(addr, n):
                out = b""
                while n > 0:
                    k = min(n, 4096)
                    out += bytes.fromhex((await c("memory_read", {"address": addr, "length": k}))["hex"])
                    addr, n = addr + k, n - k
                return out

            async def draw_screen():
                """the pen 0 pixels per quadrant of the frame drawn so far (stops at mxFlightDraw, where the cloud is already in the draw bank)"""
                await c("run_until", {"address": SYM["mxFlightDraw"], "max_us": 5_000_000})
                return pen0_quadrants(await rd(0x4000, 0x4000))

            await c("disk_insert", {"drive": "A", "path": os.environ.get("DISK128", "disk/elite128.dsk")})
            await c("sna_load", {"path": os.environ.get("SNA", "output/flight128.sna")})
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            await c("breakpoint_add", {"address": SYM["handleEntitys"], "kind": "pc"})
            rep = await c("run", {"max_us": 10_000_000, "timeout_s": 60})
            assert rep.get("reason") == "breakpoint", rep
            saved = await c("registers_get")
            await c("breakpoint_add", {"address": TRAP, "kind": "pc"})
            await c("memory_write", {"address": 0x1C2F, "data": "00 FF 80  00 00 00  B6 7C 01"})      # planet far to the left
            await c("memory_write", {"address": SYM["Viewdirection"], "data": "%02X" % VIEW})
            for name, sx, sy in QUADRANTS:
                await call(SYM["lookforFreeSlot"])
                ix = (await c("registers_get"))["ix"]
                await call(SYM["spawnShip"], a=TYPE, ix=ix)
                ix = (await c("registers_get"))["ix"]
                for off, val in ((0, X & 255), (1, X >> 8), (2, 0x80 if sx < 0 else 0), (3, Y & 255), (4, Y >> 8), (5, 0x80 if sy < 0 else 0),      # magnitude and sign byte, not two's complement
                                 (6, Z & 255), (7, Z >> 8), (8, 0x80 if VIEW else 0), (27, 0), (37, 0x7F)):
                    await c("memory_write", {"address": ix + off, "data": "%02X" % val})
                flag = (await c("memory_read", {"address": ix + 32, "length": 1}))["hex"]
                await c("memory_write", {"address": ix + 32, "data": "%02X" % (int(flag, 16) & ~0xC0)})
                await call(SYM["setDirectionofEntity"], ix=ix)
                await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc", "af_", "bc_", "de_", "hl_") if k in saved}})
                await c("run", {"max_us": 1_500_000, "timeout_s": 60})      # a few frames with the ship alive
                await c("run_until", {"address": SYM["handleEntitys"], "max_us": 3_000_000})
                before = await draw_screen()
                await c("run_until", {"address": SYM["handleEntitys"], "max_us": 3_000_000})
                flag = int((await c("memory_read", {"address": ix + 32, "length": 1}))["hex"], 16)
                await c("memory_write", {"address": ix + 32, "data": "%02X" % (flag | 0x10)})
                await c("memory_write", {"address": ix + 34, "data": "FF"})
                trace, after = [], None
                for n in range(FRAMES):
                    await c("run_until", {"address": SYM["handleEntitys"], "max_us": 5_000_000})
                    st = await rd(ix + 32, 3)
                    trace.append((st[0], st[2]))
                    if n == PICTURE_FRAME:
                        after = await draw_screen()
                        await c("screen_image", {"path": f"output/explode128{'_rear' if VIEW else ''}_{name}.png"})
                held = sum(1 for t in trace if t[0] & 0x20 and t[1])
                ended = any(t[1] == 0 for t in trace)
                new = {q: after[q] - before[q] for q in after}
                want = (int((sx > 0) != bool(VIEW)), int(sy > 0))      # the rear view shows the right hand side of the world on the left
                others = max(v for q, v in new.items() if q != want)
                ok = 12 <= held <= 16 and ended and new[want] >= 12 and new[want] >= 2 * others
                print(f"{name:11s}: slot held {held} frames, ended {ended}; new pen 0 pixels (right, up) {new}; wanted {want}: {'ok' if ok else 'FAIL'}", flush=True)
                results.append(ok)
    print("ALL OK" if all(results) else "FAIL")
    sys.exit(0 if all(results) else 1)


asyncio.run(main())
