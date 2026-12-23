"""Alias kept for reproducibility: the substrates now live in exnihilo/substrates.py (same module object)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import exnihilo.substrates as _substrates  # noqa: E402

sys.modules[__name__] = _substrates
