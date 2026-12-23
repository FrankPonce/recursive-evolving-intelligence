"""AB-2 solver arms (equal wall-clock per task; every arm returns an ordinary REI program verified on the visible cases).

  ref      the engine's reference enumerator (AB-1's search), substrate A5 + map/filter, library as macros
  pulsar   the same enumerator with PULSAR's adopted fast paths ('accelerated' profile; docs/imported/exnihilo/PULSAR.md)
  bidir    pulsar + Genesis's bidirectional reasoning (PROP-1A W20R: forward 20 %, backward search with REI's ACQUIRED,
           certified witnesses from the confirmed archive, forward resumes); engine code, called as Genesis does
  deduce   pulsar + structured decomposition (deduce.py: structural chain -> map / filter / filter-map core)
  full     deduce (30 %) -> bidir on the rest of the budget
Call `setup(arm)` once per worker process.
"""
from __future__ import annotations

import sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import deduce as D  # noqa: E402
from exnihilo import pulsar, search  # noqa: E402
from exnihilo import witnesses as W  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402

ARMS = ('ref', 'pulsar', 'bidir', 'deduce', 'full')
_G = [None]


def setup(arm):
    pulsar.profile('reference' if arm == 'ref' else 'accelerated')
    if arm in ('bidir', 'full') and _G[0] is None:
        g = Genesis()
        for c in W.load_archive(root=D.ENGINE):
            g.admit_witness(c)
        _G[0] = g


def _enum(task, macros, seconds):
    xs = [c['input'] for c in task['cases']]
    e = search.Enumerator({'t': {'train': xs, 'probe': xs}}, macros); e.run(0.0)
    return e


def bidir(task, lib, seconds, share=0.2):
    t0 = time.perf_counter(); macros = [('list', b) for b in lib]
    e = _enum(task, macros, seconds); done = e.run(share * seconds)
    p = next((t['program'] for t in e.trials if D.fits(t['program'], task['cases'])), None)
    if p is None and _G[0] is not None and _G[0].witness_ids('active'):
        try:
            p, _ = _G[0]._backward_in(task, e, t0 + seconds, None)
        except D.ERR:
            p = None
    if p is None and time.perf_counter() - t0 < seconds:
        n = len(e.trials); e.run(max(0.0, seconds - (time.perf_counter() - t0)), start=done + 1)
        p = next((t['program'] for t in e.trials[n:] if D.fits(t['program'], task['cases'])), None)
    return p


def solve(arm, task, lib, seconds):
    t0 = time.perf_counter()
    if arm in ('ref', 'pulsar'):
        return D.enum_solve(task, [('list', b) for b in lib], seconds)
    if arm == 'bidir':
        return bidir(task, lib, seconds)
    if arm == 'deduce':
        return D.solve2(task, lib, seconds)
    p = D.deduce(task, lib, 0.3 * seconds)
    return p if p is not None else bidir(task, lib, max(0.0, seconds - (time.perf_counter() - t0)))
