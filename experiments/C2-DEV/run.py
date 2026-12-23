"""C2-DEV (interim, development only): NATIVE-2 vs NATIVE-3 at STRICT MATCHED WALL-CLOCK allowances, optionally under a
matched memory ceiling. Tuned-on development material; not a capability claim (the C1 repeat on fresh sealed material
comes after the remaining major ports).

    python -I run.py OUT.json --data DIR --sessions NAME:ID,... [--secs 10] [--reps 2] [--arms native2,native3]
                     [--mem-mb N[,N...]] [--smoke] [--cpu MODEL]

Arms (C1's protocol: a LOCAL lifelong CTX REI over the stream, CARRY-1's run_session with strict per-task exams; real
wall clock governs, the work meter only counts):
  native2   the backend Gate 0 froze: native bidir enumerator + native execution + concept memo + native REI-best search
            + extended kernel
  native3   native2 + NATIVE-3 (native fit scan) + MEM-NATIVE-1 (lazy level views, compact search state)
  python    optional reference arm
Each replicate runs in its own process pinned to its own physical core; all replicates run concurrently.
--mem-mb N[,N...]: address-space ceilings (Linux RLIMIT_AS), each applied to its own set of jobs, both arms alike. Python raises MemoryError at the
ceiling (REI's stages catch it); a native allocation failure aborts the process, which is recorded as a crashed job.
Records per job: rows (session, phase, task, level, via, fit, hidden_ok, wall), per-session library and exam state
changes, realized work counters, throughput (generated candidates per wall second), peak RSS and RSS after each
session, and the native-path assertions (native searches by variant, Python fallbacks of every native component, native
fit scans): an arm that silently fell back to Python fails the assertion.
Summary: L1-L3 hidden-valid solves per session, cold starts, controls, wrong generalizations (fits the visible cases,
fails the hidden ones), library entries (acquired concepts) and their later reuse (entries called by later solutions).
"""
import json, os, sys, time
from multiprocessing import get_context
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments' / 'CARRY-1-carryover')]


def rss_mb():
    """(current RSS, process peak RSS) in MB."""
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
        cur = int(open('/proc/self/statm').read().split()[1]) * os.sysconf('SC_PAGE_SIZE') / 2 ** 20
        return round(cur, 1), round(peak, 1)
    except Exception:
        import ctypes
        class PMC(ctypes.Structure):
            _fields_ = [('cb', ctypes.c_ulong), ('PageFaultCount', ctypes.c_ulong), ('PeakWorkingSetSize', ctypes.c_size_t),
                        ('WorkingSetSize', ctypes.c_size_t)] + [(f'f{i}', ctypes.c_size_t) for i in range(6)]
        c = PMC(); c.cb = ctypes.sizeof(PMC); k32 = ctypes.windll.kernel32; k32.GetCurrentProcess.restype = ctypes.c_void_p
        ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(PMC), ctypes.c_ulong]
        ctypes.windll.psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb)
        return round(c.WorkingSetSize / 2 ** 20, 1), round(c.PeakWorkingSetSize / 2 ** 20, 1)


def configure(arm):
    from rei import engine  # noqa: F401
    import rei.native_exec as nx  # noqa: F401  (clean-state capture before any language())
    from rei import solver, work as W
    from rei.native_enum import NativeEnumerator
    if arm in ('native2', 'native3'):
        solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True; W.MEMO_CONCEPTS = True
        solver.REIBEST_NATIVE = True; nx.EXTENDED_HIGHER = True
    if arm == 'native3':
        from rei import native_factorial as NF
        from rei import deduce
        solver.NATIVE_FITSCAN = True; NF.LAZY_LEVELS = True; NF.COMPACT = True; NF.NATIVE_REACH = True; deduce.NATIVE = True
        from rei import native_backward; native_backward.enable()


def native_paths(arm):
    from rei import native_factorial as NF, native_fitscan as NFS
    out = {'native searches': dict(NF.NATIVE_SEARCHES), 'native search fallbacks': dict(NF.FALLBACKS),
           'native fit scans': dict(NFS.SCANS), 'fit scan fallbacks': dict(NFS.FALLBACKS), 'bidir native runs': BIDIR_RUNS[0]}
    ok = True
    if arm in ('native2', 'native3'):
        ok &= sum(out['native searches'].values()) > 0 and not out['native search fallbacks'] and out['bidir native runs'] > 0
    if arm == 'native3':
        ok &= out['native fit scans'].get('native', 0) > 0 and not out['fit scan fallbacks']
    out['ok'] = bool(ok)
    return out


BIDIR_RUNS = [0]


def job(a):
    arm, rep, mem, cpus, sessions, cfg = a
    if mem:
        try:
            import resource
            lim = int(mem) * 2 ** 20; resource.setrlimit(resource.RLIMIT_AS, (lim, lim))
        except Exception as e:  # noqa: BLE001
            return {'arm': arm, 'rep': rep, 'mem_mb': mem, 'error': f'memory ceiling unavailable: {e}'}
    configure(arm)
    from rei import bench, solver
    import rei.work as W
    from rei.native_enum import NativeEnumerator
    import run as R
    real_run = NativeEnumerator.run

    def counted(self, *x, **k):
        BIDIR_RUNS[0] += 1; return real_run(self, *x, **k)
    NativeEnumerator.run = counted
    if cfg.get('cpu'): bench.require_cpu(cfg['cpu'])
    got = bench.pin(cpus)
    solver.warm_process(1.0)
    rei = R.new_rei(); rows = []; per = []; m = W.Meter()
    t0 = time.perf_counter()
    for si, s in enumerate(sessions):
        with W.work_mode(m, virtual=False):
            r, c = R.run_session(rei, s, si, sessions, {'secs': cfg['secs'], 'smoke': cfg['smoke']}, {'arm': arm, 'rep': rep})
        rows += r
        per.append({'session': s['name'], 'library': [json.dumps(e) for e in rei.library], 'exam_changes': c.get('changed during exam', {}),
                    'rss_mb': rss_mb()[0], 'uses': dict(rei.uses)})
    wall = time.perf_counter() - t0
    return {'arm': arm, 'rep': rep, 'mem_mb': mem, 'cpus': got, 'rows': rows, 'per_session': per, 'wall': wall, 'work': m.snapshot(),
            'throughput_generated_per_s': round(m.c['generated'] / wall), 'peak_rss_mb': rss_mb()[1],
            'native_paths': native_paths(arm)}


def main():
    a = sys.argv[1:]; out = Path(a[0]); out.parent.mkdir(parents=True, exist_ok=True)
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    cfg = {'secs': float(opt('--secs', 10)), 'smoke': '--smoke' in a, 'cpu': opt('--cpu', None)}
    mems = [int(x) for x in opt('--mem-mb', '').split(',') if x] or [None]
    sessions = [dict(zip(('name', 'identity'), x.split(':'))) for x in opt('--sessions', 'S0A:S0,S1A:S1,S2A:S2,S0B:S0').split(',')]
    for s in sessions: s['path'] = f"{opt('--data', 'data')}/{s['name']}-io.json"
    arms = opt('--arms', 'native2,native3').split(','); reps = int(opt('--reps', 2))
    from rei import engine  # noqa: F401
    from rei import bench
    topo = bench.topology()
    jobs = [(arm, r, mem) for mem in mems for r in range(reps) for arm in arms]
    plan = bench.plan_affinity(len(jobs), 'physical', topo) if topo.get('cpus') and topo['affinity_supported'] else [None] * len(jobs)
    t0 = time.time()
    with get_context('spawn').Pool(len(jobs), maxtasksperchild=1) as pool:
        asyncs = [pool.apply_async(job, ((arm, rp, mem, plan[i], sessions, cfg),)) for i, (arm, rp, mem) in enumerate(jobs)]
        res = []
        for (arm, rp, mem), x in zip(jobs, asyncs):
            try: res.append(x.get())
            except Exception as e:  # noqa: BLE001  (a native allocation failure under a ceiling kills the worker)
                res.append({'arm': arm, 'rep': rp, 'mem_mb': mem, 'error': f'job crashed: {type(e).__name__}: {e}'})
    out.write_text(json.dumps({'record': bench.run_record(phase='C2-DEV', cfg=dict(cfg, mem_mb=mems)), 'sessions': sessions, 'jobs': res, 'total s': time.time() - t0}))
    for mem in mems:
        print(f'--- memory ceiling: {mem or "none"} MB')
        summarize([j for j in res if j.get('mem_mb') == mem], sessions, arms)


def summarize(res, sessions, arms):
    names = [s['name'] for s in sessions]
    def l13(rows, s, phases=('learn', 'eval')): return sum(r['hidden_ok'] for r in rows if r['session'] == s and r['phase'] in phases and r['level'] in (1, 2, 3))
    def wrong(rows): return sum(r['fit'] and not r['hidden_ok'] for r in rows)
    for arm in arms:
        J = [j for j in res if j['arm'] == arm and 'rows' in j]
        for j in [j for j in res if j['arm'] == arm and 'rows' not in j]: print(arm, 'JOB FAILED', j.get('error'))
        if not J: continue
        later_reuse = [sum(1 for v in j['per_session'][-1]['uses'].values() if v) for j in J]
        print(arm, 'L1-L3 per session', [[l13(j['rows'], s) for s in names] for j in J],
              'cold', [sum(l13(j['rows'], s, ('cold',)) for s in names) for j in J],
              'controls', [sum(r['hidden_ok'] for r in j['rows'] if r['level'] == 'control') for j in J],
              'wrong generalizations', [wrong(j['rows']) for j in J],
              'library', [len(j['per_session'][-1]['library']) for j in J], 'entries reused', later_reuse,
              'throughput /s', [j['throughput_generated_per_s'] for j in J], 'peak RSS MB', [j['peak_rss_mb'] for j in J],
              'wall', [round(j['wall']) for j in J], 'native paths ok', [j['native_paths']['ok'] for j in J])
    print('C2-DEV native-path assertion:', 'PASSED' if all(j.get('native_paths', {}).get('ok', False) for j in res if j['arm'] != 'python') else 'FAILED')


if __name__ == '__main__':
    main()
