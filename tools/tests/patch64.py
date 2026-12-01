"""Helpers for the 64K flight tests that start from a snapshot of the stock game (tools/tests/test_lines64.py, test_dock64.py): the language trees and snapshots, and the bytes that a flagged build changes.

lang_setup(lang)         -> (tree, disk, snapshot) for en, de, fr (the German and French snapshots: tools/tests/snap_flight64.py)
flag_patch(root, tree, flags) -> [(address, bytes)]: every byte that `commonxx.asm` of the tree assembled with the flags differs in from the default build, as runs of consecutive bytes (check_src.sh proves for
                          -DEXACT_CLIP that these are the clipper's two blocks and the operands that point into the moved line drawing, and for -DDOCK_MARGIN the 7 bytes of the z compare); written into the memory
                          of a snapshot they turn the stock game into the flagged one.
"""
import subprocess
import tempfile
from pathlib import Path


def lang_setup(lang):
    return {"en": ("src/elite", "disk/Elite_UK_Firebird_cracked_trainer.dsk", "output/firebird_in_flight.sna"),
            "de": ("src/elite_de", "disk/Elite_DE_cracked.dsk", "output/flight64_de.sna"),
            "fr": ("src/elite_fr", "disk/Elite_FR_firebird.dsk", "output/flight64_fr.sna")}[lang]


def flag_patch(root, tree, flags):
    tmp = tempfile.mkdtemp(prefix="patch64_")
    for name, fl in (("o", []), ("c", list(flags))):
        subprocess.run(["sjasmplus", "--nologo", *fl, f"--raw={tmp}/{name}.bin", "commonxx.asm"], cwd=Path(root) / tree, check=True, capture_output=True)
    a, b = Path(tmp, "c.bin").read_bytes(), Path(tmp, "o.bin").read_bytes()
    assert len(a) == len(b)
    runs, k = [], 0
    while k < len(a):
        if a[k] == b[k]:
            k += 1
            continue
        m = k
        while m < len(a) and a[m] != b[m]:
            m += 1
        runs.append((0x1A40 + k, a[k:m]))
        k = m
    return runs
