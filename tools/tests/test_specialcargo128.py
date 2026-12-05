#!/usr/bin/env python3
"""Special cargo jobs (128K, SPECIAL_CARGO in config.inc; docs/_special_cargo_plan.md), in cpcxray from output/docked128.sna (snap_docked128.py).

usage (from work/xray, absolute script path):  PATH=$HOME/.local/bin:$PATH ~/.local/share/uv/tools/cpcxray/bin/python -I .../tools/tests/test_specialcargo128.py
Steps so far: 1. key J on a docked screen: the overlay J is copied from RAM bank 5 to mxOverlayBase and run (a pc breakpoint there fires, the bytes at
mxOverlayBase equal the J overlay, nothing past &1A3F is touched). `ALL OK` at the end; skips with `ALL OK (skipped: ...)` without SPECIAL_CARGO.
Needs disk/elite128.dsk (make disk128, copied) and work/elite128/c128.sym (check_src128.sh).
"""
import asyncio
import random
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
from symfile import assemble, read_sym      # noqa: E402
import special_cargo_model as sc  # noqa: E402

labels, raw = assemble(ROOT / "src/elite128/largeaxx.asm", ["-DOVL_J"])
BASE, END = labels["mxOverlayBase"], labels["mxOverlayEnd"]
J_BYTES = raw[BASE - 0x840:END - 0x840]
DISK, SNA = "disk/elite128.dsk", "output/docked128.sna"
SYM = read_sym(ROOT / "work/elite128/c128.sym", "jobDockHook", "cargoHold")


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
            tail_before = await rd(0x1A40, 0x40)
            bp = (await c("breakpoint_add", {"address": BASE, "kind": "pc"}))["id"]
            await c("key_press", {"key": "j"})
            rep = await c("run", {"max_us": 2_000_000, "timeout_s": 60})
            await c("key_release", {"key": "j"})
            hit = isinstance(rep, dict) and rep.get("reason") == "breakpoint" and int(rep.get("pc", "0"), 16) == BASE
            check("J on a docked screen runs the overlay at mxOverlayBase", hit, str(rep)[:120])
            if hit:
                check("the overlay bytes are J", (await rd(BASE, len(J_BYTES))) == J_BYTES)
            await c("breakpoint_remove", {"breakpoint_id": bp})
            await c("run", {"max_us": 3_000_000, "timeout_s": 60})       # J walks the galaxy, L draws the lines and waits for a key
            await c("screen_image", {"path": "output/specialcargo128_menu.png"})
            cnt = (await rd(0xA5D1, 1))[0]
            recs = await rd(0xA580, 72)
            st = await rd(0x38CB, 0x70)
            here = (st[0x3910 - 0x38CB], st[0x390E - 0x38CB])
            g = await rd(0x3907, 6)
            seed = tuple(g[k] | g[k + 1] << 8 for k in (0, 2, 4))
            b1 = lambda addr: rd(addr, 1)
            model_rows = sc.menu(here, status=(await b1(0x38D6))[0], rand=(await b1(0x38E1))[0], rank=(await b1(0x38D7))[0], galaxy_no=(await b1(0x38DC))[0], tech=(await b1(0x3913))[0], seed=seed)
            print("params", here, [(await b1(a))[0] for a in (0x38D6, 0x38E1, 0x38D7, 0x38DC, 0x3913)], "model", [(m["walk"], m["ly"], m["legal"]) for m in model_rows], flush=True)
            lines = [(recs[8 * k], recs[8 * k + 1], tuple(recs[8 * k + 2:8 * k + 8])) for k in range(cnt)]
            check("the menu has 2 to 9 lines", 2 <= cnt <= 9, str(cnt))
            print("lines (LY, legality, seed):", lines, flush=True)
            check("the menu equals the model", [(m["ly"], m["legal"]) for m in model_rows] == [(a, b) for a, b, _ in lines], str([(m["ly"], m["legal"]) for m in model_rows]))
            # W then a digit: the galactic chart (view 7) with the cursor on that line's destination; J opens the menu again
            await tap("w", 0.2)
            await c("screen_image", {"path": "output/specialcargo128_which.png"})
            await tap("2", 0.2)
            await c("run", {"max_us": 3_000_000, "timeout_s": 60})
            check("W then 2: the galactic chart is shown", (await rd(0x1C02, 1))[0] == 7, str((await rd(0x1C02, 1))[0]))
            dest = tuple(model_rows[1]["xy"])
            check("W then 2: the chart cursor is on the destination of line 2", tuple(await rd(0x3934, 2)) == dest, f"{tuple(await rd(0x3934, 2))} want {dest}")
            await c("sna_load", {"path": SNA})                       # back to the start state: the menu again, as for the rest of the test
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            await tap("j", 2.0)
            await c("run", {"max_us": 3_000_000, "timeout_s": 60})
            tab = await rd(0xA5D8, 36)
            got_tab = [(tab[4 * k], tab[4 * k + 1] & 31, tab[4 * k + 1] >> 5, tab[4 * k + 2] | tab[4 * k + 3] << 8) for k in range(cnt)]
            want_tab = [(m["reward_byte"], m["tons"], m["m"], m["cost"]) for m in model_rows]
            check("the price table (reward byte, tons, jumps, cost) equals the model", got_tab == want_tab, f"{got_tab} want {want_tab}")
            check("tons are 2 to 12, or 21 to 30 for freight", all(2 <= x[1] <= 12 or 21 <= x[1] <= 30 for x in got_tab))
            tenths = lambda b: (b[0] | b[1] << 8) * 10000 + (b[2] | b[3] << 8)
            # accept line 3 (an illegal job in the default start state): fee, state bytes, legal status
            await c("memory_write", {"address": 0x38DD, "data": "05 00 00 00"})      # 5000 Cr: the fees are no longer small

            cash0 = await rd(0x38DD, 4)
            line = model_rows[2]
            await c("memory_write", {"address": 0x38F3, "data": "01"})                     # a hold with 1 t free: every line needs more
            state0 = await rd(0x3928, 7)
            await tap("3", 0.3)
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            await c("screen_image", {"path": "output/specialcargo128_nospace.png"})
            await c("run", {"max_us": 6_000_000, "timeout_s": 60})                         # the beep and the delay, then the prompt again
            await c("screen_image", {"path": "output/specialcargo128_nospace2.png"})
            check("not enough space: nothing is taken", await rd(0x38DD, 4) == cash0 and (await rd(0x38F3, 1))[0] == 1 and await rd(0x3928, 7) == state0)
            await c("memory_write", {"address": 0x38F3, "data": "14"})
            await c("memory_write", {"address": 0x38DD, "data": "00 00 05 00"})            # 0.5 Cr: too poor
            await tap("3", 0.3)
            await c("run", {"max_us": 7_000_000, "timeout_s": 60})
            check("not enough cash: nothing is taken, the hold is untouched", await rd(0x38DD, 4) == bytes([0, 0, 5, 0]) and (await rd(0x38F3, 1))[0] == 20 and await rd(0x3928, 7) == state0)
            await c("memory_write", {"address": 0x38DD, "data": "05 00 00 00"})
            await tap("3", 0.3)
            await c("run", {"max_us": 4_000_000, "timeout_s": 60})
            await c("screen_image", {"path": "output/specialcargo128_job.png"})
            check("after the error the prompt asks again and the choice works", (await rd(0x3928, 1))[0] != state0[0] or sc.job_valid(list(await rd(0x3928, 5))))
            check("the job's tons are not free any more", (await rd(0x38F3, 1))[0] == 20 - line["tons"], f"{(await rd(0x38F3, 1))[0]} free, {line['tons']} t")
            stt = await rd(0x3928, 5)
            x, y = line["xy"]
            rb = line["reward_byte"] | 0x80
            want = bytes([x, y, (await rd(0x38DA, 1))[0], rb, sc.check_byte(x, y, (await rd(0x38DA, 1))[0], rb)])
            check("the job state is stored with its check byte", stt == want, f"{stt.hex()} want {want.hex()}")
            check("the check byte is valid", sc.job_valid(list(stt)))
            cash1 = await rd(0x38DD, 4)
            check("the cost was taken", tenths(cash0) - tenths(cash1) == line["cost"], f"{tenths(cash0)} -> {tenths(cash1)} cost {line['cost']}")
            check("the jumps the tank needs and the tons are stored", tuple(await rd(0x392D, 2)) == (line["m"], line["tons"]), (await rd(0x392D, 2)).hex())
            check("the legal status rose by the legality", (await rd(0x38D6, 1))[0] == line["legal"], str((await rd(0x38D6, 1))[0]))
            await tap("space", 0.3)                                # off the job screen
            await tap("0", 0.3)                                    # Inventory: the job is the first item of the list
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            await c("screen_image", {"path": "output/specialcargo128_inv.png"})
            row = next((l.upper() for l in (await c("screen_text"))["lines"] if "CARGO" in l.upper()), "")
            got = re.search(r"CARGO\s+(\d+)T", row)
            check("the Inventory lists 'Cargo <n>t'", got is not None and int(got.group(1)) == line["tons"], row.strip())
            await tap("9", 0.3)
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            st9 = " ".join((await c("screen_text"))["lines"]).upper()
            check("the commander page shows the job line", "JOB:" in st9, st9.strip()[:120])

            # the dock check (overlay N), called as the docked stub does: delivery, a job with time left, a job out of time
            HOOK, TRAP = SYM["jobDockHook"], 0x0000

            async def to_wait():
                bpw = (await c("breakpoint_add", {"address": 0x3E64, "kind": "pc"}))["id"]
                await c("key_release", {"key": "3"})
                rep = await c("run", {"max_us": 5_000_000, "timeout_s": 60})
                await c("breakpoint_remove", {"breakpoint_id": bpw})
                return rep

            async def set_job(x, y, start, rb, m=3, tons=0):
                await c("memory_write", {"address": 0x3928, "data": bytes([x, y, start, rb, sc.check_byte(x, y, start, rb), m, tons]).hex()})

            async def call_hook(press):
                await to_wait()
                saved = await c("registers_get")
                sp = saved["sp"] - 2
                await c("memory_write", {"address": sp, "data": "%02X %02X" % (TRAP & 255, TRAP >> 8)})
                await c("registers_set", {"values": {"sp": sp, "pc": HOOK}})
                bpt = (await c("breakpoint_add", {"address": TRAP, "kind": "pc"}))["id"]
                if press:
                    await c("run", {"max_us": 3_000_000, "timeout_s": 60})
                    await c("screen_image", {"path": "output/specialcargo128_" + press + ".png"})
                    await tap("space", 0.3)
                rep = await c("run", {"max_us": 6_000_000, "timeout_s": 60})
                await c("breakpoint_remove", {"breakpoint_id": bpt})
                ok_ = isinstance(rep, dict) and rep.get("reason") == "breakpoint" and rep.get("pc") == "%04X" % TRAP
                await c("registers_set", {"values": {k: saved[k] for k in ("af", "bc", "de", "hl", "ix", "iy", "sp", "pc") if k in saved}})
                return ok_

            await tap("w", 0.3)                                    # on the job screen: the galactic chart, cursor on the destination
            await c("run", {"max_us": 3_000_000, "timeout_s": 60})
            await c("screen_image", {"path": "output/specialcargo128_chart.png"})
            check("W opens the galactic chart (view 7)", (await rd(0x1C02, 1))[0] == 7, str((await rd(0x1C02, 1))[0]))
            check("... with the cursor on the destination", tuple(await rd(0x3934, 2)) == (x, y), (await rd(0x3934, 2)).hex())
            jc = (await rd(0x38DA, 1))[0]
            await tap("space", 0.3)
            await set_job(x, y, (jc - 7) & 255, 0x40)
            before = await rd(0x3928, 7)
            check("a job with time left: the hook returns", await call_hook(None))
            check("... and leaves the job alone", await rd(0x3928, 7) == before)
            await set_job(x, y, (jc - 8) & 255, 0x40, 3, 5)
            await c("memory_write", {"address": 0x38F3, "data": "0A"})
            check("a job out of time: the failure screen, then back", await call_hook("failed"))
            check("... and the job is cleared", await rd(0x3928, 7) == bytes(7))
            check("... and its 5 t are free again (10 -> 15)", (await rd(0x38F3, 1))[0] == 15, str((await rd(0x38F3, 1))[0]))
            for used, m_ in ((3, 3), (4, 3), (6, 3), (8, 3)):         # in the fewest jumps +25%, one slower the plain pay, then -25% per jump, at least a quarter
                await c("memory_write", {"address": 0x3910, "data": "%02X" % x})
                await c("memory_write", {"address": 0x390E, "data": "%02X" % y})
                await set_job(x, y, (jc - used) & 255, 0x40 | 0x80, m_, 5)
                await c("memory_write", {"address": 0x38F3, "data": "11" if used == 3 else "0A"})      # 17 + 5 is more than the 20 t hold: clamped
                cash0 = await rd(0x38DD, 4)
                check(f"a job at its destination after {used} jumps (m = {m_}): the payment screen, then back", await call_hook("delivered"))
                cash1 = await rd(0x38DD, 4)
                q = sc.delivery_q(used, m_)
                check(f"... the pay is 64 x 25 x {q} tenths", tenths(cash1) - tenths(cash0) == 64 * 25 * q, f"{tenths(cash0)} -> {tenths(cash1)}")
                check("... and the job is cleared", await rd(0x3928, 7) == bytes(7))
                want_free = 20 if used == 3 else 15
                check(f"... and the tons are free again, never more than the hold ({want_free})", (await rd(0x38F3, 1))[0] == want_free, str((await rd(0x38F3, 1))[0]))
            # after an escape pod the free hold is the whole hold while the job still holds its tons: delivering must not give more room than hold - goods
            await set_job(x, y, (jc - 3) & 255, 0x40, 3, 10)
            await c("memory_write", {"address": SYM["cargoHold"], "data": "14"})             # 20 t of food bought after the pod
            await c("memory_write", {"address": 0x38F3, "data": "00"})
            check("a delivery with a full hold: the tons come back", await call_hook("delivered"))
            check("... but the free hold stays 0 (20 t of goods in a 20 t hold)", (await rd(0x38F3, 1))[0] == 0, str((await rd(0x38F3, 1))[0]))
            await c("memory_write", {"address": SYM["cargoHold"], "data": "00"})
            check("nothing past &1A3F was written", await rd(0x1A40, 0x40) == tail_before)
            # the price routine of overlay Q on crafted records, freight (21 to 30 t) included: the default menu has none, so the large-tons branch would not run otherwise
            ql, qraw = assemble(ROOT / "src/elite128/largeaxx.asm", ["-DOVL_Q"])
            QB, QE = ql["mxOverlayBase"], ql["mxOverlayEnd"]
            await c("memory_write", {"address": QB, "data": qraw[QB - 0x840:QE - 0x840].hex()})
            rng = random.Random(7)
            cases = []
            for ly in (3, 7, 14, 24):                                  # freight: the tons seed (w0lo xor w1hi) has a zero low nibble
                for legal in (0, 3):
                    cases.append((ly, legal, (0x0510 | rng.randrange(256) << 8 & 0xFF00, 0x1000 | rng.randrange(256), rng.randrange(65536))))
            for _ in range(40):
                cases.append((rng.randrange(3, 25), rng.choice((0, 0, 1, 60)), tuple(rng.randrange(65536) for _ in range(3))))
            bad, freight = [], 0
            for ly, legal, (w0, w1, w2) in cases:
                rec = bytes([ly, legal, w0 & 255, w0 >> 8, w1 & 255, w1 >> 8, w2 & 255, w2 >> 8])
                await c("memory_write", {"address": 0xA580, "data": rec.hex()})
                sp = (await c("registers_get"))["sp"] - 2
                await c("memory_write", {"address": sp, "data": "00 00"})
                bpq = (await c("breakpoint_add", {"address": 0x0000, "kind": "pc"}))["id"]
                await c("registers_set", {"values": {"pc": ql["jobPriceRec"], "sp": sp, "hl": 0xA580}})
                await c("run", {"max_us": 2_000_000, "timeout_s": 60})
                rg = await c("registers_get")
                await c("breakpoint_remove", {"breakpoint_id": bpq})
                got = (rg["a"], rg["hl"], (await rd(0xA5FD, 1))[0], (await rd(0xA5D2, 1))[0])
                byte, m_, cost, tons = sc.price(ly, legal, (w0, w1, w2))
                freight += tons > 12
                if got != (byte, cost, tons, m_):
                    bad.append((ly, legal, hex(w0), hex(w1), hex(w2), got, (byte, cost, tons, m_)))
            check(f"the price routine equals the model on {len(cases)} crafted records ({freight} freight)", not bad and freight >= 8, str(bad[:2]))
            # the commander page in flight must not run overlay O: its copy would overwrite the parked block at &183D (a crash after the page was shown)
            await c("sna_load", {"path": SNA})
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            await tap("1", 0.3)
            await c("run", {"max_us": 8_000_000, "timeout_s": 60})
            parked = await rd(0x183D, 0x200)
            await tap("9", 1.2)
            await c("run", {"max_us": 3_000_000, "timeout_s": 60})
            check("the commander page is up in flight", (await rd(0x1C02, 1))[0] == 0x0B)
            check("... and left the parked block at &183D alone", await rd(0x183D, 0x200) == parked)
            await tap("0", 1.2)                                     # the Inventory goes through the same gate
            await c("run", {"max_us": 3_000_000, "timeout_s": 60})
            check("the Inventory is up in flight", (await rd(0x1C02, 1))[0] == 0x0C)
            check("... and left the parked block alone too", await rd(0x183D, 0x200) == parked)

            # W held on the Inventory with a job: the hook must not load overlay J (the interrupt-off copy flickered the palette); on the commander page it still does
            await c("sna_load", {"path": SNA})
            await c("run", {"max_us": 1_500_000, "timeout_s": 60})
            x, y, start, rb = 0x10, 0x20, 0, 0x40
            await c("memory_write", {"address": 0x3928, "data": bytes([x, y, start, rb, sc.check_byte(x, y, start, rb), 3, 5]).hex()})
            bpw = (await c("breakpoint_add", {"address": BASE, "kind": "pc"}))["id"]
            await tap("0", 0.3)
            await c("key_press", {"key": "w"})
            rep = await c("run", {"max_us": 800_000, "timeout_s": 60})
            await c("key_release", {"key": "w"})
            check("W held on the Inventory: overlay J is not loaded", not (isinstance(rep, dict) and rep.get("reason") == "breakpoint"), str(rep)[:100])
            await tap("9", 0.3)
            await c("key_press", {"key": "w"})
            rep = await c("run", {"max_us": 800_000, "timeout_s": 60})
            await c("key_release", {"key": "w"})
            check("W held on the commander page: overlay J runs (the chart to the job)", isinstance(rep, dict) and rep.get("reason") == "breakpoint", str(rep)[:100])
            await c("breakpoint_remove", {"breakpoint_id": bpw})
    print("ALL OK" if ok else "FAIL")


asyncio.run(main())
