"""AB-1 substrate A4 = the engine's A3 plus three standard list idioms (built-in knowledge, labelled as such).

Added after the F0 development finding (NOTES.md): REI's base `sort` orders by text, and two idioms that natural list
code uses constantly were missing. The engine's own files are not changed (earlier results stay reproducible).
  d_nsort   numeric ascending sort                     sorted(xs)
  d_div     floor division, ValueError on 0 (like d_mod)  a // b
  d_every2  every other element from the first          xs[::2]
"""
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[2] / 'engine'
sys.path.insert(0, str(ENGINE))
from exnihilo.substrates import A3  # noqa: E402
from exnihilo.cosmos import nums  # noqa: E402


def _div(a, b):
    if not b:
        raise ValueError('div 0')
    return a // b


A4 = {**A3,
      'd_nsort': (('list',), 'list', lambda x: sorted(nums(x))),
      'd_div': (('number', 'number'), 'number', _div),
      'd_every2': (('list',), 'list', lambda x: list(x[::2]))}
