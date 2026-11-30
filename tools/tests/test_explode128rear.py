#!/usr/bin/env python3
"""test_explode128.py in the rear view (VIEW=1): a kill behind the player must put its cloud on the mirrored side. Same usage and needs as test_explode128.py."""
import os
import runpy
from pathlib import Path

os.environ["VIEW"] = "1"
runpy.run_path(str(Path(__file__).resolve().parent / "test_explode128.py"), run_name="__main__")
