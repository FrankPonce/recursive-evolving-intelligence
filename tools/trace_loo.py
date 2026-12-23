"""TRACE-LOOP leave-one-out (experiments/TRACE-LOOP/PLAN-B.md), on demand: bench_mode with named stages switched off, so
tools/trace_report.py can give their MARGINAL unique finds (tasks no other stage solves) against a run with all stages.
A stage switched off returns nothing at once; its unused time passes on as today's scheduler rule says. Patches are
installed at import from LOO_STAGES, so bench_mode's spawned workers (which import this file as __mp_main__) get them.

  python3 tools/trace_loo.py --stages decompose-v1[,bidir,...] -- OUT <bench_mode arguments>
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / 'experiments' / 'EXT-3'):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
from rei import engine as _engine  # noqa: E402,F401

KNOWN = ('deduce', 'bidir', 'const1', 'compose1')     # plus any REI-best peer name (exnihilo.reasoning.PEERS)


def _install(stages):
    from exnihilo import reasoning
    from rei import compose1, const1, deduce as D, solver
    bad = [s for s in stages if s not in KNOWN and s not in reasoning.PEERS]
    if bad:
        raise SystemExit(f'unknown stages {bad}')
    if 'deduce' in stages:
        D.deduce = lambda task, lib, seconds, *a, **k: None
    if 'bidir' in stages:
        solver.Rei._bidir = lambda self, task, macros, seconds: None
    if 'const1' in stages:
        const1.stage = lambda rei, task, seconds, *a, **k: None
    if 'compose1' in stages:
        compose1.stage = lambda rei, task, seconds, *a, **k: None
    peers = [s for s in stages if s in reasoning.PEERS]
    if peers:
        real = reasoning.run

        def run(peer, g, task, seconds, measure_memory=False):
            if peer in peers:
                return {'peer': peer, 'provenance': 'taught', 'program': None, 'claimed': False, 'fits_visible': False,
                        'partial': None, 'info': {'loo': True}, 'cost': {'wall': 0.0, 'cpu': 0.0, 'peak_mb': None}}
            return real(peer, g, task, seconds, measure_memory)
        reasoning.run = run


if os.environ.get('LOO_STAGES'):
    _install([s for s in os.environ['LOO_STAGES'].split(',') if s])


if __name__ == '__main__':
    args = sys.argv[1:]
    stages = args[args.index('--stages') + 1]; rest = args[args.index('--') + 1:]
    os.environ['LOO_STAGES'] = stages
    _install([s for s in stages.split(',') if s])
    import bench_mode
    bench_mode.main(rest)
