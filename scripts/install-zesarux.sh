#!/usr/bin/env bash
# Build and install ZEsarUX 13.0 (a scriptable ZX Spectrum emulator with a debugger and a remote protocol) from source into ~/.local (macOS, needs git and Xcode's compiler).
# Run it yourself: bash scripts/install-zesarux.sh
# Why from source: the Homebrew package is disabled (2026-09-01, it fails the Gatekeeper check); a local build is not quarantined.
# The source is cloned into work/tools/src/zesarux (read only for us, third party), built in place, installed to ~/.local (bin/zesarux, share/zesarux).
# Used for: running the Elite Legend and Elite 3 disks and reading their memory (docs/_elite_legend.md, TODO.md).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="$ROOT/work/tools/src/zesarux"
PREFIX="${PREFIX:-$HOME/.local}"
JOBS="$(sysctl -n hw.ncpu 2>/dev/null || echo 4)"
REF="${ZESARUX_REF:-ZEsarUX-13.0}"     # tag of the release checked on 2026-12-01 (0bb4277d)

for tool in git make cc; do
  command -v "$tool" >/dev/null || { echo "missing: $tool (xcode-select --install)" >&2; exit 1; }
done

mkdir -p "$(dirname "$SRC")"
if [ -d "$SRC/.git" ]; then
  git -C "$SRC" fetch -q --depth 1 origin "refs/tags/$REF:refs/tags/$REF" || true
else
  git clone -q --depth 1 --branch "$REF" https://github.com/chernandezba/zesarux.git "$SRC"
fi
git -C "$SRC" checkout -q "$REF"

cd "$SRC/src"
# the Cocoa video driver is the macOS default; no audio or network extras needed here
./configure --prefix "$PREFIX" --disable-caca --disable-aa --disable-cursesw
make clean >/dev/null 2>&1 || true
make -j"$JOBS"
make install

echo
echo "Installed: $PREFIX/bin/zesarux ($("$PREFIX/bin/zesarux" --version 2>&1 | head -1))"
echo "Next (the user starts it; the remote protocol lets Claude read memory over telnet):"
echo "  $PREFIX/bin/zesarux --machine 128k --enable-betadisk --enable-trd-emulation --enable-remoteprotocol \"$ROOT/work/legend_trd/v109/Elite_Legend_128K_Eng.trd\""
echo "If macOS blocks the app: it is a local build, so 'xattr -dr com.apple.quarantine $PREFIX/bin/zesarux' only applies when it was copied from elsewhere."
