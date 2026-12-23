"""Level-0 seeds for BIDIR's forward enumerator (SEEDED-1, experiments/SMALLER-LESSONS/SEEDED-1.md; development switch,
OFF by default).

A seed is (operator, argument program), for example (a learned procedure's name, ['input']). Inside `seeded(seeds)`,
`Rei._bidir` adds each seed [operator, argument] to its forward enumerator's level 0, next to the input itself. Programs
built on it then sit one level lower than if the enumerator had to build the call first.

  seeded(seeds)   context manager: the seeds for every BIDIR enumeration inside the block; restored on exit, also after
                  an exception
  active()        True if seeds are set
  apply(e)        called by Rei._bidir on its fresh enumerator: each seed goes through the enumerator's own candidate
                  path (Enumerator._try at level 0). It is charged like any candidate under work budgets (generated,
                  executed, metered executions and visits), type-checked (a seed whose argument does not fit the world's
                  input kind is dropped), and deduplicated by behaviour against everything already seen (the input,
                  earlier seeds). Candidates found later with the same behaviour, constants included, are dropped as
                  usual.

Off (no seeds): Rei._bidir is unchanged and row-identical. On: Rei._bidir uses exnihilo's Python Enumerator, because the
native enumerator (rei/native_enum.py) has no seeding API. The Python enumerator is the native one's exact reference:
same candidates, order and charges under work budgets (native/harness differential tests). So results under work budgets
do not change, only wall time does.

The function is general: any caller may seed (operator, argument) pairs, for example TEXTBOOK-1's picked functions.
"""
from __future__ import annotations

import contextlib

SEEDS = [()]
STATS = {'offered': 0, 'kept': 0}


@contextlib.contextmanager
def seeded(seeds):
    old = SEEDS[0]; SEEDS[0] = tuple((op, list(arg)) for op, arg in seeds)
    try:
        yield
    finally:
        SEEDS[0] = old


def active():
    return bool(SEEDS[0])


def apply(e):
    """Add the active seeds to a fresh enumerator's level 0 (no-op when off). Returns how many were kept."""
    if not SEEDS[0]:
        return 0
    kept = 0
    for r in sorted(e.worlds):
        for op, arg in SEEDS[0]:
            before = len(e.levels[r].get(0, []))
            e._try(r, [op, arg], 0)
            STATS['offered'] += 1
            if len(e.levels[r].get(0, [])) > before:
                kept += 1; STATS['kept'] += 1
    return kept
