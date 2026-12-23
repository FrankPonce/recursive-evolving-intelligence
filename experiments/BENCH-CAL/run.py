"""BENCH-CAL: calibrate worker concurrency and CPU affinity on one machine; then check REI's run-to-run stability at the
chosen configuration. See PLAN.md. Development material only (the CTX-1 stream, tuned-on); no fresh material.

    python -I run.py OUT.json --stream S0A:S0=PATH,S1A:S1=PATH [--smoke] [--config-secs 20] [--secs 10]

Phase 1 (calibration): for every (workers, affinity) configuration, in randomized order and in two rounds, all workers
start together (barrier) and run the fixed probes (rei.bench.probe: exactly N enumerated candidates; exec_probe: K
reference executions) for --config-secs. Per probe: wall, CPU, steal, checksum (identical work everywhere).
Phase 2 (decision, frozen in PLAN.md): the largest worker count whose per-worker enumeration throughput is >= 90 % of the
single-worker baseline, CV <= 5 %, CPU/wall >= 0.95, and no fast/slow split (top vs bottom quartile gap <= 15 %), using
'physical' affinity (or 'none' if the machine exposes no topology).
Phase 3 (stability): at the chosen configuration, that many concurrent LOCAL lifelong REIs (CARRY-1's arm E, its
run_session unchanged) each run S0A then S1A at --secs per task, with a probe before and after every session.
"""
import json, random, statistics as S, sys, time
from multiprocessing import get_context
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'CARRY-1-carryover'))

N_ENUM, N_EXEC = 20000, 40000
CRIT = {'ratio': 0.90, 'cv': 0.05, 'cpu_per_wall': 0.95, 'quartile_gap': 0.15}


def opt(a, name, default):
    return a[a.index(name) + 1] if name in a else default


# ---------------------------------------------------------------- phase 1
def cal_worker(args):
    idx, cpus, secs, barrier, q, n_enum, n_exec = args
    from rei import engine  # noqa: F401
    from rei import bench
    got = bench.pin(cpus)
    bench.probe(2000); bench.exec_probe(2000)                      # warm-up, untimed
    barrier.wait()
    t0, out = time.perf_counter(), []
    while time.perf_counter() - t0 < secs:
        out.append(bench.probe(n_enum)); out.append(bench.exec_probe(n_exec))
    q.put({'worker': idx, 'cpus': got, 'probes': out})


def run_config(n, mode, topo, secs, n_enum, n_exec):
    from rei import bench
    ctx = get_context('spawn'); barrier = ctx.Barrier(n); q = ctx.Queue()
    plan = bench.plan_affinity(n, mode, topo)
    ps = [ctx.Process(target=cal_worker, args=((i, plan[i], secs, barrier, q, n_enum, n_exec),)) for i in range(n)]
    t0 = time.time()
    for p in ps: p.start()
    res = [q.get() for _ in ps]
    for p in ps: p.join()
    return {'workers': n, 'mode': mode, 'started': t0, 'results': sorted(res, key=lambda r: r['worker'])}


def configs(topo, smoke):
    L = topo['logical_cpus']; P = topo['physical_cores']
    counts = [1, 2] if smoke else [n for n in (1, 2, 4, 6, 8, 10, 12, 14, 16) if n <= L]
    out = []
    for n in counts:
        out.append((n, 'none'))
        if P and topo['affinity_supported']:
            if n <= P: out.append((n, 'physical'))
            if 2 <= n <= L: out.append((n, 'siblings'))
    return out


# ---------------------------------------------------------------- phase 2
def stats(cfg):
    enum = [p for r in cfg['results'] for p in r['probes'] if p['kind'] == 'enum']
    per_worker = [S.median([p['throughput'] for p in r['probes'] if p['kind'] == 'enum']) for r in cfg['results']]
    thr = [p['throughput'] for p in enum]
    q = sorted(per_worker); k = max(1, len(q) // 4)
    steal = [p['steal'] for p in enum if p['steal'] is not None]
    return {'workers': cfg['workers'], 'mode': cfg['mode'], 'probes': len(enum),
            'median_throughput': S.median(thr), 'cv': (S.pstdev(thr) / S.mean(thr)) if len(thr) > 1 else 0.0,
            'cpu_per_wall': S.median([p['cpu_per_wall'] for p in enum if p['cpu_per_wall'] is not None]),
            'quartile_gap': (S.mean(q[-k:]) - S.mean(q[:k])) / S.mean(q[-k:]) if len(q) >= 2 else 0.0,
            'per_worker_median': per_worker, 'steal_median': S.median(steal) if steal else None,
            'checksums': sorted({p['checksum'] for p in enum})}


def decide(all_stats, topo):
    mode = 'physical' if any(s['mode'] == 'physical' for s in all_stats) else 'none'
    base = [s['median_throughput'] for s in all_stats if s['workers'] == 1 and s['mode'] == mode]
    if not base:
        return {'mode': mode, 'chosen': None, 'reason': 'no single-worker baseline'}
    b = S.median(base); table = []
    by = {}
    for s in all_stats:
        if s['mode'] == mode: by.setdefault(s['workers'], []).append(s)
    for n in sorted(by):
        xs = by[n]                                                    # both rounds
        row = {'workers': n, 'ratio': min(x['median_throughput'] for x in xs) / b, 'cv': max(x['cv'] for x in xs),
               'cpu_per_wall': min(x['cpu_per_wall'] for x in xs), 'quartile_gap': max(x['quartile_gap'] for x in xs)}
        row['passes'] = (row['ratio'] >= CRIT['ratio'] and row['cv'] <= CRIT['cv'] and
                         row['cpu_per_wall'] >= CRIT['cpu_per_wall'] and row['quartile_gap'] <= CRIT['quartile_gap'])
        table.append(row)
    ok = [r['workers'] for r in table if r['passes']]
    return {'mode': mode, 'baseline': b, 'criteria': CRIT, 'table': table, 'chosen': max(ok) if ok else None}


# ---------------------------------------------------------------- phase 3
def stab_job(a):
    idx, cpus, stream, cfg = a
    from rei import engine  # noqa: F401
    from rei import bench
    from rei.solver import warm_process
    import run as R                                                   # CARRY-1's runner, unchanged
    got = bench.pin(cpus)
    warm_process(1.0); bench.probe(2000); n = cfg['n_enum']                      # same probe size as calibration
    rei = R.new_rei(); rows, sessions = [], []
    for si, s in enumerate(stream):
        before = bench.probe(n); clk = bench.Clock()
        r, c = R.run_session(rei, s, si, stream, cfg, {'arm': 'E', 'rep': idx})
        t = clk.stop(); after = bench.probe(n)
        rows += r; sessions.append({'session': s['name'], 'probe_before': before, 'probe_after': after, 'clock': t,
                                    'checks': c})
    return {'rep': idx, 'cpus': got, 'rows': rows, 'sessions': sessions}


def stability(n, mode, topo, stream, cfg):
    from rei import bench
    plan = bench.plan_affinity(n, mode, topo)
    with get_context('spawn').Pool(n, maxtasksperchild=1) as pool:
        return pool.map(stab_job, [(i, plan[i], stream, cfg) for i in range(n)])


def main():
    a = sys.argv[1:]; out = Path(a[0]); out.parent.mkdir(parents=True, exist_ok=True)
    smoke = '--smoke' in a
    csecs = float(opt(a, '--config-secs', 3 if smoke else 20)); secs = float(opt(a, '--secs', 1 if smoke else 10))
    n_enum, n_exec = (3000, 6000) if smoke else (N_ENUM, N_EXEC)
    stream = []
    for item in opt(a, '--stream', '').split(','):
        if item:
            name, rest = item.split(':', 1); ident, path = rest.split('=', 1)
            stream.append({'name': name, 'identity': ident, 'path': path})
    from rei import engine  # noqa: F401
    from rei import bench
    T0 = time.time(); topo = bench.topology()
    res = {'record': bench.run_record(phase='BENCH-CAL', smoke=smoke, config_secs=csecs, secs=secs, n_enum=n_enum,
                                      n_exec=n_exec), 'calibration': [], 'stats': []}
    print(json.dumps({k: topo[k] for k in ('cpu_model', 'logical_cpus', 'physical_cores', 'hypervisor', 'affinity_supported')}), flush=True)
    cl = configs(topo, smoke)
    for rnd in (0, 1):
        order = cl[:]; random.Random(1000 + rnd).shuffle(order)
        for n, mode in order:
            c = run_config(n, mode, topo, csecs, n_enum, n_exec); c['round'] = rnd
            st = stats(c); st['round'] = rnd
            res['calibration'].append(c); res['stats'].append(st)
            print(f"round {rnd} {n:>2} {mode:<9} thr {st['median_throughput']:8.0f} cv {st['cv']:.3f} "
                  f"cpu/wall {st['cpu_per_wall']:.2f} gap {st['quartile_gap']:.3f} steal {st['steal_median']}", flush=True)
            out.write_text(json.dumps(res))
    res['decision'] = dec = decide(res['stats'], topo)
    print('decision', json.dumps({k: v for k, v in dec.items() if k != 'table'}), flush=True)
    for r in dec.get('table', []): print('  ', r, flush=True)
    n = dec['chosen'] or (2 if smoke else 4)
    if stream:
        cfg = {'secs': secs, 'smoke': smoke, 'n_enum': n_enum}
        res['stability'] = {'workers': n, 'mode': dec['mode'], 'chosen_by_rule': dec['chosen'] is not None,
                            'jobs': stability(n, dec['mode'], topo, stream, cfg)}
    res['total s'] = time.time() - T0
    out.write_text(json.dumps(res))
    print('done', round(res['total s']), 's', flush=True)


if __name__ == '__main__':
    main()
