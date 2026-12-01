#!/usr/bin/env python3
"""The 64K docking margin (-DDOCK_MARGIN) in `run_all.py --emu`: test_dock64.py with the argument `margin` (the English game; German and French by hand: `test_dock64.py de margin`). Without the margin the same test fails (two empty frames)."""
import runpy
import sys
from pathlib import Path

sys.argv = [sys.argv[0], "margin"]
runpy.run_path(str(Path(__file__).with_name("test_dock64.py")), run_name="__main__")
