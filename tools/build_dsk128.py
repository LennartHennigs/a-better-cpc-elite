#!/usr/bin/env python3
"""Assemble src/elite128 and write the four code files into a copy of the Firebird DSK (128K build, filled hulls). Based on tools/build_dsk.py.

usage: python3 -I tools/build_dsk128.py [OUT.dsk]    (default build/elite128.dsk; base is
       disks/Elite_UK_Firebird_cracked_trainer.dsk, never modified). The disk always carries the mission overlays and flight images (src/elite128/config.inc defines the flags; --missions is accepted and ignored)
       as tools/build_dsk.py does (README.TXT included).

Needs the generated inputs of tools/check_src128.sh (it makes them): work/elite128/shipdata128.asm, fill.bin (assembled with the address of hullVertexBuf) and fill128.bin.
In the relocated layout COMMON2X.BIN is the code block for RAM bank 7 (loaded at &C000, copied by bankInit) and the window page (&4000-&7FFF of COMMONXX.BIN) carries the stage areas: the fill module and its records ride in its blank screen rows: fill.bin at +&800, fill128.bin at +&1000; bankInit
(commonxx.asm) copies them into RAM bank 6 at the start of Init_. Each file keeps its size and AMSDOS header. Hides everything but .BAS and .TXT (CLAUDE.md rule).
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cheat128  # noqa: E402
import dskx  # noqa: E402
import loading_label  # noqa: E402
from dskx import sector_offsets  # noqa: E402
from hide_files import hide_entries  # noqa: E402
from symfile import assemble  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "disks" / "Elite_UK_Firebird_cracked_trainer.dsk"
_args = [a for a in sys.argv[1:] if a != "--missions"]      # --missions is accepted and ignored (the one variant always has the missions)
OUT = Path(_args[0]) if _args else ROOT / "build/elite128.dsk"
if OUT.resolve() == BASE.resolve() or dskx.is_original(OUT):      # CLAUDE.md: never modify the original disks (disks/)
    sys.exit(f"{OUT}: refusing to write a disk into the project root or disks/ (the originals live there); use build/ or work/")
SJASM = Path.home() / ".local/bin/sjasmplus"
SRC = ROOT / "src/elite128"
FLIGHT_TAGS = "01234567CPTSR"      # flight image tags in slot order (the FLS_x numbers of missions_flight.asm)
FILES = {"LARGEAXX": [], "COMMONXX": [], "COMMON2X": [], "MUSIQUEX": []}      # flags live in src/elite128/config.inc
STAGE_FILL, STAGE_DATA = 0x0800, 0x1000          # offsets in COMMON2X (&C800, &D000); the mission overlays and images use &D800-&FDFF


def sliced(src, flags, lo_label, hi_label, base_addr):
    """Assemble SRC with FLAGS and slice lo_label..hi_label (labels from the symbol file); returns (address, bytes)."""
    labels, raw = assemble(SRC / src, flags, wanted=(lo_label, hi_label))
    return labels[lo_label], raw[labels[lo_label] - base_addr:labels[hi_label] - base_addr]


def symbols(src, flags=()):
    """Assemble SRC (only for its symbol file) and return {label: address}."""
    return assemble(SRC / src, flags)[0]


def spawn_module():
    """The spawn variance module (spawnmod.asm, RAM bank 6 at &4600, code and table): 0x240 bytes at most, staged in a blank block of the window page (STAGE+0x3000) and copied to &4600
    by bankInit. None when SPAWN_VARIANCE is off in config.inc."""
    if not re.search(r"^\s*DEFINE SPAWN_VARIANCE\b", (SRC / "config.inc").read_text(), re.M):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "sm.bin"
        r = subprocess.run([str(SJASM), f"--raw={out}", str(SRC / "spawnmod.asm")], capture_output=True, text=True, cwd=SRC)
        if r.returncode:
            sys.exit("spawnmod.asm: assemble failed\n" + r.stdout[-400:])
        blob = out.read_bytes()
    assert len(blob) <= 0x240, len(blob)
    print(f"spawn module: {len(blob)} of 576 bytes")
    blob = blob.ljust(0x240, b"\0")
    if re.search(r"^\s*DEFINE DIRECT_DRAW\b", (SRC / "config.inc").read_text(), re.M):      # DIRECT_DRAW: the hull fill module's image follows (bankInit copies 0x580 bytes to &4600, the module lands at &4840)
        mod = (ROOT / "work/elite128/fillmod.bin").read_bytes()
        slot = int(re.search(r"^DD_FILLSLOT\s+equ\s+(0x[0-9A-Fa-f]+)", (SRC / "direct_draw.inc").read_text(), re.M).group(1), 16)
        assert len(mod) <= slot, f"fillmod.bin ({len(mod)} bytes) does not fit its {slot}-byte slot (DD_FILLSLOT in direct_draw.inc)"
        print(f"hull fill module: {len(mod)} of {slot} bytes")
        blob += mod.ljust(slot, b"\0")
    return blob


def laser_sights():
    """The laser sights overlay (lasersights128.asm): assembled at the address of bankInit, carried in the data stage and copied over bankInit by its last step."""
    cx, c2, mq = symbols("commonxx.asm"), symbols("common2x.asm"), symbols("musiquex.asm")
    defs = [f"-DMUSICRUN={mq['MusicRun']}", f"-DGETRND={c2['getRandomNumber']}", f"-DSTACK5={cx['stack5']}", f"-DHOME={cx['bankInit']}", f"-DVIEWDIR={cx['Viewdirection']}", f"-DLASERTYPES={cx['laserTypes']}", f"-DCURCFG={cx['curCfg']}", f"-DDRAWLINE={c2['drawLaserLine']}",
            f"-DHULLSAVESP={cx['hullSaveSP']}", f"-DHULLSTACKTOP={cx['hullStackTop']}", f"-DSPAWNSHIP={cx['spawnShip']}"]
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "ls.bin"
        r = subprocess.run([str(SJASM), *defs, f"--raw={out}", str(SRC / "lasersights128.asm")], capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"lasersights128.asm: assemble failed\n{r.stdout[-400:]}")
        blob = out.read_bytes()
    size = cx["laserSightsSize"]
    assert len(blob) <= size, f"the laser sights ({len(blob)} bytes) do not fit laserSightsSize ({size})"
    print(f"laser sights: {len(blob)} of {size} bytes, at &{cx['laserSightsHome']:04X}")
    return blob.ljust(size, b"\0")


def main():
    work = ROOT / "work/elite128"
    for f in ("fill.bin", "fill128.bin", "fill128_late.bin", "fill128_packs.bin", "tt.bin"):
        if not (work / f).exists():
            sys.exit(f"missing {work / f}: run bash tools/check_src128.sh first")
    hulls = (work / "hulls_source.txt").read_text().strip() if (work / "hulls_source.txt").exists() else "unknown"
    print(f"hull source: {hulls} (HULLS=stock|arcelite, tools/ship128.py)")
    fill, data = (work / "fill.bin").read_bytes(), (work / "fill128.bin").read_bytes()
    packs_records = (work / "fill128_packs.bin").read_bytes()
    assert len(packs_records) <= 0x600, len(packs_records)      # the stage area at +0x2800 is one blank 0x600 block; bankInit copies it to bank 6 &6800
    assert len(data) <= 0x540, f"fill128.bin ({len(data)} bytes) runs into the title cache module at 0x6540"
    data = data.ljust(0x540, b"\0") + (work / "tt.bin").read_bytes()      # fill_tt.asm is assembled for 0x6540: its bytes follow the records
    assert len(data) <= 0x5C0, f"the title cache module ({len(data)} bytes in all) runs into the late records at 0x65C0"
    data = data.ljust(0x5C0, b"\0") + (work / "fill128_late.bin").read_bytes()      # alloy plate and Constrictor records (ship128.py LATE)
    assert len(fill) <= 0x600 and len(data) <= 0x700, (len(fill), len(data))      # the laser sights ride at +0x700 of the data stage      # bankInit copies 0x800 bytes of the data stage; overlays start at +0x1800
    d = bytearray(BASE.read_bytes())
    secs = sector_offsets(d)
    first = min(r for (t, r) in secs if t == 0)
    flight_images = []
    with tempfile.TemporaryDirectory() as tmp:
        for n, defs in FILES.items():
            out = Path(tmp) / f"{n}.bin"
            r = subprocess.run([str(SJASM), *defs, f"--raw={out}", str(SRC / f"{n.lower()}.asm")], capture_output=True, text=True)
            if r.returncode:
                sys.exit(f"{n}: assemble failed\n{r.stdout[-400:]}{r.stderr[-400:]}")
            new = bytearray(out.read_bytes())
            if n == "COMMONXX":
                PAGE = 0x4000 - 0x1A40                       # the window page inside COMMONXX.BIN: blank screen rows that bankInit finds at &C000+offset in RAM bank 3
                stage = [(STAGE_FILL, fill), (STAGE_DATA, data), (STAGE_DATA + 0x700, laser_sights()), (0x2800, packs_records)]
                sm = spawn_module()
                if sm:      # the module and its table: a blank block (bankInit copies 0x240 bytes of it to bank 6 &4600)
                    stage.append((0x3000, sm))
                # overlays (bank 4: slots of 0x240 at &D800, &DC80, &E000, &E480) and flight images (bank 5: 0x260 at &E800, &EC60, &F000, &F460, &F800, &FC60); bankInit copies them
                for i, tag in enumerate("CPTR"):
                    base, blob = sliced("largeaxx.asm", [f"-DOVL_{tag}"], "mxOverlayBase", "mxOverlayEnd", 0x840)
                    assert len(blob) <= 0x240 and base + len(blob) <= 0x1A40, (tag, len(blob))      # bankInit's slot and the end of the LARGEAXX tail
                    stage.append((0x1800 + (i // 2) * 0x800 + (i % 2) * 0x240, blob))
                for tag in FLIGHT_TAGS:
                    flags = ([f"-DFL_{tag}"] if tag != "0" else [])
                    _, blob = sliced("commonxx.asm", flags, "mxFlightBase", "mxFlightEnd", 0x1A40)
                    assert len(blob) <= 0x260, (tag, len(blob))
                    flight_images.append(blob.ljust(0x260, b"\0"))
                for off, blob in stage:
                    assert not any(new[PAGE + off:PAGE + off + len(blob)]), f"the window page is not blank at +{off:04X}"
                    new[PAGE + off:PAGE + off + len(blob)] = blob
            h = (dskx.replace_file if n == "COMMONXX" else dskx.overwrite_file)(d, secs, first, f"{n}.BIN", new)      # DIRECT_DRAW appends its routines at &A000: COMMONXX may need more blocks
            print(f"{n}.BIN: {len(new)} bytes written, header kept (load {h['load']:04X})")
            if n == "COMMON2X":      # the title music overlays 4 KB of this code block in RAM bank 7 (musiquex.asm): NOTMUSIC.BIN holds those bytes, loadNotMusique reads them back
                slot = symbols("common2x.asm")["loc_604A"] - 0x4A - 0xC000
                dskx.overwrite_file(d, secs, first, "NOTMUSIC.BIN", bytes(new[slot:slot + 0x1000]))
                print(f"NOTMUSIC.BIN: COMMON2X offset {slot:04X}, 4096 bytes")
    # The flight images (mission images, order FLIGHT_TAGS, 0x260 bytes each) ride behind INDICATO: bankInit loads the file into bank 5 at &5000, so slot 0 is at &6000 (mxBankFlightImpl).
    ind = dskx.read_files(dskx.load_sectors(BASE))[(0, "INDICATO.BIN")]
    ind_data = ind[128:128 + 0x1000]
    assert len(ind_data) == 0x1000 and dskx.amsdos_header(ind)["length"] == 0x1000, "unexpected INDICATO.BIN"
    new_ind, load = ind_data + b"".join(flight_images), 0x5000
    assert 0x1000 + len(flight_images) * 0x260 <= 0x3000, "the flight images run past the end of bank 5"
    if re.search(r"^\s*DEFINE SPECIAL_CARGO\b", (SRC / "config.inc").read_text(), re.M):
        # the special cargo overlays J to O (slots of 0x200) in a 4 KB block in front: bankInit then loads the file at &4000 (docs/_special_cargo_plan.md)
        job = bytearray(0x1000)
        for tag in "JKLMNOBQ":
            i = 6 if tag == "B" else ord(tag) - ord("J")      # slot of the letter jobOverlay gets (B, the buy overlay, is called with "P": slot 6)
            if not (SRC / f"missions_overlay_{tag.lower()}.asm").exists():
                continue
            base, blob = sliced("largeaxx.asm", [f"-DOVL_{tag}"], "mxOverlayBase", "mxOverlayEnd", 0x840)
            assert len(blob) <= 0x200 and base + len(blob) <= 0x1A40, (tag, len(blob))
            job[i * 0x200:i * 0x200 + len(blob)] = blob
        new_ind, load = bytes(job) + new_ind, 0x4000
        assert len(new_ind) <= 0x4000, "INDICATO.BIN with the overlays runs past the end of bank 5"
    dskx.remove_file(d, secs, first, "INDICATO", "BIN")
    dskx.add_file(d, secs, first, "INDICATO", "BIN", new_ind, load)
    print(f"INDICATO.BIN: {len(new_ind)} bytes (INDICATO + {len(flight_images)} flight images{' + the special cargo block' if load == 0x4000 else ''}), load {load:04X}")
    txt = (ROOT / "src/disk/README.TXT").read_bytes().replace(b'RUN"ELITE\r\n', b'RUN"ELITE128\r\n').replace(b'RUN"ELITE\n', b'RUN"ELITE128\n')
    txt = txt.replace(b"Amstrad CPC 464 / 6128", b"Amstrad CPC 6128 only")
    txt = txt.replace(b"every ship in 3D", b"the ships, filled")
    recs = -(-len(txt) // 128)
    dskx.add_payload(d, secs, first, "README", "TXT", txt.ljust(recs * 128, b"\x1a"), recs)
    loading_label.stamp(d, secs, first, BASE, "128")      # "128" next to the ELITE logo of the loading picture
    # The ship viewer (RUN"SHOWSHPS): a stand-alone program like the 64K disk's, but with the filled hulls of the game. SHOWSHPS.BAS loads the ships into RAM banks 4-6 and the program
    # (src/viewer128/viewer.asm, the page flip prototype) at &8000; the data come from tools/mk_viewer128.py. The binaries are hidden like every other non-BASIC file.
    venv = {**os.environ, "HULLS": hulls} if hulls in ("stock", "arcelite") else None      # the viewer shows the hulls the game was built with (work/elite128/hulls_source.txt)
    subprocess.run([sys.executable, "-I", str(ROOT / "tools/mk_viewer128.py")], check=True, stdout=subprocess.DEVNULL, env=venv)
    r = subprocess.run([str(SJASM), "--nologo", "--msg=err", "viewer.asm"], cwd=ROOT / "src/viewer128", capture_output=True, text=True)
    if r.returncode:
        sys.exit("viewer.asm: assemble failed\n" + r.stdout[-400:])
    vdir = ROOT / "work/viewer128"
    bas = ROOT / "src/viewer128/SHOWSHPS.BAS"
    if bas.exists():
        dskx.add_padded(d, secs, first, "SHOWSHPS", "BAS", bas.read_bytes())
        for n in (4, 5, 6):
            dskx.add_file(d, secs, first, f"SHIPS{n}", "BIN", (vdir / f"ships{n}.bin").read_bytes(), 0x4000)
        dskx.add_file(d, secs, first, "VIEWER", "BIN", (vdir / "viewer.bin").read_bytes(), 0x8000)
        print("ship viewer: SHOWSHPS.BAS, SHIPS4-6.BIN, VIEWER.BIN")
    else:
        print("SHOWSHPS: not added (bash tools/build_show128.sh makes SHOWSHPS.BAS)")
    # The trainer and the save tools (src/cheats, tokenised by tools/build_cheat.sh): the same programs as on the 64K disk, with the 128K addresses and key (tools/cheat128.py derives both
    # from src/elite128; a stale table or key stops the build). CHEATB.BIN is the trainer's second stage (hidden); CONVSAVE converts saves between the 64K builds and this one.
    problems = cheat128.check()
    if problems:
        sys.exit("the trainer and save tools are stale: " + "; ".join(problems))
    for n in ("TRAINER", "EDITSAVE", "LISTSAVE", "CONVSAVE"):
        dskx.add_padded(d, secs, first, n, "BAS", (ROOT / "src/cheats" / f"{n}.BAS").read_bytes(), replace=True)
    dskx.add_padded(d, secs, first, "CHEATB", "BIN", (ROOT / "src/cheats/CHEATB.BAS").read_bytes(), replace=True)
    print("trainer and save tools: TRAINER.BAS, CHEATB.BIN, EDITSAVE.BAS, LISTSAVE.BAS, CONVSAVE.BAS")
    # The loader is ELITE128.BAS on this disk (RUN"ELITE128): Firebird's ELITE.BAS, same program, renamed with its AMSDOS header (name and checksum) so that nobody starts the 128K disk as the 64K game.
    if not dskx.rename_file(d, secs, first, "ELITE", "BAS", "ELITE128"):
        sys.exit("ELITE.BAS is not on the base disk")
    print("ELITE.BAS renamed ELITE128.BAS")
    # Firebird's own CHEAT.BAS pokes 64K addresses (docs/_cheats.md): on the relocated layout it would write into the wrong bytes, so the disk does not carry it.
    removed = dskx.remove_file(d, secs, first, "CHEAT", "BAS")
    print(f"CHEAT.BAS (Firebird's, 64K pokes): {removed} directory entries removed")
    hidden, shown = hide_entries(d, secs, first)
    print(f"{len(hidden)} directory entries hidden (System attribute), visible: {', '.join(sorted(shown))}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    dskx.write_atomic(OUT, d)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
