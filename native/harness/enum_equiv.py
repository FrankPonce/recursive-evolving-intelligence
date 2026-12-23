"""Search-level differential test: rei_native.Enumerator vs exnihilo.schedule.ResumableEnumerator (PULSAR accelerated).

    python enum_equiv.py IO.json [IO.json ...] [--tasks 40] [--cands 3000] [--speed 20000]

Per task (visible inputs only), same candidate budget: found program, generated and executed counts, every kept trial
(program, order, ok, novel), level sizes; resumability (slices of 257 candidates vs one slice). Then speed: the probe's
fixed unsolvable task, N candidates, Python vs native, paired and unprofiled. Prints counts and mismatch details.
"""
import json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'native/rei_native/target/pyimport'))
from rei import engine  # noqa: F401
from rei import backend as _backend; _backend.apply('python')  # noqa: E402  Python reference (native3 is REI's default: rei/backend.py)
from rei import limits as _limits; _limits.from_argv(sys.argv)  # noqa: E402  --limits legacy-256|seq-8192
from rei import bench
from exnihilo import cosmos, pulsar, search
from exnihilo.cosmos import dump, IDENT
from exnihilo.schedule import ResumableEnumerator
import rei_native


VIS = [0]
_eval = pulsar.evaluate


def _counting(q, inp, cache):
    r = _eval(q, inp, cache); VIS[0] += sum(r[3]); return r


search.pulsar.evaluate = _counting  # count charged visits on the Python side (search calls pulsar.evaluate)


def py_run(xs, task, cands):
    e = ResumableEnumerator({'t': {'train': xs, 'probe': xs}}, ()); e.run(0.0); e.arm(task)
    VIS[0] = 0  # after e.run(0.0): the one-time element-function pool build is not part of the search
    t0 = time.perf_counter(); f = e.slice(cands=cands); dt = time.perf_counter() - t0
    e.visits_total = VIS[0]
    return e, f, dt


def nat_new(xs, e):
    ne = rei_native.Enumerator(cosmos.OPS, cosmos.HIGHER, xs, search._POOLS[search.pool_key()])
    ne.arm(e.ykey, [(c['input'], dump(c['output'])) for c in e.task['cases']])
    return ne


def compare(xs, task, cands, tag):
    e, f, _ = py_run(xs, task, cands)
    ne = nat_new(xs, e); nf = ne.slice(cands)
    pt = [t['program'] for t in e.trials]; nt = ne.trial_programs()
    pf = [(t['trial'], t['ok'], t['novel']) for t in e.trials]; nf_ = ne.trial_flags()
    plev = [len(e.levels['t'].get(i, [])) for i in range(max(e.levels['t']) + 1)]
    problems = []
    if dump(f) != dump(nf): problems.append(('found', dump(f)[:80], dump(nf)[:80]))
    if (e.generated, e.n) != (ne.generated, ne.n): problems.append(('counts', (e.generated, e.n), (ne.generated, ne.n)))
    if dump(pt) != dump(nt):
        i = next((i for i, (a, b) in enumerate(zip(pt, nt)) if dump(a) != dump(b)), min(len(pt), len(nt)))
        problems.append(('trials', len(pt), len(nt), 'first difference at', i, dump(pt[i])[:90] if i < len(pt) else None, dump(nt[i])[:90] if i < len(nt) else None))
    elif pf != [tuple(x) for x in nf_]: problems.append(('flags',))
    if e.visits_total != ne.visits_total: problems.append(('visits', e.visits_total, ne.visits_total))
    if plev != ne.level_sizes()[:len(plev)]: problems.append(('levels', plev, ne.level_sizes()))
    # resumability: slices of 257
    if f is None:
        nr = nat_new(xs, e); g = 0
        while g < cands:
            k = min(257, cands - g); nr.slice(k); g += k
        if dump(nr.trial_programs()) != dump(nt) or nr.generated != ne.generated: problems.append(('resume',))
    return problems, ne, f is not None


STR_TARGETS = [['d_words', IDENT], ['h_map', ['d_cup', IDENT], IDENT], ['d_join', ['d_words', IDENT], ['d_ksp', IDENT]],
               ['d_count', IDENT, ['d_head', IDENT]], ['d_runs', IDENT], ['h_filter', ['d_calpha', IDENT], IDENT],
               ['d_remove', IDENT, ['d_last', IDENT]], ['reverse', ['h_map', ['d_cswap', IDENT], IDENT]],
               ['d_fmt', ['length', IDENT]], ['d_parse', ['h_filter', ['d_cdigit', IDENT], IDENT]], ['d_rhead', ['d_words', IDENT]]]


def string_tasks(n, strlen, seed=7):
    """Synthetic string tasks (inputs: code-point lists up to strlen; outputs of fixed lang-str programs, or random)."""
    import random
    rng = random.Random(seed); out = []
    alph = [97, 98, 99, 65, 66, 32, 32, 49, 50, 55, 0xe9, 0x3b1, 0x4e2d, 9, 0x2003]
    for i in range(n):
        xs = [[rng.choice(alph) for _ in range(rng.randint(1, strlen))] for _ in range(4)]
        p = STR_TARGETS[i % len(STR_TARGETS)]
        try: ys = [cosmos.execute(p, x, {}) for x in xs] if i % 4 else [[rng.randint(0, 99)] for _ in xs]
        except (ValueError, TypeError, KeyError, OverflowError, RecursionError): ys = [[1] for _ in xs]
        out.append({'id': f'str{i}:{dump(p)[:30]}', 'cases': [{'input': x, 'output': y} for x, y in zip(xs, ys)]})
    return out


def main():
    a = sys.argv[1:]
    files = [x for i, x in enumerate(a) if not x.startswith('--') and (i == 0 or not a[i - 1].startswith('--'))]
    ntask = int(a[a.index('--tasks') + 1]) if '--tasks' in a else 40
    cands = int(a[a.index('--cands') + 1]) if '--cands' in a else 3000
    nspeed = int(a[a.index('--speed') + 1]) if '--speed' in a else 20000
    tasks = [t for f in files for t in json.load(open(f))['tasks']][:ntask]
    nstr = int(a[a.index('--strings') + 1]) if '--strings' in a else 0
    strlen = int(a[a.index('--strlen') + 1]) if '--strlen' in a else 40
    bad = 0; found = 0; fb = 0; nc = 0
    import contextlib
    from rei import seqops
    with bench._search_contexts(), (seqops.installed() if nstr else contextlib.nullcontext()):
        if nstr: tasks = string_tasks(nstr, strlen) + tasks          # lang-str operators installed (seqops.rs natively)
        for t in tasks:
            task = {'cases': t['cases']}; xs = [c['input'] for c in t['cases']]
            probs, ne, hit = compare(xs, task, cands, t['id'])
            found += hit; fb += ne.fallback_calls; nc += ne.native_calls
            if probs:
                bad += 1
                if bad <= 5: print('MISMATCH', t['id'], probs)
        print(f'tasks {len(tasks)}, candidates {cands} each: {bad} with any mismatch; solved {found}; '
              f'operator applications native {nc}, Python fallback {fb} ({100 * fb / max(1, nc + fb):.2f} %)')
        # speed on the probe's fixed unsolvable task
        task = bench._probe_task(); xs = [c['input'] for c in task['cases']]
        e, f, tp = py_run(xs, task, nspeed)
        ne = nat_new(xs, e); t0 = time.perf_counter(); ne.slice(nspeed); tn = time.perf_counter() - t0
        same = dump([t['program'] for t in e.trials]) == dump(ne.trial_programs())
        print(f'speed, probe task, {nspeed} candidates: Python accelerated {tp:.3f} s ({nspeed / tp:.0f}/s), '
              f'native {tn:.3f} s ({nspeed / tn:.0f}/s), x{tp / tn:.1f}; trials identical: {same}; arena {ne.arena_size()}')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
