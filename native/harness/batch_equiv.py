"""PARALLEL-C differential test and throughput: the native Search with batched evaluation (rei.native_factorial
PARALLEL_BATCH > 0) against the same search without it, and the candidates per second of both.

    python -I batch_equiv.py [--limits legacy-256|seq-8192] [--tasks 40] [--cands 3000] [--seed 0] [--batches 32,128,512]
                             [--threads 1,4,8] [--python] [--speed N] [--speed-threads 1,2,4,8] [--compact] [--seqlen N]

Material and configurations: factorial_equiv.py's (curriculum visible examples and synthetic tasks; REI-best's context,
strict and plain, named and private library entries; factorial, macros, costs, contextual prior with abstractions,
complete, typed, typed-v1, complete-typed). Variants per task: a plain slice; work mode (meter counters, with native
kernel executions on every other task); an allowance that runs out inside the search; resumed slices of 257 candidates
and a virtual-seconds slice (even tasks); Enumerator.run after a slice, stopped by an allowance (exercises run_batch).
Each variant runs once without batching and once per (batch size, threads) pair; everything factorial_equiv compares
(found, generated, executed, done, cur, every trial, every level, fine kinds, traces, COUNTS deltas, the meter's counters,
the exception) plus the native counters (operator calls native / Python fallback, visits) must be identical. --python
also compares the unbatched native run with the Python reference (factorial_equiv's check).

--speed N: candidates per second on the deepest synthetic tasks (unsolvable targets), N candidates per slice, without
batching and with batching (largest batch size) on each --speed-threads count; same results checked again.
"""
import contextlib, random, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import factorial_equiv as FE                                   # noqa: E402  (applies the Python backend and --limits)
from factorial_equiv import NF, W, typed, construction, reasoning, SM, language, _ctx, dump  # noqa: E402


def native_counters(e):
    ne = getattr(e, '_ne', None)
    if ne is None: return None
    return {'native_calls': ne.native_calls, 'fallback_calls': ne.fallback_calls, 'visits_total': ne.visits_total, 'n_trials': ne.n_trials()}


def run_variant(cls, cfg, task, g, cands, kw, batch, threads):
    NF.PARALLEL_BATCH, NF.PARALLEL_THREADS = batch, threads
    try:
        if kw.get('run'):
            return run_mode(cls, cfg, task, g, kw['limit_frac'])
        if kw.get('toggle'):
            if batch:
                return toggle_mode(cls, cfg, task, g, cands, threads)
            kw = {k: v for k, v in kw.items() if k != 'toggle'}
        snap, e = FE.run_one(cls, cfg, task, g, cands, **kw)
        snap['native'] = native_counters(e)
        snap['par'] = e._ne.par_stats() if getattr(e, '_ne', None) is not None else None
        return snap, e
    finally:
        NF.PARALLEL_BATCH, NF.PARALLEL_THREADS = 0, 0


def toggle_mode(cls, cfg, task, g, cands, threads):
    """resumed slices of 257 candidates in work mode with batching switched on and off between slices (mid-search mode
    changes keep the generator position and the meter exact); compared with unbatched slices of 257"""
    xs = FE._inputs(task)
    tc0 = dict(typed.COUNTS); sc0 = dict(FE.strict.COUNTS)
    m = W.Meter(); exc = None
    with W.work_mode(m), NF._patched(NF._FACTORIAL + NF._TYPED):
        e = FE.setup(cls, cfg, xs, task, g)
        try:
            k = j = 0
            while k < cands:
                s = min(257, cands - k); e.slice(cands=s); k += s; j += 1
                if getattr(e, '_ne', None) is not None:
                    e._ne.set_parallel(NF.AUTO_BATCH, max(2, threads)) if j % 2 else e._ne.set_parallel(0, 1)
        except W.WorkExhausted as x:
            exc = ('WorkExhausted', x.args)
        except FE.ERRS as x:
            exc = (type(x).__name__, str(x)[:60])
        snap = FE.snapshot(e, True)
    snap['exc'] = exc
    snap['typed.COUNTS'] = {k: typed.COUNTS[k] - tc0.get(k, 0) for k in typed.COUNTS}
    snap['strict.COUNTS'] = {k: FE.strict.COUNTS[k] - sc0.get(k, 0) for k in FE.strict.COUNTS}
    snap['meter'] = dict(m.c); snap['native'] = native_counters(e)
    snap['par'] = e._ne.par_stats() if getattr(e, '_ne', None) is not None else None
    return snap, e


def run_mode(cls, cfg, task, g, limit_frac):
    """a slice of 200 candidates, then Enumerator.run until an allowance runs out (run_batch's batches of 64)"""
    xs = FE._inputs(task)
    tc0 = dict(typed.COUNTS); sc0 = dict(FE.strict.COUNTS)
    m = W.Meter(); exc = None
    with W.work_mode(m), NF._patched(NF._FACTORIAL + NF._TYPED):
        e = FE.setup(cls, cfg, xs, task, g)
        try:
            e.slice(cands=200)
            if e.found is None:
                m.limit = m.units() + round(limit_frac * W.SCALE)
                e.run(1e9, max_level=12, start=1)
        except W.WorkExhausted as x:
            exc = ('WorkExhausted', x.args)
        except FE.ERRS as x:
            exc = (type(x).__name__, str(x)[:60])
        finally:
            m.limit = None
        snap = FE.snapshot(e, True)
    snap['exc'] = exc
    snap['typed.COUNTS'] = {k: typed.COUNTS[k] - tc0.get(k, 0) for k in typed.COUNTS}
    snap['strict.COUNTS'] = {k: FE.strict.COUNTS[k] - sc0.get(k, 0) for k in FE.strict.COUNTS}
    snap['meter'] = dict(m.c); snap['native'] = native_counters(e)
    snap['par'] = e._ne.par_stats() if getattr(e, '_ne', None) is not None else None
    return snap, e


def main():
    a = sys.argv[1:]
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    ntask, cands, seed = int(opt('--tasks', 40)), int(opt('--cands', 3000)), int(opt('--seed', 0))
    batches = [x if x == 'auto' else int(x) for x in opt('--batches', '32,128,512').split(',')]   # 'auto': adaptive
    threads = [int(x) for x in opt('--threads', '1,4,8').split(',')]
    speed = int(opt('--speed', 0))
    speed_threads = [int(x) for x in opt('--speed-threads', '1,2,4,8').split(',')]
    if '--compact' in a: NF.COMPACT = True
    FE.SEQ[0] = int(opt('--seqlen', 1))                        # synthetic list inputs N times longer
    NF.LAZY_LEVELS = True
    rng = random.Random(seed)
    tasks = FE.curriculum_tasks() + FE.synthetic_tasks(rng, ntask)
    rng.shuffle(tasks); tasks = tasks[:ntask]
    rei = FE.make_rei(); rei._load_memory()
    mems = [p for _, p in SM.memories(rei.g)][:8]
    pairs = [(b, t) for b in batches for t in threads]
    print(f'{len(tasks)} tasks, {cands} candidates, batch x threads {pairs}, compact {NF.COMPACT}', flush=True)
    runs = bad = pybad = 0; par = [0] * 5; totals = {}
    speed_rows = []
    with language():
        for strict_mode in ('strict', 'plain'):
            for libmode in ('named', 'private'):
                with (FE.private_lib(rei) if libmode == 'private' else contextlib.nullcontext()), rei._named():
                    peer_ctx = reasoning._context('macfac-v1', rei.g) if strict_mode == 'strict' else _ctx(rei.g.state['substrate'])
                    with peer_ctx:
                        st = contextlib.ExitStack()
                        if strict_mode == 'plain': st.enter_context(typed.installed())
                        with st:
                            cfgs = FE.configs(random.Random(seed + 1), mems)
                            for s2 in ('v1', 'v2'):
                                typed.S2_VERSION[0] = s2
                                w = construction.FactorialEnumerator({'t': {'train': [[1, 2]], 'probe': [[1, 2]]}}); w.run(0.0); typed.row_pools()
                            for ti, task in enumerate(tasks):
                                for name, (cname, cfg) in cfgs.items():
                                    if libmode == 'private' and ti % 3: continue
                                    typed.S2_VERSION[0] = cfg.get('s2', 'v1')
                                    pyc, nac = FE.CLASSES[cname]
                                    variants = [('base', dict(meter_mode=False)), ('work', dict(meter_mode=True)),
                                                ('exhaust', dict(meter_mode=True, limit_frac=rng.choice([0.002, 0.01, 0.05, 0.2]))),
                                                ('run', dict(run=True, limit_frac=rng.choice([0.01, 0.05, 0.2])))]
                                    if ti % 2 == 0:
                                        variants.append(('slices', dict(meter_mode=True, slices=257)))
                                        variants.append(('seconds', dict(meter_mode=True, seconds=rng.choice([0.01, 0.05]))))
                                    else:
                                        variants.append(('toggle', dict(meter_mode=True, slices=257, toggle=True)))
                                    for vname, kw in variants:
                                        W.NATIVE_EXEC = bool(ti % 2) and bool(kw.get('meter_mode') or kw.get('run'))
                                        key = f'{strict_mode}/{libmode}/{name}/{vname}'
                                        tot = totals.setdefault(key, [0, 0])
                                        s0, e0 = run_variant(nac, cfg, task, rei.g, cands, kw, 0, 0)
                                        if '--python' in a and not kw.get('run') and vname != 'seconds':
                                            sp, _ = FE.run_one(pyc, cfg, task, rei.g, cands, **{k: v for k, v in kw.items() if k != 'toggle'})
                                            d = FE.diff(sp, {k: v for k, v in s0.items() if k not in ('native', 'par')})
                                            if d:
                                                pybad += 1
                                                if pybad <= 5: print('PYTHON MISMATCH', key, task['id'], d[:3], flush=True)
                                        base = {k: v for k, v in s0.items() if k != 'par'}
                                        for b, t in pairs:
                                            if vname == 'seconds':
                                                continue          # a real-clock slice: its candidate count depends on speed
                                            s1, e1 = run_variant(nac, cfg, task, rei.g, cands, kw, b, t)
                                            runs += 1; tot[0] += 1
                                            if s1['par']: par = [x + y for x, y in zip(par, s1['par'])]
                                            d = FE.diff(base, {k: v for k, v in s1.items() if k != 'par'})
                                            if d:
                                                bad += 1; tot[1] += 1
                                                if bad <= 12:
                                                    print('MISMATCH', key, task['id'], f'batch {b} threads {t}', flush=True)
                                                    for x in d[:6]: print('   ', x)
    W.NATIVE_EXEC = False
    print('\nconfiguration: batched runs, mismatching')
    for k, (n, b) in sorted(totals.items()):
        if n: print(f'  {k:44s} {n:5d} {b:4d}')
    print(f'batches {par[0]}, evaluated ahead {par[1]}, committed {par[2]}, discarded {par[3]}, inputs evaluated at commit {par[4]}')
    print(f'TOTAL batched runs {runs}, mismatching {bad}' + (f'; native vs Python mismatching {pybad}' if '--python' in a else ''))
    if speed:
        speed_test(rei, mems, speed, max([b for b in batches if b != 'auto'] or [256]), speed_threads, seed)


def speed_test(rei, mems, n, batch, tlist, seed):
    """candidates per second without and with batching on deep searches (unsolvable synthetic targets)"""
    rng = random.Random(seed + 7)
    tasks = [t for t in FE.synthetic_tasks(rng, 40) if t['id'].endswith(':random')][:6] or FE.synthetic_tasks(rng, 6)
    cfgs = FE.configs(random.Random(seed + 1), mems)
    rows = {}; bad = 0
    with language(), rei._named(), reasoning._context('macfac-v1', rei.g):
        for name in ('factorial', 'contextual', 'typed'):
            cname, cfg = cfgs[name]
            typed.S2_VERSION[0] = cfg.get('s2', 'v1')
            nac = FE.CLASSES[cname][1]
            for task in tasks:
                ref = None
                # off and adaptive first, interleaved in alternating order (two rounds; a batched run's idle pool threads
                # must not slow the run after it), then the forced batched runs; 'off' rates come from the first part
                order = [(0, 0)] + [(-t, 'auto') for t in tlist]
                plan = order + order[::-1] + [(t, batch) for t in tlist]
                for t, b in plan:
                    s, e = run_variant(nac, cfg, task, rei.g, n, dict(meter_mode=False), b, abs(t))
                    dt = e._py.spent                      # real time inside the search's slices (construction excluded; no meter, so the real clock)
                    r = rows.setdefault((name, t), [0, 0.0]); r[0] += s['generated']; r[1] += dt
                    s = {k: v for k, v in s.items() if k != 'par'}
                    if ref is None: ref = s
                    elif FE.diff(ref, s): bad += 1
    el = [sum(NF.elements(c['input']) for c in t['cases']) / len(t['cases']) for t in tasks]
    print(f'\nspeed: {len(tasks)} deep tasks x factorial / contextual / typed, {n} candidates per search, batch {batch}; '
          f'elements per input {min(el):.1f}-{max(el):.1f} (adaptive threshold {NF.PARALLEL_MIN_ELEMENTS:g})')
    for name in ('factorial', 'contextual', 'typed'):
        off = rows[(name, 0)][0] / rows[(name, 0)][1]
        parts = [f'off {off:,.0f}/s']
        for t in tlist:
            on = rows[(name, t)][0] / rows[(name, t)][1]
            parts.append(f'{t} thr {on:,.0f}/s (x{on / off:.2f})')
        print(f'  {name:12s} ' + ', '.join(parts))
    tot_off = sum(v[0] for k, v in rows.items() if k[1] == 0) / sum(v[1] for k, v in rows.items() if k[1] == 0)
    for t in tlist:
        tot_on = sum(v[0] for k, v in rows.items() if k[1] == t) / sum(v[1] for k, v in rows.items() if k[1] == t)
        print(f'SPEED threads {t}: {tot_on:,.0f} candidates/s vs {tot_off:,.0f} off (x{tot_on / tot_off:.2f})')
    for t in tlist:
        tot_on = sum(v[0] for k, v in rows.items() if k[1] == -t) / sum(v[1] for k, v in rows.items() if k[1] == -t)
        print(f'SPEED-AUTO threads {t}: {tot_on:,.0f} candidates/s vs {tot_off:,.0f} off (x{tot_on / tot_off:.3f})')
    print(f'speed runs mismatching: {bad}')


if __name__ == '__main__':
    main()
