"""OBSERVATORY-1 hard requirement check: rows identical with tracing OFF vs a level, at a work budget; wall overhead.

    py -3.12 experiments/OBSERVATORY/identity.py N SECONDS LEVEL [FAMILIES_PY] [START]
Generated tasks only (P3 families: experiments/VERIFIER/families.py on claude/verifier-p3, or a copy given as
FAMILIES_PY). For each task: solve in the single-shot default profile under a fresh work meter, once with tracing OFF and
once at LEVEL (fresh Rei each pass, same order). Compares program, via, units, every meter counter and the solve record;
prints the wall time of both passes and the number of events.
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main():
    n, secs, lvl = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    fam_py = sys.argv[4] if len(sys.argv) > 4 else str(ROOT / 'experiments' / 'VERIFIER' / 'families.py')
    start = int(sys.argv[5]) if len(sys.argv) > 5 else 970000
    spec = importlib.util.spec_from_file_location('fam', fam_py); fam = importlib.util.module_from_spec(spec); spec.loader.exec_module(fam)
    from rei import observe, work as W
    from rei.solver import Rei, language
    from exnihilo.cosmos import dump
    tasks = fam.tasks(n, start)
    from rei import solver
    solver.warm_process(1.0)
    res = {}
    for name in ('OFF', 'OFF2', lvl):
        rei = Rei(mode='single-shot'); rows = []; t0 = time.perf_counter()
        with language(), observe.recording('OFF' if name == 'OFF2' else name, None) as evs:
            for t in tasks:
                m = W.Meter()
                with W.work_mode(m), rei.exam():
                    r = rei.solve({'cases': t['cases']}, secs)
                rows.append({'program': dump(r.get('program')), 'via': r.get('via'),
                             'budget': {k: m.c[k] for k in W.COUNTERS}, 'units': m.units(), 'recorded': dict(m.c),
                             'solve': {k: v for k, v in m.solves[-1].items() if k not in ('wall_s', 'cpu_s', 'mem')}})
            n_ev = len(evs)
        res[name] = {'rows': rows, 'wall': round(time.perf_counter() - t0, 3), 'events': n_ev}
    dec = lambda r: {k: v for k, v in r.items() if k != 'recorded'}      # decisions, charges, budget counters, solve record
    # control: OFF vs OFF in one process. Recorded-only cache statistics (memo hits, cache builds) depend on process
    # history by design (rei/work.py: never budgeted); decisions and budget counters must not
    ctl = [dec(a) == dec(b) for a, b in zip(res['OFF']['rows'], res['OFF2']['rows'])]
    same = [dec(a) == dec(b) for a, b in zip(res['OFF2']['rows'], res[lvl]['rows'])]
    full = [a == b for a, b in zip(res['OFF2']['rows'], res[lvl]['rows'])]
    print(json.dumps({'tasks': n, 'seconds': secs, 'level': lvl, 'control_identical': sum(ctl), 'identical_rows': sum(same), 'identical_incl_recorded': sum(full),
                      'differing': [i for i, s in enumerate(same) if not s],
                      'wall_off': res['OFF2']['wall'], 'wall_on': res[lvl]['wall'],
                      'overhead_pct': round(100 * (res[lvl]['wall'] / res['OFF2']['wall'] - 1), 1), 'events': res[lvl]['events']}))
    if not all(same):
        sys.exit(1)


if __name__ == '__main__':
    main()
