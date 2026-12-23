"""Tests that need the native extension skip, with this reason, when it has not been built (audit D8). A build that is there
but does not load is a defect: those tests then run and fail."""
import unittest
from pathlib import Path

BUILD = Path(__file__).resolve().parents[1] / 'native' / 'rei_native' / 'target' / 'pyimport'
BUILT = (BUILD / 'rei_native').exists()
REASON = 'no native build in this checkout: run native/harness/build_win.sh or build_linux.sh'
needs_native = unittest.skipUnless(BUILT, REASON)
