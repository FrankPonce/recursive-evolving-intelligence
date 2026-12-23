"""PULSAR benchmark suite: a fixed, reproducible workload for the Genesis/Cosmos engine (2026-12-02).

Workloads (each runs in its own fresh process, so peak memory is per workload):
  enum      plain typed bottom-up enumeration with observational equivalence (search.Enumerator) on CA2 generated tasks
            (examples/ca2_diag.generate, seeds 1-3, first 4 related + 4 unrelated per seed = 24 tasks), substrate
            A3 + higher-order (h_map, h_filter) as in examples/ob1_engine.py / ab1_headroom.py. Every task runs to a
            FIXED number of executed candidates (not wall-clock), so behaviour sets are comparable across engines.
  genesis   a deterministic Genesis cycle: wake (enumerate each CA2 training task to a fixed candidate budget) ->
            abstraction (knowledge.compress) -> grammar fit (knowledge.fit_grammar) -> second wake with the library.
            Genesis.learn itself uses wall-clock budgets (nondeterministic); this is the same pipeline with a count budget.
  cosmos    Cosmos portfolio mode (cosmos.step, mode 'portfolio') for a fixed number of trials; includes `sleep`
            (59 % of portfolio runtime in RESULTS BC). Correctness = digest(state).
  rs1       RS1 v2 world runs (examples/rs1_v2.run_arm) for several arms on fixed worlds and steps.

Reported per workload: wall seconds, executed candidates and candidates per second (enum/genesis), time to first
valid solution (enum), peak working set (Windows) or max RSS (POSIX), and a fingerprint (sha256 over every behaviour
set / solution / state) that must equal the reference engine's.

  python examples/pulsar_bench.py run OUT.json [--workloads enum,genesis,cosmos,rs1] [--opt fast_outputs,...] [--scale 1]
  python examples/pulsar_bench.py one WORKLOAD [--opt ...] [--scale 1] [--profile OUT.prof]
  python examples/pulsar_bench.py time OUT.json WORKLOAD --arms ref,child_outputs,child_outputs+fast_dump [--reps 3]
"""
import cProfile
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))

WORKLOADS = ('enum', 'genesis', 'cosmos', 'rs1')


def peak_memory_mb():
    """Peak working set of THIS process (Windows: GetProcessMemoryInfo; POSIX: ru_maxrss)."""
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t),
                        ('WorkingSetSize', ctypes.c_size_t), ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
                        ('QuotaPagedPoolUsage', ctypes.c_size_t), ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                        ('QuotaNonPagedPoolUsage', ctypes.c_size_t), ('PagefileUsage', ctypes.c_size_t),
                        ('PeakPagefileUsage', ctypes.c_size_t)]
        c = PMC(); c.cb = ctypes.sizeof(PMC)
        k32 = ctypes.WinDLL('kernel32', use_last_error=True); psapi = ctypes.WinDLL('psapi', use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
        psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb)
        return round(c.PeakWorkingSetSize / 2 ** 20, 1)
    import resource
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)


def sha(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


# --------------------------------------------------------------------------------------------- enumeration
class Cap(Exception):
    pass


def _counting(base):
    """Enumerator subclass that counts executed candidates, records the first solution, and stops at a fixed count."""
    class Counting(base):
        def setup(self, ys, cap):
            from exnihilo.cosmos import dump
            self.ykey = dump(ys); self.cap = cap; self.first = None; self.t_first = None; self.n_first = None
            self.t0 = time.perf_counter()

        def _observe(self, r, q, lvl, key):
            if self.first is None and key == self.ykey:
                self.first = q; self.t_first = time.perf_counter() - self.t0; self.n_first = self.n
            if self.n >= self.cap: raise Cap()
    return Counting


POOL_CAP = 1500


CACHE = [False]  # --cache: content-addressed cache of deterministic inputs (task generation, count-built pools)


def generate(seed, K, n):
    """ca2_diag.generate, optionally from the content-addressed cache. Generated task DATA (including hidden cases) may be
    cached; hidden-case CHECKS (ca2_diag.fits on task['hidden']) are always re-run by the caller."""
    import ca2_diag
    if not CACHE[0]: return ca2_diag.generate(seed, K, n)
    from exnihilo import pulsar
    return tuple(pulsar.cached('ca2_generate', [seed, K, n], lambda: list(ca2_diag.generate(seed, K, n))))


def deterministic_pools(cap=POOL_CAP):
    if not CACHE[0]: return _deterministic_pools(cap)
    from exnihilo import search, cosmos, pulsar
    key = (tuple(sorted(cosmos.HIGHER)), tuple(sorted(cosmos.OPS))); t0 = time.perf_counter()

    def build():
        _deterministic_pools(cap)
        return [[list(k), [[q, l] for q, l in v]] for k, v in sorted(search._POOLS[key].items())]
    enc = pulsar.cached('element_pool', [cap], build)
    pools = {tuple(k): [(q, l) for q, l in v] for k, v in enc}
    for k2 in (key, key + (('count', cap),)): search._POOLS[k2] = pools; search.POOL_COST[k2] = time.perf_counter() - t0


def _deterministic_pools(cap=POOL_CAP):
    """Count-built pool (exnihilo.search.make_pools_count, the 'reference'/'accelerated' profile pool), installed under
    the legacy key too, so every enumerator in this process uses it whatever profile is active."""
    from exnihilo import search, cosmos, pulsar
    t0 = time.perf_counter(); pools = search.make_pools_count(cap)
    legacy = (tuple(sorted(cosmos.HIGHER)), tuple(sorted(cosmos.OPS)))
    for key in (legacy, legacy + (('count', cap),)): search._POOLS[key] = pools; search.POOL_COST[key] = time.perf_counter() - t0


def progress(tag, i, n, t0, extra=''):
    """Live progress on stderr (the runner does not capture stderr, so it streams)."""
    el = time.perf_counter() - t0
    print(f'[{tag}] {i}/{n} {el:.0f}s elapsed ~{el / max(i, 1) * (n - i):.0f}s left {extra}', file=sys.stderr, flush=True)


def enum_tasks(scale=1.0):
    tasks = []
    for sd in (1, 2, 3):
        _, train, related, unrelated = generate(sd, 8, 40)
        tasks += [dict(t, id=f's{sd}:{t["id"]}') for t in related[:4] + unrelated[:4]]
    return tasks, int(20000 * scale)


def run_enum(opts, scale):
    from exnihilo import search, pulsar
    from exnihilo.cosmos import dump, digest
    from exnihilo.domains import installed
    from exnihilo.substrates import A3, HIGHER_OPS, higher_installed
    import ca2_diag
    pulsar.configure(opts); st = {}; t_all = time.perf_counter()
    tasks, cap = enum_tasks(scale); st['generate'] = time.perf_counter() - t_all
    Counting = _counting(search.Enumerator)
    rows = []; fp = []; n_all = 0; t_enum = 0.0; cpu = 0.0; t_val = 0.0
    with installed(A3), higher_installed(HIGHER_OPS):
        t1 = time.perf_counter(); deterministic_pools(); st['pool'] = time.perf_counter() - t1
        for ti, task in enumerate(tasks):
            xs = []; seen = set()
            for c in task['cases']:
                if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input'])
            ys = [next(c['output'] for c in task['cases'] if dump(c['input']) == dump(x)) for x in xs]
            e = Counting({'t': {'train': xs, 'probe': xs}}); e.run(0.0)  # installs the (deterministic, prebuilt) pool
            e.setup(ys, cap); t0 = time.perf_counter(); c0 = time.process_time()
            try: e.run(1e9, max_level=12)
            except Cap: pass
            dt = time.perf_counter() - t0; t_enum += dt; n_all += e.n; cpu += time.process_time() - c0
            behaviours = sorted(e.seen['t']); t1 = time.perf_counter()
            valid = e.first is not None and ca2_diag.fits(e.first, task['hidden'])  # hidden check: always re-run
            t_val += time.perf_counter() - t1; progress('enum', ti + 1, len(tasks), t_all, f'{e.n / dt:.0f} cands/s')
            rows.append({'task': task['id'], 'executed': e.n, 'seconds': round(dt, 3), 'cands_per_s': round(e.n / dt),
                         'first_solution_n': e.n_first, 'first_solution_s': None if e.t_first is None else round(e.t_first, 3),
                         'first_valid': valid, 'behaviours': len(behaviours)})
            fp.append([task['id'], e.n, digest(behaviours), e.first, e.n_first,
                       [t['signature'] for t in e.trials], [dump(t['program']) for t in e.trials]])
    pools = sorted(dump([[list(k), v] for k, v in sorted(p.items())]) for p in search._POOLS.values())
    pool_cost = round(sum(search.POOL_COST.values()), 2)
    return {'workload': 'enum', 'tasks': len(tasks), 'cap': cap, 'executed': n_all, 'enum_seconds': round(t_enum, 2), 'cpu_seconds': round(cpu, 2),
            'cands_per_s': round(n_all / t_enum), 'solved': sum(r['first_solution_n'] is not None for r in rows),
            'valid': sum(r['first_valid'] for r in rows),
            'first_solution_s_total': round(sum(r['first_solution_s'] or 0 for r in rows), 3),
            'pool_digest': sha(pools)[:16], 'pool_seconds': pool_cost, 'wall': round(time.perf_counter() - t_all, 2),
            'stages': {k: round(v, 3) for k, v in dict(st, enumerate=t_enum, validate=t_val).items()}, 'fingerprint': sha(fp), 'rows': rows}


# --------------------------------------------------------------------------------------------- Genesis cycle
def run_genesis(opts, scale):
    from exnihilo import search, knowledge, pulsar
    from exnihilo.cosmos import dump, execute
    from exnihilo.domains import installed
    from exnihilo.substrates import A3, HIGHER_OPS, higher_installed
    import ca2_diag
    pulsar.configure(opts); t_all = time.perf_counter(); st = {}
    _, train, _, _ = generate(1, 8, 40); st['generate'] = time.perf_counter() - t_all
    train = train[:16]; cap = int(4000 * scale); Counting = _counting(search.Enumerator)
    n_all = 0; t_wake = 0.0; t_sleep = 0.0; report = []; cpu = 0.0; t_sel = 0.0
    solved = {}; library = []; op_cost = {}
    with installed(A3), higher_installed(HIGHER_OPS):
        t1 = time.perf_counter(); deterministic_pools(); st['pool'] = time.perf_counter() - t1
        for rnd in range(2):
            macros = [('list', b, c) for b, c in library]; new = 0
            for task in train:
                if task['id'] in solved: continue
                xs = []; seen = set()
                for c in task['cases']:
                    if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input'])
                ys = [execute(task['reference'], x, {}) for x in xs]
                e = Counting({'t': {'train': xs, 'probe': xs}}, macros); e.op_cost = dict(op_cost); e.run(0.0)
                e.setup(ys, cap); t0 = time.perf_counter(); c0 = time.process_time()
                try: e.run(1e9, max_level=12)
                except Cap: pass
                t_wake += time.perf_counter() - t0; n_all += e.n; cpu += time.process_time() - c0; t1 = time.perf_counter()
                prog = next((t['program'] for t in e.trials if ca2_diag.fits(t['program'], task['cases'])), None)
                t_sel += time.perf_counter() - t1; progress(f'genesis r{rnd}', train.index(task) + 1, len(train), t_all)
                if prog is not None: solved[task['id']] = prog; new += 1
            t0 = time.perf_counter()
            sols = [solved[k] for k in sorted(solved)]
            bodies = knowledge.compress(sols, 8); op_cost, costs = knowledge.fit_grammar(sols, bodies)
            library = list(zip(bodies, costs)); t_sleep += time.perf_counter() - t0
            report.append({'round': rnd, 'new_solved': new, 'solved': len(solved), 'library': len(bodies)})
    fp = [sorted((k, dump(v)) for k, v in solved.items()), [dump(b) for b, _ in library], sorted(op_cost.items())]
    return {'workload': 'genesis', 'tasks': len(train), 'cap': cap, 'executed': n_all, 'wake_seconds': round(t_wake, 2), 'cpu_seconds': round(cpu, 2),
            'sleep_seconds': round(t_sleep, 3), 'cands_per_s': round(n_all / max(t_wake, 1e-9)), 'rounds': report,
            'wall': round(time.perf_counter() - t_all, 2),
            'stages': {k: round(v, 3) for k, v in dict(st, wake=t_wake, select=t_sel, abstraction=t_sleep).items()}, 'fingerprint': sha(fp)}


# --------------------------------------------------------------------------------------------- Cosmos portfolio
def run_cosmos(opts, scale):
    from exnihilo import cosmos, pulsar
    pulsar.configure(opts)
    trials = int(1500 * scale); s = cosmos.new_state(42, cosmos.initial_cases()); s['mode'] = 'portfolio'
    t0 = time.perf_counter(); c0 = time.process_time()
    for _ in range(trials): cosmos.step(s, mode='portfolio')
    dt = time.perf_counter() - t0; cpu = time.process_time() - c0
    return {'workload': 'cosmos', 'trials': trials, 'seconds': round(dt, 2), 'cpu_seconds': round(cpu, 2), 'trials_per_s': round(trials / dt, 1),
            'library': len(s['lib']), 'wall': round(dt, 2), 'fingerprint': cosmos.digest(s)}


# --------------------------------------------------------------------------------------------- RS1 worlds
def run_rs1(opts, scale):
    from exnihilo import pulsar
    import rs1_v2
    pulsar.configure(opts); rs1_v2._ACTS_ON[0] = pulsar.on('rs1_actions')
    steps = int(20000 * scale); rows = []; t0 = time.perf_counter(); c0 = time.process_time()
    for v in ('clean', 'entangled', 'complementary'):
        for wi in range(2):
            w = rs1_v2.make_world(1000 + wi, v)
            for arm in ('random', 'bfs', 'obs', 'learn+m'):
                got, secs, size = rs1_v2.run_arm(w, arm, steps, seed=wi * 100)
                rows.append([v, wi, arm, sorted(got.items()), size, secs])
    dt = time.perf_counter() - t0; cpu = time.process_time() - c0
    return {'workload': 'rs1', 'runs': len(rows), 'steps': steps, 'seconds': round(dt, 2), 'cpu_seconds': round(cpu, 2),
            'steps_per_s': round(len(rows) * steps / dt), 'wall': round(dt, 2), 'fingerprint': sha([r[:5] for r in rows])}


def run_capability(opts, scale):
    """Fixed-compute capability: the same 24 CA2 tasks, each with an equal WALL budget (20 s x scale). A faster engine
    explores more, so behaviour sets legitimately differ: the endpoint is solved / valid on hidden cases (the hidden
    check is always re-run, never cached). Fingerprint = None (not expected to match)."""
    from exnihilo import search, pulsar
    from exnihilo.cosmos import dump
    from exnihilo.domains import installed
    from exnihilo.substrates import A3, HIGHER_OPS, higher_installed
    import ca2_diag
    pulsar.configure(opts); tasks, _ = enum_tasks(scale); secs = 20.0 * scale; t_all = time.perf_counter(); rows = []
    Counting = _counting(search.Enumerator)
    with installed(A3), higher_installed(HIGHER_OPS):
        deterministic_pools()
        for ti, task in enumerate(tasks):
            xs, ys, seen = [], [], set()
            for c in task['cases']:
                if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
            e = Counting({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.setup(ys, 10 ** 12)
            e.run(secs, max_level=12)
            valid = e.first is not None and ca2_diag.fits(e.first, task['hidden'])
            rows.append({'task': task['id'], 'executed': e.n, 'solved': e.first is not None, 'valid': valid})
            progress('capability', ti + 1, len(tasks), t_all)
    return {'workload': 'capability', 'tasks': len(tasks), 'seconds_per_task': secs, 'executed': sum(r['executed'] for r in rows),
            'solved': sum(r['solved'] for r in rows), 'valid': sum(r['valid'] for r in rows), 'wall': round(time.perf_counter() - t_all, 2),
            'fingerprint': None, 'rows': rows}


RUN = {'enum': run_enum, 'genesis': run_genesis, 'cosmos': run_cosmos, 'rs1': run_rs1, 'capability': run_capability}
TIERS = {'smoke': {'scale': 0.05, 'reps': 1}, 'dev': {'scale': 0.25, 'reps': 3}, 'confirm': {'scale': 1.0, 'reps': 5}}


def one(name, opts, scale, profile=None, cache=False):
    CACHE[0] = cache
    if profile:
        pr = cProfile.Profile(); pr.enable(); res = RUN[name](opts, scale); pr.disable(); pr.dump_stats(profile)
    else: res = RUN[name](opts, scale)
    res['peak_mb'] = peak_memory_mb(); res['opts'] = sorted(opts)
    from exnihilo import pulsar
    res['stamp'] = pulsar.stamp(seed=None, budget={'scale': scale}, workload=name)
    if cache:
        from exnihilo import pulsar
        res['cache'] = dict(pulsar.CACHE_STATS)
    return res


def _sub(name, opts, scale, cache=False):
    """One workload in a fresh process. stdout carries the RESULT line; stderr (progress) streams to the console."""
    cmd = [sys.executable, str(Path(__file__).resolve()), 'one', name, '--scale', str(scale)] + (['--opt', ','.join(opts)] if opts else []) + (['--cache'] if cache else [])
    p = subprocess.run(cmd, stdout=subprocess.PIPE, text=True, env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    line = next((x for x in p.stdout.splitlines() if x.startswith('RESULT ')), None)
    if line is None: raise SystemExit(f'{name} {opts} failed (exit {p.returncode}):\n{p.stdout}')
    return json.loads(line[7:])


def load_percent():
    """Machine-wide CPU load at a moment (Windows only; other runs may share the machine)."""
    if os.name != 'nt': return None
    try:
        out = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_Processor).LoadPercentage'],
                             capture_output=True, text=True, timeout=30).stdout.split()
        return int(out[0]) if out else None
    except Exception: return None


def _checkpoint(path):
    """Completed units of a run (jsonl next to OUT): resuming skips them."""
    ck = Path(str(path) + '.ckpt.jsonl'); done = {}
    if ck.exists():
        for line in ck.read_text(encoding='utf-8').splitlines():
            r = json.loads(line); done[r['_unit']] = r
    return ck, done


def _record(ck, unit, r):
    with open(ck, 'a', encoding='utf-8') as fh: fh.write(json.dumps(dict(r, _unit=unit)) + '\n')


TIME_KEY = {'enum': 'enum_seconds', 'genesis': 'wake_seconds', 'cosmos': 'seconds', 'rs1': 'seconds'}


def timing(out, name, arms, reps, scale, resume=False, cache=False):
    """Interleaved A/B timing inside one runner (arm order rotates every repetition; one process at a time), so machine
    load drifts hit every arm alike. Fails if any arm's fingerprint differs from the reference arm's. Every finished run
    is checkpointed; --resume continues an interrupted runner without repeating finished runs."""
    runs = {a: [] for a in arms}; loads = []; ck, done = _checkpoint(out)
    if not resume: ck.unlink(missing_ok=True); done = {}
    for rep in range(reps):
        order = arms[rep % len(arms):] + arms[:rep % len(arms)]
        for a in order:
            unit = f'{name}|{a}|{rep}|{scale}'
            if unit in done: r = done[unit]
            else:
                loads.append(load_percent()); r = _sub(name, [o for o in a.split('+') if o and o != 'ref'], scale, cache); _record(ck, unit, r)
            runs[a].append(r)
            print(json.dumps({'arm': a, 'rep': rep, 'seconds': r[TIME_KEY[name]], 'cpu': r.get('cpu_seconds'), 'peak_mb': r['peak_mb'], 'fp': r['fingerprint'][:16]}), flush=True)
    ref = arms[0]; fp = runs[ref][0]['fingerprint']; summ = {}
    for a in arms:
        secs = sorted(r[TIME_KEY[name]] for r in runs[a]); med = secs[len(secs) // 2]
        cpus = sorted(r.get('cpu_seconds', 0) for r in runs[a]); ref_cpu = sorted(r.get('cpu_seconds', 0) for r in runs[ref])
        summ[a] = {'median_seconds': med, 'all_seconds': secs, 'median_cpu_seconds': cpus[len(cpus) // 2], 'all_cpu_seconds': cpus,
                   'cpu_speedup_vs_ref': round(ref_cpu[len(ref_cpu) // 2] / max(cpus[len(cpus) // 2], 1e-9), 2),
                   'peak_mb': max(r['peak_mb'] for r in runs[a]),
                   'identical': all(r['fingerprint'] == fp for r in runs[a]),
                   'speedup_vs_ref': round(sorted(r[TIME_KEY[name]] for r in runs[ref])[reps // 2] / med, 2)}
    res = {'workload': name, 'scale': scale, 'reps': reps, 'arms': arms, 'summary': summ, 'machine_load_percent': loads,
           'python': sys.version, 'runs': runs}
    Path(out).write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(summ, indent=1))
    if not all(v['identical'] for v in summ.values()): raise SystemExit('FINGERPRINT MISMATCH')


def run_all(out, names, opts, scale, workers=1, resume=False, cache=False):
    """Independent workloads, optionally in parallel processes (fingerprints are unaffected; wall-clock comparisons
    across concurrently running workloads are not valid, use `time` for those). Checkpointed per workload."""
    from concurrent.futures import ThreadPoolExecutor
    ck, done = _checkpoint(out)
    if not resume: ck.unlink(missing_ok=True); done = {}
    todo = [n for n in names if f'{n}|{",".join(opts)}|{scale}' not in done]
    print(json.dumps({'workloads': names, 'already_done': len(names) - len(todo), 'workers': workers}), file=sys.stderr, flush=True)

    def go(n):
        r = _sub(n, opts, scale, cache); _record(ck, f'{n}|{",".join(opts)}|{scale}', r)
        print(json.dumps({k: v for k, v in r.items() if k != 'rows'}), flush=True); return r
    with ThreadPoolExecutor(max(1, workers)) as ex: list(ex.map(go, todo))
    _, done = _checkpoint(out)
    results = [done[f'{n}|{",".join(opts)}|{scale}'] for n in names]
    out.write_text(json.dumps({'opts': opts, 'scale': scale, 'workers': workers, 'python': sys.version, 'results': results}, indent=1), encoding='utf-8')


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    opts = [o for o in opt('--opt', '').split(',') if o]; tier = opt('--tier', None)
    scale = float(opt('--scale', TIERS[tier]['scale'] if tier else 1)); cache = '--cache' in argv; resume = '--resume' in argv
    if argv[1] == 'one':
        res = one(argv[2], opts, scale, opt('--profile', None), cache); print('RESULT ' + json.dumps(res)); return
    if argv[1] == 'time':  # time OUT.json WORKLOAD --arms ref,child_outputs,child_outputs+fast_dump [--reps 3] [--tier dev]
        reps = int(opt('--reps', TIERS[tier]['reps'] if tier else 3))
        return timing(argv[2], argv[3], opt('--arms', 'ref').split(','), reps, scale, resume, cache)
    run_all(Path(argv[2]), opt('--workloads', ','.join(WORKLOADS)).split(','), opts, scale, int(opt('--workers', 1)), resume, cache)


if __name__ == '__main__':
    main(sys.argv)
