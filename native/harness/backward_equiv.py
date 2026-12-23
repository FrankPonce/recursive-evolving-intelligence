"""NATIVE-3 port 4: backward search with native witness scans (rei.native_backward) vs the reference.

    python -I backward_equiv.py [--tasks 40] [--seed 0] [--cands 3000]

Context: the bidir stage's (language v2 + REI extras + A3 + h_map/h_filter, named library entries). Per task: the
resumable enumerator's forward run (its cache is backward's table), then Genesis._backward_in under the selectors
'sel1gi' (REI's), 'sel1g', 'sel1' and 'all', each from an identical copy of the witness state. Variants: no meter (far
deadline); work mode, NATIVE_EXEC off and on, a 3 s virtual deadline, a short one, and an allowance ending inside the
search. Compared: returned program, info, the witness state after the call, every meter counter, the exception.
"""
import contextlib, copy, json, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'native' / 'harness')]
from rei import engine  # noqa: F401
from rei import backend as _backend; _backend.apply('python')  # noqa: E402  Python reference (native3 is REI's default: rei/backend.py)
from rei import limits as _limits; _limits.from_argv(sys.argv)  # noqa: E402  --limits legacy-256|seq-8192
import rei.native_exec  # noqa: F401
import factorial_equiv as FE
from rei import native_backward as NB, work as W
from rei.solver import ab_ctx, language
from exnihilo import schedule
from exnihilo.cosmos import dump
from exnihilo.genesis import _inputs


def run(native, rei, task, e, selector, meter_mode, nexec, secs, limit, ws0):
    (NB.enable if native else NB.disable)()
    W.NATIVE_EXEC = nexec
    rei.g.state['witnesses'] = copy.deepcopy(ws0)
    m = W.Meter() if meter_mode else None
    out, exc = None, None
    with (W.work_mode(m) if m is not None else contextlib.nullcontext()):
        from exnihilo import genesis
        t0 = genesis.time.perf_counter()
        if m is not None and limit is not None: m.limit = m.units() + limit
        try:
            p, info = rei.g._backward_in(task, e, t0 + secs, None, selector)
            out = (dump(p), json.dumps(info, sort_keys=True, default=str))
        except W.WorkExhausted as x:
            exc = ('WorkExhausted', x.args)
        finally:
            if m is not None: m.limit = None
    NB.disable(); W.NATIVE_EXEC = False
    return {'out': out, 'exc': exc, 'meter': dict(m.c) if m else None,
            'witnesses': json.dumps(rei.g.state['witnesses'], sort_keys=True, default=str)}


def table_check(e):
    """backward.build_table(e) with the fast paths (native table, plain-value shortcut) = the original build: identical
    dict contents and order, nums and lists (values with their exact types, programs)."""
    from exnihilo import backward as BW
    out = []
    for fast in (True, False):
        BW.FAST_TABLE[0] = fast
        try: tab, nums, lists = BW.build_table(e)
        finally: BW.FAST_TABLE[0] = True
        out.append(json.dumps([list(tab.items()), nums, lists]))
    return out[0] == out[1], len(tab)


def main():
    a = sys.argv[1:]
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    ntask, seed, cands = int(opt('--tasks', 40)), int(opt('--seed', 0)), int(opt('--cands', 3000))
    rng = random.Random(seed)
    tasks = FE.curriculum_tasks() + FE.synthetic_tasks(rng, ntask)
    for n in ('X1', 'X2'):
        tasks += json.load(open(ROOT / 'experiments' / 'NATIVE-2-factorial' / 'material' / f'{n}-io.json'))['tasks']
    rng.shuffle(tasks); tasks = tasks[:ntask]
    rei = FE.make_rei(); rei._load_memory()
    ws0 = copy.deepcopy(rei.g.state['witnesses'])
    runs = bad = found = exhausted = 0; tables = tbad = tsize = 0
    from rei.native_enum import NativeEnumerator
    with language(), rei._named(), ab_ctx():
        for t in tasks:
            task = {'cases': t['cases']}; xs = _inputs(task)
            e = schedule.ResumableEnumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.arm(task); e.slice(cands=cands)
            ne = NativeEnumerator({'t': {'train': xs, 'probe': xs}}); ne.run(0.0); ne.run(rng.choice([0.05, 0.3, 1.0]))
            for ee in (e, ne):
                ok, n = table_check(ee); tables += 1; tbad += not ok; tsize += n
                if not ok: print('TABLE MISMATCH', type(ee).__name__, flush=True)
            for selector in ('sel1gi', 'sel1g', 'sel1', 'all'):
                variants = [(False, False, 1e6, None)]
                for nexec in (False, True):
                    variants += [(True, nexec, 3.0, None), (True, nexec, rng.choice([0.002, 0.02, 0.2]), None),
                                 (True, nexec, 3.0, rng.choice([2000, 20000, 200000]) * 100)]
                for meter_mode, nexec, secs, limit in variants:
                    rp = run(False, rei, task, e, selector, meter_mode, nexec, secs, limit, ws0)
                    rn = run(True, rei, task, e, selector, meter_mode, nexec, secs, limit, ws0)
                    runs += 1; found += bool(rp['out'] and rp['out'][0] != 'null'); exhausted += bool(rp['exc'])
                    if rp != rn:
                        bad += 1
                        if bad <= 6:
                            print('MISMATCH', selector, meter_mode, nexec, secs, limit, flush=True)
                            for k in rp:
                                if rp[k] != rn[k]: print('   ', k, str(rp[k])[:300], '|', str(rn[k])[:300])
    rei.g.state['witnesses'] = ws0
    print(f'TABLES built {tables} (entries {tsize}), mismatching {tbad}')
    print(f'TOTAL runs {runs}, mismatching {bad + tbad}; found {found}, exhausted {exhausted}; native scans {dict(NB.CALLS)}, fallbacks {dict(NB.FALLBACKS)}')


if __name__ == '__main__':
    main()
