#!/usr/bin/env bash
# Import ArcElite's unpacked image into a Ghidra project (headless), analyse it and export every function as C to work/arcelite/ghidra/ilite_decomp.c.
# Run it yourself after scripts/install-ghidra.sh: bash scripts/ghidra-arcelite.sh        (takes a while: about 1000 functions, minutes to an hour)
# Input: work/arcelite/ilite_aif.bin (base &8000, ARM little endian, entry &59944; docs_other/_arcelite.md). Nothing leaves work/.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IN="$ROOT/work/arcelite/ilite_aif.bin"
OUT="$ROOT/work/arcelite/ghidra"
[ -f "$IN" ] || { echo "missing: $IN" >&2; exit 1; }

AH="$(command -v ghidra-analyzeHeadless 2>/dev/null || find -L "$(brew --prefix ghidra 2>/dev/null)" -name analyzeHeadless -type f 2>/dev/null | head -1)"
[ -n "$AH" ] || { echo "analyzeHeadless not found: run scripts/install-ghidra.sh" >&2; exit 1; }

mkdir -p "$OUT"
"$AH" "$OUT" arcelite -overwrite \
  -import "$IN" -loader BinaryLoader -loader-baseAddr 0x8000 \
  -processor "ARM:LE:32:v4" \
  -scriptPath "$ROOT/tools/ghidra" -preScript ReadOnlyBlocks.java -postScript ExportDecomp.java "$OUT/ilite_decomp.c"
echo "wrote $OUT/ilite_decomp.c"
