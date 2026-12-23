"""Alias kept for reproducibility of every script that does `import libenum`: the enumerator now lives in
exnihilo/search.py (same module object, behaviour unchanged)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import exnihilo.search as _search  # noqa: E402

sys.modules[__name__] = _search
