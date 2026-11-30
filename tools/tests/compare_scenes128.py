#!/usr/bin/env python3
"""Compare two scene directories made by test_scenes128.py (direct drawing against the bitmap build) pixel for pixel.

usage: python3 -I tools/tests/compare_scenes128.py DIR_DIRECT DIR_BITMAP [DIFFDIR]
Docked scenes must match exactly. Flight scenes may differ by a few dust pixels (the stars move with the frame count): the view part may differ by at most FLIGHT_VIEW_MAX pixels, the
dashboard part (the lower part of the picture) by at most FLIGHT_DASH_MAX (the scanner blip moves with game time: a view change shifts it by one line in both builds). Also, within one directory, the dashboard after the chart trip must equal the dashboard before it.
Colours are compared as pen numbers in order of first appearance (the game flips its palette now and then). Needs PIL (the system python3). Prints `ALL OK` or `FAIL`.
"""
import sys
from pathlib import Path

from PIL import Image

A, B = Path(sys.argv[1]), Path(sys.argv[2])
DIFF = Path(sys.argv[3]) if len(sys.argv) > 3 else None
VIEW_FRACTION = 0.64          # the view is lines 0-127 of the 200 of the screen: the cut between view and dashboard in the picture
FLIGHT_VIEW_MAX = 60
FLIGHT_DASH_MAX = 40
EXACT = ("docked", "docked_galactic", "docked_local", "docked_data", "docked_market", "docked_status", "docked_inventory")
FLIGHT = ("flight_cobra", "flight_after_chart", "flight_after_chart2", "flight_after_views")


def pens(path):
    """(width, height, rows of colour indices): colours numbered in the order of first appearance, so the same picture in another palette phase gives the same numbers"""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    raw, seen, idx = im.tobytes(), {}, []
    for i in range(0, len(raw), 3):
        idx.append(seen.setdefault(raw[i:i + 3], len(seen)))
    return w, h, idx


def count(a, b, w, h):
    """pixels that differ between two index lists, in the view part and in the lower part"""
    cut = int(h * VIEW_FRACTION) * w
    nt = sum(1 for i in range(cut) if a[i] != b[i])
    nb = sum(1 for i in range(cut, w * h) if a[i] != b[i])
    return nt, nb


def diff(a, b, name):
    wa, ha, ia = pens(a)
    wb, hb, ib = pens(b)
    if (wa, ha) != (wb, hb):
        return None, None, f"size {(wa, ha)} against {(wb, hb)}"
    nt, nb = count(ia, ib, wa, ha)
    if DIFF and (nt or nb):
        DIFF.mkdir(parents=True, exist_ok=True)
        out = Image.new("L", (wa, ha))
        out.putdata([255 if x != y else 0 for x, y in zip(ia, ib)])
        out.save(DIFF / f"{name}_diff.png")
    return nt, nb, ""


ok = True
for name in EXACT + FLIGHT:
    a, b = A / f"{name}.png", B / f"{name}.png"
    if not a.exists() or not b.exists():
        print(f"FAIL {name}: missing {'direct' if not a.exists() else 'bitmap'} picture")
        ok = False
        continue
    nt, nb, err = diff(a, b, name)
    if err:
        print(f"FAIL {name}: {err}")
        ok = False
        continue
    if name in EXACT:
        good = nt == 0 and nb == 0
    else:
        good = nt <= FLIGHT_VIEW_MAX and nb <= FLIGHT_DASH_MAX
    print(("ok   " if good else "FAIL ") + f"{name}: view differs in {nt} pixels, lower part in {nb}")
    ok = ok and good

# the dashboard must survive the chart trip (stash at &AE00 written, tables reinstalled over it): compare the lower part before and after, in each directory
for d in (A, B):
    try:
        w, h, x = pens(d / "flight_cobra.png")
        y = pens(d / "flight_after_chart2.png")[2]
    except FileNotFoundError:
        continue
    n = count(x, y, w, h)[1]
    good = n <= FLIGHT_DASH_MAX
    print(("ok   " if good else "FAIL ") + f"{d.name}: dashboard before and after the chart trip differs in {n} pixels")
    ok = ok and good
print("ALL OK" if ok else "FAIL")
sys.exit(0 if ok else 1)
