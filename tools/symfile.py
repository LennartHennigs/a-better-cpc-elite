"""Read a sjasmplus symbol file (`--sym=FILE`, lines `label: EQU 0x1234`) into {label: address}, and assemble a source file into (labels, raw image)."""
import subprocess
import sys
import tempfile
from pathlib import Path

SJASM = Path.home() / ".local/bin/sjasmplus"
LARGEAXX_INCLUDES = ("missions_docked.asm", "sell_all.asm")      # files INCLUDEd by src/elite128/largeaxx.asm: their labels belong to largeaxx (gen_equs.py, sync_equs.py); the overlays are not listed (they have no cross-file users)
COMMONXX_INCLUDES = ("gaps.asm", "missions_flight.asm", "direct_draw.asm", "explode.asm")      # files INCLUDEd by src/elite128/commonxx.asm: their labels belong to commonxx (gen_equs.py, sync_equs.py)


def read_sym(path, *wanted):
    """All labels of the symbol file as {name: address}. Exits naming the file when one of `wanted` is not in it."""
    labels = {}
    for line in Path(path).read_text().splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[0].endswith(":"):
            labels[parts[0][:-1]] = int(parts[2], 16)
    missing = [n for n in wanted if n not in labels]
    if missing:
        sys.exit(f"{Path(path).name}: label(s) not found: {', '.join(missing)}")
    return labels


def assemble(src, flags=(), cwd=None, wanted=()):
    """sjasmplus SRC with FLAGS (e.g. -DFL_1) in a temp dir -> (labels, raw image); exits when a label in `wanted` is missing, or with the end of sjasmplus' output when the assembly fails."""
    with tempfile.TemporaryDirectory() as tmp:
        raw, sym = Path(tmp) / "x.bin", Path(tmp) / "x.sym"
        r = subprocess.run([str(SJASM), "--nologo", *flags, f"--raw={raw}", f"--sym={sym}", str(src)], capture_output=True, text=True, cwd=cwd)
        if r.returncode or not sym.exists():
            sys.exit(f"{src} {' '.join(flags)}: assemble failed\n{r.stdout[-400:]}")
        return read_sym(sym, *wanted), (raw.read_bytes() if raw.exists() else b"")
