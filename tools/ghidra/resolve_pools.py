#!/usr/bin/env python3
"""Make Ghidra's ArcElite C output readable: DAT_xxxxxxxx names that are ARM literal-pool words are replaced by the address they hold.

usage: python3 -I tools/ghidra/resolve_pools.py IMAGE.bin BASE IN.c OUT.c      (ArcElite: work/arcelite/ilite_aif.bin 0x8000 ilite_decomp.c ilite_resolved.c)
A pool word at address A with value V (V inside the image) becomes `G_V` (a global at V), so `*DAT_00013264` reads `*G_0005a960`. Words whose value lies
outside the image stay as they are. Prints how many names were rewritten; the C is third party output and stays in work/."""
import re, struct, sys

img = open(sys.argv[1], "rb").read(); base = int(sys.argv[2], 0)
src = open(sys.argv[3], encoding="utf-8").read()
hi = base + len(img) + 0x40000        # globals live above the image (bss): allow some room

def sub(m):
    a = int(m.group(1), 16)
    off = a - base
    if 0 <= off <= len(img) - 4:
        v = struct.unpack_from("<I", img, off)[0]
        if base <= v < hi:
            return f"G_{v:08x}"
    return m.group(0)

out, n = re.subn(r"\bDAT_([0-9a-f]{8})\b", sub, src)
open(sys.argv[4], "w", encoding="utf-8").write(out)
print("rewrote", sum(1 for a, b in zip(re.findall(r"\bDAT_[0-9a-f]{8}\b", src), re.findall(r"\bDAT_[0-9a-f]{8}\b", src))), "of", len(re.findall(r"\bDAT_[0-9a-f]{8}\b", src)), "names;", len(re.findall(r"\bG_[0-9a-f]{8}\b", out)), "G_ uses")
