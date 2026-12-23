"""Tests for the CTX-1b runner (run.py). Development material only (S0-S3, tuned-on); never the sealed CTX-1b material.
Prints counts and verdicts only, never task content.

    python -I test_run.py units                    pure logic: streams, shards, wave order, flags, rerun planning, SE
    python -I test_run.py ckpt DEV_IO_DIR          checkpoint round trip across processes (REI, smoke size, 1 s)
    python -I test_run.py check OUT_DIR            checks on a finished (merged) run directory
    python -I test_run.py rerun OUT_DIR            checks after `run.py OUT_DIR --rerun-flagged --extra-flags ...`
"""
import json, math, random, sys
from multiprocessing import get_context
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as R  # noqa: E402

C1 = R.C1


# ----------------------------------------------------------------------------------------------------------- units
def units():
    # streams: pattern, 4 returning sessions, every family A and B once per stream, two orders per set
    st = R.make_streams('IO', R.DEFAULT_SETS)
    assert len(st) == 4 and all(len(v) == 8 for v in st.values())
    for name, ss in st.items():
        bt = R.block_types(ss)
        assert bt.count('returning') == 4 and bt.count('new') == 3 and bt[0] == 'first', (name, bt)
        assert sorted(s['name'] for s in ss) == sorted(f + x for f in {s['identity'] for s in ss} for x in 'AB'), name
        for s in ss: assert s['path'].endswith(f"{s['name']}-io.json")
    fams = {}
    for name, ss in st.items():
        for i, s in enumerate(ss):
            if s['name'].endswith('A'): fams.setdefault(s['identity'], []).append(i)
    assert sorted(fams) == [f'F{i}' for i in range(8)] and all(len(v) == 2 for v in fams.values())
    first_pos = {f: v for f, v in fams.items()}
    print('streams ok; A-session positions per family (two orders):', first_pos)
    dev = R.make_streams('DEV', R.DEV_SETS); assert len(dev) == 2

    # shards: every shard holds every arm equally; disjoint; complete; replicates of a stream on different shards
    for n in (1, 2, 4, 8):
        part = R.shard_partition(st, 2, n); jobs = R.design_jobs(st, 2, list(R.ARMS))
        per = {i: [j for j in jobs if part[(j['stream'], j['rep'])] == i] for i in range(n)}
        assert sum(len(v) for v in per.values()) == len(jobs) == 40
        assert len({j['id'] for v in per.values() for j in v}) == 40
        for i, v in per.items():
            c = R._count(j['arm'] for j in v)
            assert len(set(c.values())) == 1 and set(c) == set(R.ARMS), (n, i, c)
            assert len(v) == 40 // n, (n, i, len(v))
        if n in (2, 4):
            for s_ in st: assert part[(s_, 0)] != part[(s_, 1)], (n, s_)
    print('shards ok (n = 1, 2, 4, 8: equal size, every arm equally, replicate pairs split for n = 2, 4)')

    # wave order: deterministic for a seed, blocks of one unit each containing every arm
    tasks = [{'stream': s_, 'rep': k, 'arm': a} for s_ in st for k in (0, 1) for a in R.ARMS]
    o1 = R.blocked_order(tasks, random.Random(7)); o2 = R.blocked_order(tasks, random.Random(7))
    o3 = R.blocked_order(tasks, random.Random(8))
    assert o1 == o2 and o1 != o3
    for b in range(0, 40, 5):
        blk = o1[b:b + 5]
        assert len({(t['stream'], t['rep']) for t in blk}) == 1 and {t['arm'] for t in blk} == set(R.ARMS)
    print('wave order ok (seeded, blocked by unit, all arms per block)')

    # flags
    def rec(tb, ta, cpw, steal):
        return {'probe_before': {'throughput': tb}, 'probe_after': {'throughput': ta}, 'clock': {'cpu_per_wall': cpw, 'steal': steal}}
    assert R.session_flags(rec(100, 105, 0.99, 0.0), 100) == []
    assert len(R.session_flags(rec(85, 100, 0.99, None), 100)) == 1
    assert len(R.session_flags(rec(100, 100, 0.85, 0.06), 100)) == 2
    assert R.session_flags(rec(100, 100, 0.99, 0.0), None) == []
    print('flags ok')

    # rerun planning: chain from the earliest flagged current session; FRESH only the flagged session
    jobs = [{'id': 'P', 'arm': 'LOCAL+MEM+ACT', 'stream': 's', 'rep': 0}, {'id': 'F', 'arm': 'FRESH', 'stream': 's', 'rep': 0}]
    streams = {'s': [{'name': f'X{i}', 'identity': f'I{i}', 'path': ''} for i in range(8)]}
    recs = [{'key': f'{j}/s{i}.r0', 'job': j, 'si': i, 'run': 0} for j in ('P', 'F') for i in range(8)]
    flags = {r['key']: [] for r in recs}; flags['P/s3.r0'] = ['x']; flags['P/s5.r0'] = ['x']; flags['F/s2.r0'] = ['x']
    cfg = {}
    tasks, starts = R.plan_rerun(cfg, 'D', jobs, streams, recs, flags, 1)
    got = {(t['job'], t['si']): t['restore'] for k in tasks for t in tasks[k]}
    assert sorted(got) == [('F', 2)] + [('P', i) for i in range(3, 8)], sorted(got)
    assert got[('F', 2)] is None and got[('P', 3)]['run'] == 0 and got[('P', 3)]['si'] == 2
    assert all(got[('P', i)]['run'] == 1 and got[('P', i)]['si'] == i - 1 for i in range(4, 8))
    recs2 = recs + [{'key': f'P/s{i}.r1', 'job': 'P', 'si': i, 'run': 1} for i in range(3, 8)] + [{'key': 'F/s2.r1', 'job': 'F', 'si': 2, 'run': 1}]
    v = R.valid_records(recs2)
    assert v[('P', 2)]['run'] == 0 and v[('P', 3)]['run'] == 1 and v[('F', 2)]['run'] == 1 and v[('F', 3)]['run'] == 0
    # a later rerun of the rerun: flagged P/s6.r1 -> restore P/s5.r1
    flags2 = {r['key']: [] for r in recs2}; flags2['P/s6.r1'] = ['x']; flags2['P/s3.r0'] = ['x']   # superseded: ignored
    tasks, _ = R.plan_rerun(cfg, 'D', jobs, streams, recs2, flags2, 2)
    got = {(t['job'], t['si']): t['restore'] for k in tasks for t in tasks[k]}
    assert sorted(got) == [('P', 6), ('P', 7)] and got[('P', 6)]['run'] == 1 and got[('P', 7)]['run'] == 2
    print('rerun planning ok (chain restore before the earliest current flag; FRESH alone; superseded flags ignored)')

    # forced flags bind to a record key, not to whatever record is current later
    keys = R.resolve_extra(recs, [{'job': 'P', 'si': 3}])
    assert keys == ['P/s3.r0']
    fl = R.compute_flags({'calib_thr': 1.0}, [dict(r, probe_before={'throughput': 1.0}, probe_after={'throughput': 1.0},
                                                   clock={'cpu_per_wall': 1.0, 'steal': 0.0}) for r in recs2], keys)
    assert fl['flags']['P/s3.r0'] and not fl['flags']['P/s3.r1']
    print('forced flags ok')

    # block statistics: replicate-noise SE by hand
    ident = {('s', i): f'I{i % 2}' for i in range(4)}
    d = {('s', 0, 1): 2, ('s', 1, 1): 0, ('s', 0, 2): 1, ('s', 1, 2): 1, ('s', 0, 3): -1, ('s', 1, 3): 3}
    b = R.block_stats(d, ident)
    noise = (2.0 + 0.0 + 8.0) / 3                        # sample variances of (2, 0), (1, 1), (-1, 3)
    assert b['sum'] == 6 and b['wins'] == 4 and b['losses'] == 1 and b['ties'] == 1
    assert abs(b['se (replicate noise)'] - round(math.sqrt(noise / 6), 3)) < 1e-9
    assert b['family means'] == {'I0': 1.0, 'I1': 1.0} and b['families positive'] == 2
    assert R._ids({'a': ['x', {'b': 'y'}], 'c': 'z'}) >= {'x', 'y', 'z'}
    print('block statistics ok')
    print('UNITS: all passed')


# ------------------------------------------------------------------------------------------------ checkpoint test
def _decisions(rei, s, cfg):
    """Everything the next session's searches would be given that does not depend on wall time: recall result,
    ranking, activation set and working vocabulary for every task."""
    from rei import context as CX
    from rei.solver import language
    d = C1.load(s['path'], cfg['smoke']); out = []
    with language():
        CX.set_session(rei, s['name'], s['identity'])
        for t in d['tasks']:
            task = {'cases': t['cases']}
            exact, ranked, _ = CX.recall(rei, task)
            out.append([exact and exact['id'], [e['id'] for e in ranked], [e['id'] for e in CX.activation_set(rei, task, ranked)],
                        sorted(CX.working(rei))])
    return out


def _child_a(dev, ck, cfg):
    from rei.solver import warm_process
    warm_process(0.5)
    st = list(R.make_streams(dev, R.DEV_SETS).values())[0]
    rei = R.new_rei('LOCAL+MEM+ACT', cfg)
    R.run_session(rei, st[0], 0, st, cfg, {})
    fp0 = C1.fingerprint(rei)
    R.save_ckpt(rei, ck, {'job': 'test', 'si': 0, 'run': 0, 'fingerprint': fp0})
    # second session (XB, returning: cold start + learning + eval) continued in THIS process
    dec = _decisions(rei, st[3], cfg); trace = []
    rows, _ = R.run_session(rei, st[3], 3, st, cfg, {}, trace=trace)
    return {'fp0': fp0, 'dec': dec, 'trace': trace, 'fp1': C1.fingerprint(rei), 'ws1': rei.witness_stats(), 'rows': rows,
            'store': len(rei.ctx['store'])}


def _child_b(dev, ck, cfg, a):
    from rei import context as CX
    from rei.solver import language, warm_process
    warm_process(0.5)
    st = list(R.make_streams(dev, R.DEV_SETS).values())[0]; s = st[3]
    rei, meta, ok = R.load_ckpt(ck)
    out = {'fingerprint ok (vs saved)': ok, 'fingerprint equal to the original process': C1.fingerprint(rei) == a['fp0']}
    out['decisions equal (recall / ranking / activation / vocabulary, every task)'] = _decisions(rei, s, cfg) == a['dec']
    # replay the original's learning (same programs, same order, same consolidations) on the restored REI
    d = C1.load(s['path'], cfg['smoke'])
    with language():
        CX.set_session(rei, s['name'], s['identity'])
        for L in (0, 1, 2):
            for lv, ti, p, via in a['trace']:
                if lv == L: t = d['tasks'][ti]; rei.learn(t, p, via, f"{s['name']}:{t['id']}")
            rei.consolidate()
    fp = C1.fingerprint(rei)
    out['replayed learning: components equal'] = {k: fp[k] == a['fp1'][k] for k in fp}
    rei.load_witness_stats(a['ws1'])
    out['replayed learning + the original\'s witness statistics: fingerprint equal'] = C1.fingerprint(rei) == a['fp1']
    out['learned tasks replayed'] = len(a['trace']); out['procedural store after session'] = a['store']
    # the same session from the restored state, same tiny budget: rows compared (informational: wall-clock budgets)
    rei2, _, _ = R.load_ckpt(ck)
    rows, _ = R.run_session(rei2, s, 3, st, cfg, {})
    key = lambda r: (r['phase'], r['task'], r['via'], r['fit'], r['hidden_ok'], r['prog'])
    out['rerun from checkpoint: rows identical to the original (informational)'] = [sum(key(x) == key(y) for x, y in zip(rows, a['rows'])), len(rows)]
    return out


def ckpt(dev):
    import tempfile
    cfg = {'secs': 1.0, 'smoke': True, 'r': 4}
    ck = str(Path(tempfile.gettempdir()) / 'ctx1b-ckpt-test' / 'ck.pkl')
    ctx = get_context('spawn')
    with ctx.Pool(1, maxtasksperchild=1) as p: a = p.apply(_child_a, (dev, ck, cfg))
    with ctx.Pool(1, maxtasksperchild=1) as p: b = p.apply(_child_b, (dev, ck, cfg, a))
    print(json.dumps(b, indent=1))
    assert b['fingerprint ok (vs saved)'] and b['fingerprint equal to the original process']
    assert b['decisions equal (recall / ranking / activation / vocabulary, every task)']
    assert b['replayed learning + the original\'s witness statistics: fingerprint equal']
    print('CKPT: passed')


# ------------------------------------------------------------------------------------------------- run directory
def check(out):
    out = Path(out); res = json.loads((out / 'results.json').read_text()); s = res['summary']; ig = s['integrity']
    ok = True

    def need(c, msg):
        nonlocal ok
        print(('ok   ' if c else 'FAIL ') + msg); ok = ok and c
    need(s['completeness']['sessions missing'] == 0, f"complete: {s['completeness']['sessions expected']} sessions expected, "
                                                      f"{s['completeness']['sessions missing']} missing")
    ch = ig['state changed during an exam, by component (current trajectory; must be 0)']
    need(sum(ch.values()) == 0 and ig['state changed during an exam (all runs incl. superseded)'] == 0,
         f"0 state changes in {ig['exam tasks (current trajectory)']} exam tasks: {ch}")
    need(ig['restore fingerprint mismatches (all runs)'] == 0, 'every restore matched its saved fingerprint')
    need(not ig['trajectory inconsistencies (restored state is not the current previous session)'], 'trajectories consistent')
    need(not ig['lockstep violations (a wave started before the previous wave ended)'], 'lockstep: no wave overlapped the previous one')
    need(ig['task errors'] == 0, f"task errors {ig['task errors']}")
    # wave logs: every wave's queue is blocked by unit with all arms in each block
    for d in sorted(out.glob('shard-*-of-*')):
        cfg = json.loads((d / 'config.json').read_text()); arms = set(cfg['arms'])
        waves = [json.loads(x) for x in (d / 'waves.jsonl').read_text().splitlines() if '"wave"' in x]
        blocks_ok = True
        for w in waves:
            if w['run'] != 0 or w['skipped (resumed)']: continue
            order = w['order']; k = len(arms)
            for b in range(0, len(order), k):
                blk = order[b:b + k]
                if {x.split('__')[0] for x in blk} != arms or len({x.split('__', 1)[1].split('/')[0] for x in blk}) != 1: blocks_ok = False
        need(blocks_ok, f'{d.name}: {len(waves)} wave logs, queue blocked by unit with every arm in each block')
        part = R._count(j['arm'] for j in cfg['shard jobs'])
        need(len(set(part.values())) == 1 and set(part) == arms, f'{d.name}: arms balanced in the shard {part}')
        # lockstep cost: busy worker time / (workers x wave wall time), main run only
        recs = [r for r in R.load_records(d) if r['run'] == 0]
        busy = sum(r['t_task_end'] - r['t_task_start'] for r in recs)
        span = sum(w['end'] - w['start'] for w in waves if w['run'] == 0)
        print(f"     {d.name}: worker utilization under lockstep {busy / max(1e-9, cfg['workers'] * span):.0%} "
              f"({cfg['workers']} workers, {len(recs)} sessions, {span:.0f} s of waves); "
              f"session-in-task overhead (restore/new REI, probes, checkpoint) "
              f"{sum((r['t_task_end'] - r['t_task_start']) - r['clock']['wall'] for r in recs) / max(1, busy):.0%}")
    print('flags:', ig['validity flags'])
    print('manipulation ACT vs RAND:', s.get('manipulation: ACT vs RAND activated sets differ (tasks)'))
    print('per arm L1-L3 (mean):', {a: v['total (mean over stream x rep)'] for a, v in s['per arm'].items()})
    print('compute:', {a: {k: v[k] for k in ('sessions', 'task CPU s', 'candidates tried', 'backward operations', 'probe throughput (median)')}
                       for a, v in s['realized computation'].items()})
    print('CHECK:', 'passed' if ok else 'FAILED')
    return ok


def rerun(out):
    """After a forced-flag rerun: both runs kept, chain reruns restored the right states, FRESH reran alone."""
    out = Path(out); d = out / 'shard-0-of-1'
    forced = json.loads((d / 'forced-flags.json').read_text())
    recs = R.load_records(d); valid = R.valid_records(recs); runs = R._count(r['run'] for r in recs)
    print('records per run:', runs, '; forced:', forced)
    ok = True
    for key in forced:
        job, rest = key.split('/'); si = int(rest[1:].split('.')[0]); r0 = int(rest.split('.r')[1].split('.')[0])
        arm = job.split('__')[0]; n = max(x['si'] for x in recs if x['job'] == job) + 1
        later = [valid[(job, k)] for k in range(si, n if arm != 'FRESH' else si + 1)]
        c1 = all(x['run'] > r0 for x in later)
        c2 = all(x['restored_from'] is None for x in later) if arm == 'FRESH' else \
            later[0]['restored_from']['si'] == si - 1 and all(x['restored_from']['run'] == later[0]['run'] for x in later[1:])
        c3 = all((job, k) in valid and valid[(job, k)]['run'] == 0 for k in range(si)) and \
            (arm != 'FRESH' or all(valid[(job, k)]['run'] == 0 for k in range(si + 1, n)))
        c4 = (d / 'sessions' / job / f's{si}.r{r0}.json').exists()
        print(f"{'ok  ' if c1 and c2 and c3 and c4 else 'FAIL'} {key}: reran sessions {[x['si'] for x in later]}, "
              f"restored from {later[0]['restored_from'] and (later[0]['restored_from']['si'], later[0]['restored_from']['run'])}, "
              f"earlier sessions untouched {c3}, original kept {c4}")
        ok = ok and c1 and c2 and c3 and c4
    ok = check(out) and ok
    print('RERUN:', 'passed' if ok else 'FAILED')


if __name__ == '__main__':
    a = sys.argv[1:]
    {'units': lambda: units(), 'ckpt': lambda: ckpt(a[1]), 'check': lambda: check(a[1]), 'rerun': lambda: rerun(a[1])}[a[0]]()
