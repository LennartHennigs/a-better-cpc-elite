#!/usr/bin/env bash
# Install Ghidra (NSA reverse-engineering suite, with a decompiler) from Homebrew core: the bottled formula `ghidra` 12.2, which pulls in openjdk@25.
# Run it yourself: bash scripts/install-ghidra.sh
# Used for: reading ArcElite (ARM, Norcroft C, no symbols) as C: scripts/ghidra-arcelite.sh imports work/arcelite/ilite_aif.bin and exports the decompiled functions.
set -euo pipefail

command -v brew >/dev/null || { echo "missing: Homebrew (https://brew.sh)" >&2; exit 1; }

if brew list ghidra >/dev/null 2>&1; then
  echo "ghidra is already installed"
else
  brew install ghidra
fi

echo
echo "Installed under: $(brew --prefix ghidra)"
echo "Headless tool:   $(command -v ghidra-analyzeHeadless 2>/dev/null || find -L "$(brew --prefix ghidra)" -name analyzeHeadless -type f 2>/dev/null | head -1)"
echo "GUI:             ghidra  (or ghidraRun)"
