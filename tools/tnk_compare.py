#!/usr/bin/env python3
"""Elite TNK face colours as a reference for the 128K dither (docs/_todo_notes.md "TNK face colours"). Reads the clone work/ext_newkind at run time (Pinder's source, copyrighted: it is
never copied into the repo; this tool only reads which faces TNK colours alike or differently).

usage: python3 -I tools/tnk_compare.py            per hull: each TNK polygon, its colour and the pattern our triangles inside it get
       python3 -I tools/tnk_compare.py --emit     the table hullfill.TONES (already pasted there: the build does not need the clone)
  strict   body colours ranked by TNK's own brightness (palette in data/verd4.pcx): top MAIN, middle MIX, bottom DIM; red -> accent, dark red -> dim accent (rejected: the render lost the hull colour)
  grouped  TNK says which faces share a tone, our light orders the groups (mean face brightness): top MAIN, bottom DIM (MIX on the small-ship hulls), middle MIX (the rule behind TONES)
Triangles TNK has no polygon for (and design() decals) keep their pattern."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TNK = ROOT / "work/ext_newkind"
MAP = {"shipdatCobraMk3Pirate": "cobra3_face", "shipdatViper": "viper_face", "SHIPDATPIRATE1": "sidewinder_face", "SHIPDATPIRATE2": "krait_face", "shipdatThargoid": "thargoid_face",
       "shipdatThargon": "thargon_face", "shipdatCoriolis": "coriolis_face", "shipdatAspMk2": "asp2_face", "shipdatFerDeLance": "fer_de_lance_face", "shipdatPythonPirate": "python_face",
       "shipdatGecko": "gecko_face", "shipdatCobraMk1": "cobra1_face", "shipdatWorm": "worm_face", "shipdatMoray": "moray_face", "shipdatMamba": "mamba_face", "shipdatAdder": "adder_face",
       "shipdatBoa": "boa_face", "shipdatAnaconda": "anaconda_face", "shipdatShuttle": "shuttle_face",
       "shipdatMissile": "missile_face", "shipdatCapsule": "escape_face", "shipdatCargo": "cargo_face", "shipdatAsteroid": "asteroid_face", "shipdatSplinter": "rock_face"}
BG, ACC, MAIN, DIM, MIX, ACCDIM = 0, 1, 2, 3, 4, 5
NAMES = ["BG", "ACC", "MAIN", "DIM", "MIX", "ACCDIM"]
_cache = {}


def _load():
    if not _cache:
        pcx = (TNK / "data/verd4.pcx").read_bytes()[-768:]
        defs = dict(re.findall(r"#define GFX_COL_(\w+)\s+(\d+)", (TNK / "gfx.h").read_text()))
        _cache["luma"] = {n: 0.3 * pcx[int(i) * 3] + 0.59 * pcx[int(i) * 3 + 1] + 0.11 * pcx[int(i) * 3 + 2] for n, i in defs.items()}
        _cache["txt"] = (TNK / "shipface.c").read_text()
    return _cache


def polygons(name):
    """-> [(colour name, [vertex numbers])] for the 3+ point polygons of one TNK solid"""
    txt = _load()["txt"]
    body = re.search(r"struct ship_face %s\[\]\s*=\s*\{(.*?)\n\s*\};" % name, txt, re.S).group(1)
    out = []
    for line in body.splitlines():
        m = re.match(r"\s*\{GFX_COL_(\w+),\s*-?0x[0-9A-Fa-f]+,\s*-?0x[0-9A-Fa-f]+,\s*-?0x[0-9A-Fa-f]+,\s*(\d+),((?:\s*\d+,?)+)", line)
        if m and int(m.group(2)) >= 3:
            out.append((m.group(1), [int(x) for x in re.findall(r"\d+", m.group(3))][:int(m.group(2))]))
    return out


def assign(label, tris, brightness_of_face, mode, lift=False):
    """-> {triangle index: pattern}. brightness_of_face(group) is hullfill's light on that face."""
    polys = polygons(MAP[label])
    luma = _load()["luma"]
    owner = {}
    for i, t in enumerate(tris):
        best = None
        for k, (col, pts) in enumerate(polys):
            if {t[0], t[1], t[2]} <= set(pts) and (best is None or len(pts) < len(polys[best][1])):
                best = k
        if best is not None:
            owner[i] = best
    body = sorted({polys[k][0] for k in owner.values() if "RED" not in polys[k][0]}, key=lambda c: luma[c])
    if mode == "grouped":
        mean = {c: [] for c in body}
        for i, k in owner.items():
            if polys[k][0] in mean:
                mean[polys[k][0]].append(brightness_of_face(tris[i][4]))
        body = sorted(body, key=lambda c: sum(mean[c]) / len(mean[c]))
    tone = {}
    n = len(body)
    for r, c in enumerate(body):
        q = r / (n - 1) if n > 1 else 1.0
        tone[c] = MAIN if q >= 0.67 else (MIX if q >= 0.34 or lift else DIM)
        if lift and q < 0.5 and n > 1:
            tone[c] = MIX
    res = {}
    for i, k in owner.items():
        c = polys[k][0]
        if tris[i][3] == ACC:
            continue
        res[i] = ACC if c == "RED" else ACCDIM if c == "DARK_RED" else tone.get(c, tris[i][3])
    return res


def emit(hulls):
    """-> the text of hullfill.TONES: {hull label: {our face number: pattern}} from the `grouped` rule (hulls given as (label, tris, faces, lift)); paste it into tools/hullfill.py"""
    import hullfill as h
    out = ["TONES = {"]
    for lab, tris, faces, lift in hulls:
        res = assign(lab, tris, lambda g: h.brightness(faces[g]), "grouped", lift)
        byface = {}
        for i, p in res.items():
            byface.setdefault(tris[i][4], set()).add(p)
        assert all(len(v) == 1 for v in byface.values()), lab
        out.append(f'    "{lab}": {{' + ", ".join(f"{f}: {NAMES[next(iter(p))]}" for f, p in sorted(byface.items())) + "},")
    return "\n".join(out + ["}"])


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "tools"))
    import hullfill as h
    from symfile import assemble
    labels, raw = assemble(ROOT / "src/elite/commonxx.asm")
    img = bytes(0x1A40) + raw
    if "--emit" in sys.argv:
        hs = []
        for lab in ("shipdatCobraMk3Pirate", "shipdatViper", "shipdatAspMk2", "shipdatThargoid", "SHIPDATPIRATE1"):
            v, e, f = h.parse_blueprint(img, labels[lab])
            hs.append((lab, h.build(v, e, f, lab)["tris"], f, lab in h.LIFT))
        print(emit(hs))
        sys.exit()
    for lab, tn in MAP.items():
        if lab not in labels:      # the pack hulls are not in the stock image
            continue
        v, e, f = h.parse_blueprint(img, labels[lab])
        tris = h.build(v, e, f, lab)["tris"]
        print(f"== {lab} / {tn}")
        for col, pts in polygons(tn):
            ours = sorted({NAMES[t[3]] for t in tris if {t[0], t[1], t[2]} <= set(pts)})
            print(f"   {col:10s} {pts}  ours {ours or '-'}")
