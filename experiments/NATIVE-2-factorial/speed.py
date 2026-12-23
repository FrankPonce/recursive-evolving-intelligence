"""NATIVE-2 measurements of the REI-best enumerators: Python (engine classes) vs native (rei.native_factorial).

    python -I speed.py paired [--n 5000,20000,60000] [--reps 3]     identical-work speed: same candidates, wall per slice
    python -I speed.py reach [--secs 1,3,10]                        equal wall clock: candidates and levels reached
    python -I speed.py memory IMPL CONFIG N                         one search in a fresh process: peak memory

Workload: REI-best's context (language v2 + REI extras + 9 named library entries; macfac-v1's peer context with folds,
numeric, typed row operators and strict-v1), a task no program of the reachable size fits (random outputs), so every
run enumerates to its budget. Configurations: factorial (semantic memory's plain search), factorial-mac (+ 8 memories
as macros), factorial-cost (+ macros and concept-graph costs), typed (decompose-v1's forward share: row pools,
prune=True, S2 v2). Laptop timing (thermal throttling): ratios are paired and indicative only.
"""
import contextlib, ctypes, hashlib, json, random, statistics, subprocess, sys, time, tracemalloc
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'native' / 'harness')]
from rei import engine  # noqa: F401
import rei.native_exec  # noqa: F401
import factorial_equiv as FE
from rei import native_factorial as NF
from rei.solver import language
from exnihilo import construction, reasoning, typed, semantic_memory as SM
from exnihilo.cosmos import dump

XS = [[3, 1, 4, 1, 5], [2, 7, 1, 8, 2, 8], [6, 2], [0, 0, 3], [9, 4, 7, 2]]
TASK = {'cases': [{'input': x, 'output': [997 * (i + 1) + 13 for i in range(len(x) + 3)]} for x in XS]}
CLASSES = {'factorial': (construction.FactorialEnumerator, NF.NativeFactorialEnumerator),
           'typed': (typed.TypedEnumerator, NF.NativeTypedEnumerator)}


def peak_ws():
    """(process peak, current) resident memory in bytes: Windows psapi working set; on Linux, getrusage's ru_maxrss
    (KiB) for the peak and /proc/self/statm resident pages for the current value."""
    if not hasattr(ctypes, 'windll'):
        import os, resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        with open('/proc/self/statm') as f:
            cur = int(f.read().split()[1]) * os.sysconf('SC_PAGE_SIZE')
        return peak, cur

    class PMC(ctypes.Structure):
        _fields_ = [('cb', ctypes.c_ulong), ('PageFaultCount', ctypes.c_ulong), ('PeakWorkingSetSize', ctypes.c_size_t),
                    ('WorkingSetSize', ctypes.c_size_t), ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                    ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]
    c = PMC(); c.cb = ctypes.sizeof(PMC)
    k32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(PMC), ctypes.c_ulong]
    if not psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
        raise OSError('GetProcessMemoryInfo failed')
    return c.PeakWorkingSetSize, c.WorkingSetSize


@contextlib.contextmanager
def context():
    rei = FE.make_rei(); rei._load_memory()
    mems = [p for _, p in SM.memories(rei.g)][:8]
    with language(), rei._named(), reasoning._context('macfac-v1', rei.g):
        for s2 in ('v1', 'v2'):
            typed.S2_VERSION[0] = s2
            w = construction.FactorialEnumerator({'t': {'train': [[1, 2]], 'probe': [[1, 2]]}}); w.run(0.0); typed.row_pools()
        yield rei, FE.configs(random.Random(1), mems)


def one(cls, cfg, trace=False, **budget):
    typed.S2_VERSION[0] = cfg.get('s2', 'v1')
    e = FE.setup(cls, cfg, XS, TASK, None)
    if trace: tracemalloc.start()
    t0 = time.perf_counter(); e.slice(**budget); dt = time.perf_counter() - t0
    if trace: e.py_heap_peak = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
    dig = hashlib.sha256(dump([t['program'] for t in e.trials]).encode()).hexdigest()[:12]
    return dt, e, dig


def paired(a):
    ns = [int(x) for x in (a[a.index('--n') + 1] if '--n' in a else '5000,20000,60000').split(',')]
    reps = int(a[a.index('--reps') + 1]) if '--reps' in a else 3
    out = []
    with context() as (rei, cfgs):
        for name in ('factorial', 'factorial-mac', 'factorial-cost', 'typed'):
            cname, cfg = cfgs[name]
            pyc, nac = CLASSES['typed' if cname == 'typed' else 'factorial']
            for n in ns:
                tp, tn = [], []
                for _ in range(reps):
                    dp, ep, gp = one(pyc, cfg, cands=n)
                    dn, en, gn = one(nac, cfg, cands=n)
                    assert gp == gn and ep.generated == en.generated, ('trials differ', name, n)
                    tp.append(dp); tn.append(dn)
                row = {'config': name, 'cands': n, 'executed': ep.n, 'levels_done': ep.done, 'python_s': round(statistics.median(tp), 3),
                       'native_s': round(statistics.median(tn), 4), 'ratio': round(statistics.median(tp) / statistics.median(tn), 1),
                       'python_cps': round(n / statistics.median(tp)), 'native_cps': round(n / statistics.median(tn)),
                       'native_stats': en.native_stats() | {'levels': None}}
                print(json.dumps(row), flush=True); out.append(row)
    return out


def reach(a):
    secs = [float(x) for x in (a[a.index('--secs') + 1] if '--secs' in a else '1,3,10').split(',')]
    out = []
    with context() as (rei, cfgs):
        for name in ('factorial', 'factorial-mac', 'typed'):
            cname, cfg = cfgs[name]
            pyc, nac = CLASSES['typed' if cname == 'typed' else 'factorial']
            for s in secs:
                for impl, cls in (('python', pyc), ('native', nac)):
                    dt, e, _ = one(cls, cfg, seconds=s)
                    lv = [len(e.levels['t'].get(i, [])) for i in range(max(e.levels['t']) + 1)]
                    row = {'config': name, 'secs': s, 'impl': impl, 'generated': e.generated, 'executed': e.n, 'levels_done': e.done,
                           'current_level': e.cur, 'kept': sum(lv), 'level_sizes': lv, 'wall': round(dt, 3)}
                    print(json.dumps(row), flush=True); out.append(row)
    return out


def memory(a):
    impl, name, n = a[1], a[2], int(a[3])
    with context() as (rei, cfgs):
        cname, cfg = cfgs[name]
        pyc, nac = CLASSES['typed' if cname == 'typed' else 'factorial']
        typed.S2_VERSION[0] = cfg.get('s2', 'v1')
        e = FE.setup(nac if impl == 'native' else pyc, cfg, XS, TASK, None)
        base_peak, base_ws = peak_ws()
        t0 = time.perf_counter(); e.slice(cands=n); dt = time.perf_counter() - t0
        peak, ws = peak_ws()                       # the search's own state, before any Python views of it
        dig = hashlib.sha256(dump([t['program'] for t in e.trials]).encode()).hexdigest()[:12]
        print(json.dumps({'impl': impl, 'config': name, 'cands': n, 'executed': e.n, 'kept': len(e.trials), 'trials_digest': dig,
                          'working_set_mb_before': round(base_ws / 2**20, 1), 'process_peak_mb_after': round(peak / 2**20, 1),
                          'search_peak_mb': round((peak - max(base_ws, 0)) / 2**20, 1) if peak > base_peak else round((peak - base_ws) / 2**20, 1),
                          'wall': round(dt, 2)}), flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    NF.COMPACT = '--compact' in a                 # MEM-NATIVE-1 compact search state on the native side
    {'paired': paired, 'reach': reach, 'memory': memory}[a[0]](a)
