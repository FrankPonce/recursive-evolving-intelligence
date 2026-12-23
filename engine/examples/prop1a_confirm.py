"""PROP-1A confirmation runner (protocol: PREREG_PROP1A.md, frozen before any confirmation result).

  python examples/prop1a_confirm.py hashes                 print the sha256 of every pinned file (import closure + archive)
  python examples/prop1a_confirm.py run OUT_DIR [--workers 12]
  python examples/prop1a_confirm.py analyze OUT_DIR
  python examples/prop1a_confirm.py smoke OUT_DIR          tiny dev-family run (family 1, 4 tasks) to test the machinery

Everything that decides behaviour is imported from the development code (prop1_witness.py --v3 = corrected generic
engine prop1_parity.Gen1Counted, W20R schedule, accelerated profile) and pinned by hash; `run` refuses to start if any
pinned file differs from PREREG_PROP1A.md.
"""
import ctypes
import hashlib
import json
import random
import statistics
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path
if '--v3' not in sys.argv: sys.argv.append('--v3')  # the corrected v3 stack (set before importing prop1_witness)
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import prop1_parity  # noqa: E402,F401  (engine; pinned)
import prop1_witness as P1  # noqa: E402
import pulsar_ob1 as PO  # noqa: E402

PROTOCOL = ROOT / 'PREREG_PROP1A.md'
ARCHIVE = ROOT / 'results/prop1-v2-2026-12-02/witnesses.json'
FAMILIES = tuple(range(54, 64))
SECONDS = 10.0
SHUFFLE_SEED = 54
N_SENTINELS = 48
SENTINEL_SECONDS = 2.0
COMPROMISE_INRUN = 0.75   # in-run sentinel median < 75 % of the pre-run concurrent calibration median
COMPROMISE_POST = 0.85    # post-run single-process probe < 85 % of the pre-run probe
MAX_PRE_LOAD = 30         # % CPU load before start; above it the run does not start (no result has been seen)
REFERENCE_SINGLE = 57000  # single-process sentinel throughput measured on this machine on 2026-12-02 (idle, AC power)
MIN_PRE_SINGLE = 0.85     # pre-run single-process probe below 85 % of the reference: the run does not start
CALIB_TASKS = 10          # calibration burst: the real arm mix on dev family 1 (10 tasks x arms) with interleaved sentinels


def pinned_files():
    fs = {str(ARCHIVE.relative_to(ROOT)).replace('\\', '/')}
    for m in list(sys.modules.values()):
        f = getattr(m, '__file__', None)
        if not f: continue
        p = Path(f).resolve()
        try: rel = p.relative_to(ROOT)
        except ValueError: continue
        if rel.parts[0] in ('exnihilo', 'examples') and p.suffix == '.py': fs.add(str(rel).replace('\\', '/'))
    return sorted(fs)


def sha(path): return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def verify_pins():
    text = PROTOCOL.read_text(encoding='utf-8'); bad = []
    for f in pinned_files():
        h = sha(f)
        if f'`{f}`' not in text or h not in text: bad.append(f'{f} {h}')
    return bad


# ------------------------------------------------------------------------------------------------ machine diagnostics
class _PMC(ctypes.Structure):
    _fields_ = [('cb', ctypes.c_ulong), ('PageFaultCount', ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in (
        'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
        'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]


def peak_mb():
    try:
        k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p
        c = _PMC(); c.cb = ctypes.sizeof(c)
        ok = ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.byref(c), c.cb)
        return round(c.PeakWorkingSetSize / 2 ** 20, 1) if ok else None
    except Exception: return None


def cpu_load():
    try:
        out = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average'],
                             capture_output=True, text=True, timeout=60).stdout.strip()
        return float(out)
    except Exception: return None


_PROBE = {}


def probe_tasks():
    if 't' not in _PROBE:
        _, _, rel, unr = ca2_diag.generate(1, 8, 40); _PROBE['t'] = (rel + unr)[:6]  # dev family 1: no confirmation data
    return _PROBE['t']


def sentinel(i):
    """Forward-search throughput (candidates executed in SENTINEL_SECONDS) on a fixed dev task: a load gauge that does not
    depend on any confirmation outcome."""
    pulsar.profile('accelerated'); t = probe_tasks()[i % 6]
    with installed(A3), higher_installed(HIGHER_OPS):
        xs, ys, seen = [], [], set()
        for c in t['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        e = PO.make_engine(True, xs, ys); e.aim(ys, 'plain'); r = e.go(seconds=SENTINEL_SECONDS)
    return r['executed']


def machine(tag):
    load = cpu_load(); sentinel(0); sentinel(1)  # warm-up (clock ramp, caches), not recorded
    return {'tag': tag, 'time': time.strftime('%Y-%m-%d %H:%M:%S'), 'cpu_load_percent': load,
            'single_process_probe': [sentinel(i) for i in range(6)]}


def with_sentinels(jobs, n, phase):
    step = max(1, len(jobs) // n); jobs = list(jobs)
    for k in range(min(n, len(jobs)) - 1, -1, -1): jobs.insert(k * step, ('SENTINEL', k, phase))
    return jobs


# ------------------------------------------------------------------------------------------------ jobs
def work(a):
    if a[0] == 'SENTINEL':
        t0 = time.perf_counter(); n = sentinel(a[1])
        return {'arm': 'SENTINEL', 'index': a[1], 'phase': a[2], 'executed': n, 'wall': round(time.perf_counter() - t0, 3), 'time': time.time()}
    assert P1.V3, 'v3 stack not active'
    c0 = time.process_time(); w0 = time.perf_counter()
    r = P1.job(a)
    r.update(cpu=round(time.process_time() - c0, 3), wall=round(time.perf_counter() - w0, 3), peak_mb=peak_mb(), time=time.time())
    return r


def tasks(families, n=40):
    ts = []
    for sd in families:
        _, _, rel, unr = ca2_diag.generate(sd, 8, n); ts += [dict(t, id=f's{sd}:{t["id"]}', family=sd) for t in rel + unr]
    return ts


def run(out_dir, workers, families=FAMILIES, check=True, limit=None):
    d = Path(out_dir); d.mkdir(parents=True, exist_ok=True)
    if check:
        bad = verify_pins()
        if bad: raise SystemExit('pinned files differ from PREREG_PROP1A.md:\n' + '\n'.join(bad))
    meta = json.loads(ARCHIVE.read_text(encoding='utf-8'))
    ts = tasks(families)
    if limit: ts = ts[:limit]
    extra = meta['discovery_cpu'] / len(ts)
    pre = machine('pre')
    (d / 'pre.json').write_text(json.dumps(pre, indent=1), encoding='utf-8')
    if check and pre['cpu_load_percent'] is not None and pre['cpu_load_percent'] > MAX_PRE_LOAD:
        raise SystemExit(f'pre-run CPU load {pre["cpu_load_percent"]}% > {MAX_PRE_LOAD}%: not started')
    if check and statistics.median(pre['single_process_probe']) < MIN_PRE_SINGLE * REFERENCE_SINGLE:
        raise SystemExit(f'pre-run single-process throughput {statistics.median(pre["single_process_probe"])} < {MIN_PRE_SINGLE} x {REFERENCE_SINGLE}: not started')
    # calibration burst: real arm mix on DEV family 1 (no confirmation data), same worker count, interleaved sentinels
    cjobs = [(a, t, SECONDS, str(ARCHIVE.parent), extra) for a in P1.ARMS for t in tasks((1,))[:CALIB_TASKS]]
    random.Random(1).shuffle(cjobs); cjobs = with_sentinels(cjobs, max(12, workers), 'calibration')
    with Pool(workers) as p: calib = [r['executed'] for r in p.imap_unordered(work, cjobs, chunksize=1) if r['arm'] == 'SENTINEL']
    jobs = [(a, t, SECONDS, str(ARCHIVE.parent), extra) for a in P1.ARMS for t in ts]
    random.Random(SHUFFLE_SEED).shuffle(jobs); jobs = with_sentinels(jobs, N_SENTINELS, 'in-run')
    info = {'protocol': str(PROTOCOL.name), 'families': list(families), 'tasks': len(ts), 'arms': list(P1.ARMS), 'workers': workers,
            'seconds': SECONDS, 'shuffle_seed': SHUFFLE_SEED, 'extra_seconds_B+': extra, 'discovery_cpu': meta['discovery_cpu'],
            'pins': {f: sha(f) for f in pinned_files()}, 'stamp': pulsar.stamp(budget={'wall_seconds': SECONDS}), 'pre': pre,
            'calibration': calib, 'started': time.strftime('%Y-%m-%d %H:%M:%S')}
    (d / 'run_info.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
    t0 = time.perf_counter(); n = 0
    with open(d / 'rows.jsonl', 'w', encoding='utf-8') as fh, Pool(workers) as p:
        for r in p.imap_unordered(work, jobs, chunksize=1):
            fh.write(json.dumps(r) + '\n'); fh.flush(); n += 1
            if n % max(1, len(jobs) // 20) == 0: print(f'[{n}/{len(jobs)}] {time.perf_counter() - t0:.0f}s', flush=True)
    info['post'] = machine('post'); info['finished'] = time.strftime('%Y-%m-%d %H:%M:%S'); info['wall_total'] = round(time.perf_counter() - t0, 1)
    (d / 'run_info.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
    return analyze(out_dir)


# ------------------------------------------------------------------------------------------------ analysis (fixed in the protocol)
def boot_ci(xs, n=10000, seed=0):
    rng = random.Random(seed); k = len(xs)
    ms = sorted(sum(rng.choice(xs) for _ in range(k)) / k for _ in range(n))
    return [round(ms[int(0.025 * n)], 2), round(ms[int(0.975 * n) - 1], 2)]


def n_ops(q):
    if not isinstance(q, list) or q == ['input']: return 0
    return 1 + sum(n_ops(c) for c in q[1:] if isinstance(c, list))


def analyze(out_dir):
    d = Path(out_dir); info = json.loads((d / 'run_info.json').read_text(encoding='utf-8'))
    rows = [json.loads(l) for l in (d / 'rows.jsonl').read_text(encoding='utf-8').splitlines()]
    sent = [r['executed'] for r in rows if r['arm'] == 'SENTINEL']; R = [r for r in rows if r['arm'] != 'SENTINEL']
    fams = info['families']; arms = info['arms']
    cal = statistics.median(info['calibration']); inrun = statistics.median(sent) if sent else None
    pre1 = statistics.median(info['pre']['single_process_probe']); post1 = statistics.median(info['post']['single_process_probe']) if 'post' in info else None
    comp = {'calibration_median': cal, 'in_run_median': inrun, 'in_run_ratio': round(inrun / cal, 3) if inrun else None,
            'pre_single_median': pre1, 'post_single_median': post1, 'post_ratio': round(post1 / pre1, 3) if post1 else None,
            'in_run_min': min(sent) if sent else None, 'pre_load': info['pre']['cpu_load_percent'], 'post_load': info.get('post', {}).get('cpu_load_percent')}
    comp['compromised'] = bool((comp['in_run_ratio'] is not None and comp['in_run_ratio'] < COMPROMISE_INRUN) or (comp['post_ratio'] is not None and comp['post_ratio'] < COMPROMISE_POST))
    by = {}
    for r in R: by.setdefault(r['task'], {})[r['arm']] = r
    S = {}
    for a in arms:
        A = [r for r in R if r['arm'] == a]
        S[a] = {'valid': sum(r['valid'] for r in A), 'per_family': [sum(r['valid'] for r in A if r['family'] == f) for f in fams],
                'visible_only': sum(r['solved'] and not r['valid'] for r in A), 'backward_returned': sum(r['how'] == 'backward' for r in A),
                'backward_valid': sum(r['how'] == 'backward' and r['valid'] for r in A),
                'censored_mean_time_to_valid': round(sum(r['time'] if r['valid'] else SECONDS for r in A) / max(1, len(A)), 3),
                'cpu_total': round(sum(r['cpu'] for r in A), 1), 'wall_total': round(sum(r['wall'] for r in A), 1),
                'peak_mb_max': max((r['peak_mb'] or 0) for r in A) if A else None,
                'backward_valid_operator_hist': {}}
        for r in A:
            if r['how'] == 'backward' and r['valid'] and r.get('program'):
                k = n_ops(r['program']); S[a]['backward_valid_operator_hist'][k] = S[a]['backward_valid_operator_hist'].get(k, 0) + 1
    def contrast(x, y):
        diff = [p - q for p, q in zip(S[x]['per_family'], S[y]['per_family'])]
        both = [v for v in by.values() if x in v and y in v]
        return {'per_family': diff, 'mean': round(sum(diff) / len(diff), 2), 'ci95': boot_ci(diff),
                'families_better': sum(t > 0 for t in diff), 'gained': sum(v[x]['valid'] and not v[y]['valid'] for v in both),
                'lost': sum(v[y]['valid'] and not v[x]['valid'] for v in both)}
    C = {k: contrast(*k.split(' - ')) for k in ('COSMOS - B', 'COSMOS - B+', 'COSMOS - SHAM', 'COSMOS - HAND-G', 'COSMOS - HAND', 'HAND-G - B', 'B+ - B', 'SHAM - B')}
    prim = C['COSMOS - B']['ci95'][0] > 0; ctrl = C['COSMOS - B+']['ci95'][0] > 0 and C['COSMOS - SHAM']['ci95'][0] > 0
    verdict = 'CONFIRMED' if prim and ctrl else ('PARTIAL: above forward search, not above both controls' if prim else 'NOT CONFIRMED')
    amort = {'discovery_cpu': info['discovery_cpu'], 'per_task_this_run': round(info['extra_seconds_B+'], 3),
             'per_extra_valid_vs_B': round(info['discovery_cpu'] / max(1, S['COSMOS']['valid'] - S['B']['valid']), 2)}
    res = {'verdict': verdict, 'primary': 'COSMOS - B per-family valid, bootstrap 95% CI lower bound > 0; controls COSMOS - B+ and COSMOS - SHAM likewise',
           'timing': comp, 'arms': S, 'contrasts': C, 'amortization': amort, 'tasks': info['tasks'], 'families': fams}
    (d / 'analysis.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({'verdict': verdict, 'timing': comp, 'valid': {a: S[a]['valid'] for a in arms},
                      'contrasts': {k: {kk: v[kk] for kk in ('mean', 'ci95', 'families_better', 'gained', 'lost')} for k, v in C.items()}}, indent=1))
    return res


def main(argv):
    opt = lambda k, dflt: argv[argv.index(k) + 1] if k in argv else dflt
    if argv[1] == 'hashes':
        for f in pinned_files(): print(f'| `{f}` | {sha(f)} |')
    elif argv[1] == 'run': run(argv[2], int(opt('--workers', 12)))
    elif argv[1] == 'analyze': analyze(argv[2])
    elif argv[1] == 'smoke': run(argv[2], 4, families=(1,), check=False, limit=4)


if __name__ == '__main__':
    main(sys.argv)
