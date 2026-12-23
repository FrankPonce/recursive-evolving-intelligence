"""NATIVE-3 port 2: rei.deduce with native loops (deduce.NATIVE) vs its Python loops.

    python -I deduce_equiv.py [--tasks 60] [--seed 0]

Context: the deduce stage's (language v2 + REI extras + A3 + h_map/h_filter) with named library entries as structural
steps (plain, and with private dependencies as under CTX). Tasks: curriculum lessons, synthetic tasks, and deduce-shaped
ones (element maps, filters, filter-maps, with constants above 9; and near misses that defeat each core). Variants: no
meter (with a deadline far away: real-clock deadlines are not reproducible); work mode, NATIVE_EXEC off and on, with the
deduce share of 2 s of virtual time and with short shares and allowances that end inside the scans. Compared: the
returned program, the exception, every meter counter (budget and recorded).
"""
import contextlib, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'native' / 'harness')]
from rei import engine  # noqa: F401
from rei import backend as _backend; _backend.apply('python')  # noqa: E402  Python reference (native3 is REI's default: rei/backend.py)
from rei import limits as _limits; _limits.from_argv(sys.argv)  # noqa: E402  --limits legacy-256|seq-8192
import rei.native_exec  # noqa: F401
import factorial_equiv as FE
from rei import deduce as D, native_deduce as ND, work as W
from rei.solver import ab_ctx, language, lib_name
from exnihilo.cosmos import dump


def shaped(rng, n):
    out = []
    for i in range(n):
        xs = [[rng.randint(0, 30) for _ in range(rng.randint(2, 7))] for _ in range(4)]
        kind = i % 6
        if kind == 0: f = lambda x: [3 * v + 7 for v in x]
        elif kind == 1: f = lambda x: [v for v in x if v > 12]
        elif kind == 2: f = lambda x: [v * v for v in x if v % 3 == 1]
        elif kind == 3: f = lambda x: sorted(v + 10 for v in x)[::-1]
        elif kind == 4: f = lambda x: [v % 7 for v in x[1:]]
        else: f = lambda x: [v for v in x if v % 2 == 0][:-1] if x else []
        ys = [f(x) for x in xs]
        if i % 5 == 4: ys[-1] = ys[-1] + [99]                       # a near miss
        out.append({'id': f'shaped{i}', 'cases': [{'input': x, 'output': y} for x, y in zip(xs, ys)]})
    return out


def run(native, task, lib, seconds, meter_mode, nexec, limit):
    D.NATIVE = native; W.NATIVE_EXEC = nexec
    m = W.Meter() if meter_mode else None
    out, exc = None, None
    with (W.work_mode(m) if m is not None else contextlib.nullcontext()):
        if m is not None and limit is not None: m.limit = m.units() + limit
        try:
            out = D.deduce(task, lib, seconds)
        except W.WorkExhausted as x:
            exc = ('WorkExhausted', x.args)
        except D.ERR as x:
            exc = (type(x).__name__, str(x)[:80])
        finally:
            if m is not None: m.limit = None
    D.NATIVE = False; W.NATIVE_EXEC = False
    return {'program': dump(out), 'exc': exc, 'meter': dict(m.c) if m else None}


def main():
    a = sys.argv[1:]
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    ntask, seed = int(opt('--tasks', 60)), int(opt('--seed', 0))
    rng = random.Random(seed)
    tasks = FE.curriculum_tasks() + FE.synthetic_tasks(rng, ntask) + shaped(rng, ntask)
    rng.shuffle(tasks); tasks = tasks[:ntask]
    rei = FE.make_rei()
    runs = bad = found = exhausted = 0
    with language():
        for libmode in ('named', 'private'):
            with (FE.private_lib(rei) if libmode == 'private' else contextlib.nullcontext()), rei._named(), ab_ctx():
                lib = [[n, ['input']] for n in rei.names()]
                for task in tasks:
                    variants = [(1e6, False, False, None)]
                    for nexec in (False, True):
                        variants += [(2.0, True, nexec, None), (rng.choice([0.01, 0.05, 0.2]), True, nexec, None),
                                     (2.0, True, nexec, rng.choice([5000, 50000, 500000, 5000000]) * 100)]
                    for seconds, meter_mode, nexec, limit in variants:
                        rp = run(False, task, lib, seconds, meter_mode, nexec, limit)
                        rn = run(True, task, lib, seconds, meter_mode, nexec, limit)
                        runs += 1; found += rp['program'] != 'null'; exhausted += bool(rp['exc'])
                        if rp != rn:
                            bad += 1
                            if bad <= 8:
                                print('MISMATCH', libmode, task['id'], seconds, meter_mode, nexec, limit, flush=True)
                                for k in rp:
                                    if rp[k] != rn[k]: print('   ', k, str(rp[k])[:200], '|', str(rn[k])[:200])
    print(f'TOTAL runs {runs}, mismatching {bad}; found {found}, exhausted {exhausted}; native calls {dict(ND.CALLS)}, fallbacks {dict(ND.FALLBACKS)}')


if __name__ == '__main__':
    main()
