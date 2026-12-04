#!/usr/bin/env python3
"""Report of tools/cover128.py: per region (bank 0 core, bank 2, bank 7) the code bytes (from the sjasmplus listings, data directives excluded) that never ran, and the biggest never-run labels.
usage: COVDIR=dir python3 -I cover128_report.py   (dir holds covered.json, cx.lst, c2.lst). Never run in a random flight is not the same as movable: docking, launch, jumps and death need their own scenarios.
"""
import json, re, sys, os
S = os.environ.get("COVDIR", "work/cover128")
cov = {int(k): v for k, v in json.load(open(S + "/covered.json")).items()}
executed = set()
for pc, ln in cov.items():
    for i in range(ln): executed.add(pc + i)
DATA = {"db", "dw", "ds", "defb", "defw", "defs", "dd", "dz", "block", "dc"}
def parse(path, lo, hi):
    kind = {}; label_at = {}; last = None
    cur_label = None
    prev_kind = 'code'
    for line in open(path, errors="replace"):
        m = re.match(r"^\s*\d+[+]*\s+([0-9A-F]{4})\s?(.*)$", line.rstrip("\n"))
        if not m: continue
        a = int(m.group(1), 16); rest = m.group(2)
        toks = rest.split()
        by = []
        i = 0
        while i < len(toks) and re.fullmatch(r"[0-9A-F]{2}", toks[i]): by.append(toks[i]); i += 1
        if i < len(toks) and toks[i] == "~": i += 1
        text = " ".join(toks[i:])
        if not by:
            lm = re.match(r"^([A-Za-z_@.][\w.@]*):", text)
            if lm and lo <= a < hi: cur_label = (lm.group(1), a)
            continue
        w = re.split(r"[\s;]", text.strip(), maxsplit=1)[0].lower() if text.strip() else ""
        if text.startswith(";"): w = ""
        if w == "" and not text.strip(): k = prev_kind
        else: k = "data" if w in DATA else "code"
        prev_kind = k
        for j in range(len(by)):
            if lo <= a + j < hi:
                kind[a + j] = k
                if cur_label: label_at[a + j] = cur_label[0]
    return kind, label_at
regions = [("bank 0 core &1A40-&3F5F", "cx.lst", 0x1A40, 0x3F60),
           ("bank 2 glue and old code &8000-&A5FF", "cx.lst", 0x8000, 0xA600),
           ("bank 7 code &C000-&FFFF", "c2.lst", 0xC000, 0x10000)]
out = []
for name, lst, lo, hi in regions:
    kind, lab = parse(S + "/" + lst, lo, hi)
    code = [a for a, k in kind.items() if k == "code"]
    data = [a for a, k in kind.items() if k == "data"]
    ex = [a for a in code if a in executed]
    cold = sorted(a for a in code if a not in executed)
    print(f"\n== {name}: code {len(code)} B, data {len(data)} B, code executed {len(ex)} B ({100*len(ex)//max(1,len(code))}%), never executed {len(cold)} B")
    # group cold code bytes by named label
    from collections import defaultdict
    g = defaultdict(lambda: [0, 0, 0])
    for a in code:
        L = lab.get(a, "?")
        g[L][0] += 1
        if a in executed: g[L][1] += 1
    rows = sorted(((v[0] - v[1], v[0], v[1], L) for L, v in g.items()), reverse=True)
    for cold_b, tot, exe, L in rows[:28]:
        if cold_b < 30: break
        print(f"  {L:38s} cold {cold_b:4d} of {tot:4d} B code (executed {exe})")
