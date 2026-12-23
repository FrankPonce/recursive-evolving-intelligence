"""NATIVE-3 port 1: rei.native_fitscan.first_fit vs rei.solver's Python fit scan.

    python -I fitscan_equiv.py [--tasks 60] [--cands 3000] [--seed 0]

Context: the bidir stage's (language v2 + REI extras + A3 + h_map/h_filter) with named library entries (plain, and with
private dependencies as under CTX). Trials: the kept trials of the resumable enumerator on curriculum and synthetic tasks
(the bidir stage scans exactly these). Cases: the task's own (often one trial fits) and, for half the tasks, cases with
one output altered (usually none fits, so the whole list is scanned). Variants: no meter; work mode with NATIVE_EXEC
off (Python counting path) and on (native-kernel path); an allowance that runs out during the scan. Compared: the
returned program, the exception, every meter counter (budget and recorded).
"""
import contextlib, copy, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'native' / 'harness')]
from rei import engine  # noqa: F401
from rei import backend as _backend; _backend.apply('python')  # noqa: E402  Python reference (native3 is REI's default: rei/backend.py)
from rei import limits as _limits; _limits.from_argv(sys.argv)  # noqa: E402  --limits legacy-256|seq-8192
import rei.native_exec  # noqa: F401
import factorial_equiv as FE
from rei import native_fitscan as NFS, solver, work as W
from rei.solver import ab_ctx, language
from exnihilo import schedule
from exnihilo.cosmos import dump
from exnihilo.genesis import _inputs


def scan_python(trials, cases):
    return next((t['program'] for t in trials if solver._fits(t['program'], cases)), None)


def run(fn, trials, cases, meter_mode, native_exec, limit):
    m = W.Meter() if meter_mode else None
    W.NATIVE_EXEC = native_exec
    out, exc = None, None
    with (W.work_mode(m) if m is not None else contextlib.nullcontext()):
        if m is not None and limit is not None:
            m.limit = m.units() + limit
        try:
            out = fn(trials, cases)
        except W.WorkExhausted as x:
            exc = ('WorkExhausted', x.args)
        finally:
            if m is not None: m.limit = None
    W.NATIVE_EXEC = False
    return {'program': dump(out) if out is not NotImplemented else 'FALLBACK', 'exc': exc, 'meter': dict(m.c) if m else None}


def main():
    a = sys.argv[1:]
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    ntask, cands, seed = int(opt('--tasks', 60)), int(opt('--cands', 3000)), int(opt('--seed', 0))
    rng = random.Random(seed)
    tasks = FE.curriculum_tasks() + FE.synthetic_tasks(rng, ntask)
    rng.shuffle(tasks); tasks = tasks[:ntask]
    rei = FE.make_rei()
    runs = bad = 0; found = exhausted = scanned = 0
    with language():
        for libmode in ('named', 'private'):
            with (FE.private_lib(rei) if libmode == 'private' else contextlib.nullcontext()), rei._named(), ab_ctx():
                for ti, task in enumerate(tasks):
                    xs = _inputs(task)
                    e = schedule.ResumableEnumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.arm(task)
                    e.slice(cands=cands)
                    trials = e.trials
                    variants = [task['cases']]
                    alt = copy.deepcopy(task['cases']); alt[-1]['output'] = [987654]
                    variants.append(alt)
                    for cases in variants:
                        for meter_mode, nexec in ((False, False), (True, False), (True, True)):
                            limits = [None]
                            if meter_mode: limits.append(rng.choice([2000, 20000, 200000, 2000000]) * 100)
                            for limit in limits:
                                rp = run(scan_python, trials, cases, meter_mode, nexec, limit)
                                rn = run(NFS.first_fit, trials, cases, meter_mode, nexec, limit)
                                runs += 1; scanned += len(trials)
                                found += rp['program'] != 'null'; exhausted += rp['exc'] is not None
                                if rp != rn:
                                    bad += 1
                                    if bad <= 8:
                                        print('MISMATCH', libmode, task['id'], meter_mode, nexec, limit, flush=True)
                                        for k in rp:
                                            if rp[k] != rn[k]: print('   ', k, str(rp[k])[:200], '|', str(rn[k])[:200])
    print(f'TOTAL runs {runs}, mismatching {bad}; found {found}, exhausted {exhausted}, trials scanned {scanned}; '
          f'native scans {dict(NFS.SCANS)}, fallbacks {dict(NFS.FALLBACKS)}')


if __name__ == '__main__':
    main()
