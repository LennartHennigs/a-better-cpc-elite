#!/usr/bin/env python3
"""The 64K exact line clip (-DEXACT_CLIP) in `run_all.py --emu`: test_lines64.py with the argument `clip` (the English game; German and French by hand: `test_lines64.py de clip`, they need the snapshots of snap_flight64.py)."""
import runpy
import sys
from pathlib import Path

sys.argv = [sys.argv[0], "clip"]
runpy.run_path(str(Path(__file__).with_name("test_lines64.py")), run_name="__main__")
