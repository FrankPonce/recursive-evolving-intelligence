"""PROP-1A-EXT: sealed external evaluation of the acquired witnesses (protocol: PREREG_PROP1A_EXT.md, frozen before authoring).

  python examples/prop1a_external.py hashes                          sha256 of every pinned file (import closure + archive)
  python examples/prop1a_external.py check FAMILY                    validity counts only (no search); refuses unregistered families
  python examples/prop1a_external.py run FAMILY OUT_DIR [--workers 12]
  python examples/prop1a_external.py analyze OUT_DIR
  python examples/prop1a_external.py smoke FAKE_FAMILY OUT_DIR [--workers 4] [--seconds 2]
                                                                     machinery test on a FAKE family; refuses registered families

The mechanism is the one PREREG_PROP1A confirmed, imported unchanged: prop1_witness.job with --v3 (corrected generic
engine prop1_parity.Gen1Counted, W20R schedule, accelerated profile) and the v2 witness archive. Machine diagnostics
(sentinels, calibration burst, pre/post probes, thresholds) are imported from the frozen prop1a_confirm.py.
Differences from prop1a_confirm.py: tasks come from an independently authored, sealed family (programs only; inputs are
generated here, deterministically); a row's wall-clock completion stamp is stored as `finished_at`, so `time` keeps
the time to solution; the primary statistic is the per-family difference in valid PROPORTION (families have different
sizes). This runner never prints programs, inputs or outputs of the family; it prints counts only.
"""
import hashlib
import json
import random
import statistics
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import prop1a_confirm as PC  # noqa: E402  (frozen; sets --v3 before importing prop1_witness)
from exnihilo import pulsar  # noqa: E402
from exnihilo.cosmos import execute, dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import prop1_witness as P1  # noqa: E402

PROTOCOL = ROOT / 'PREREG_PROP1A_EXT.md'
SEALED_HASHES = ROOT / 'research' / 'sealed_hashes.json'
FAMILY_NAME = 'prop1a-ext-sealed-v1'
ARCHIVE = PC.ARCHIVE
SECONDS = 10.0
INPUT_SEED = 20261202
SHUFFLE_SEED = 1202
N_SENTINELS = 48
N_VISIBLE, N_HIDDEN = 8, 8
MIN_TASKS_PER_FAMILY = 6   # a family with fewer usable tasks is excluded as a unit (decided before any search)
MIN_FAMILIES = 8           # fewer usable families: INSUFFICIENT, no search is run
REGIMES = {'R1': (3, 9, 99), 'R2': (2, 6, 9), 'R3': (5, 12, 20), 'R4': (3, 8, 999)}  # (min len, max len, max value)
BANDS = ((2, 4, '2-4'), (5, 7, '5-7'), (8, 12, '8-12'))
CONTRASTS = ('COSMOS - B', 'COSMOS - B+', 'COSMOS - SHAM', 'COSMOS - HAND-G', 'COSMOS - HAND', 'HAND-G - B', 'B+ - B', 'SHAM - B')


def sha_bytes(b): return hashlib.sha256(b).hexdigest()


def verify_pins():
    text = PROTOCOL.read_text(encoding='utf-8'); bad = []
    for f in PC.pinned_files():
        h = PC.sha(f)
        if f'`{f}`' not in text or h not in text: bad.append(f'{f} {h}')
    return bad


def registered():
    return json.loads(SEALED_HASHES.read_text(encoding='utf-8')) if SEALED_HASHES.exists() else {}


def load_family(path, mode):
    """mode 'sealed': the sha256 must equal research/sealed_hashes.json[FAMILY_NAME] AND appear in the protocol.
    mode 'fake': refuse any file registered as sealed or stored under research/sealed (smoke tests never touch it)."""
    path = Path(path); raw = path.read_bytes(); h = sha_bytes(raw); reg = registered()
    if mode == 'sealed':
        expected = reg.get(FAMILY_NAME, {}).get('sha256')
        if path.stem != FAMILY_NAME or h != expected: raise SystemExit(f'family {path.stem} hash {h[:16]} != registered {str(expected)[:16]}')
        if h not in PROTOCOL.read_text(encoding='utf-8'): raise SystemExit('family hash is not recorded in PREREG_PROP1A_EXT.md')
    else:
        if h in {v.get('sha256') for v in reg.values()} or 'sealed' in path.resolve().parts:
            raise SystemExit('smoke refuses a registered or sealed family')
    return json.loads(raw), h


# ------------------------------------------------------------------------------------------------ task construction
def _is_int(v): return isinstance(v, int) and not isinstance(v, bool)


def form_of(ys):
    """number / list / nested from the actual outputs (all 16), or None if a form is not allowed."""
    if all(_is_int(y) for y in ys): return 'number'
    if not all(isinstance(y, list) for y in ys): return None
    if all(all(_is_int(e) for e in y) for y in ys): return 'list'
    ok = all(all(_is_int(e) or (isinstance(e, list) and all(_is_int(z) for z in e)) for e in y) for y in ys)
    return 'nested' if ok else None


def n_ops(q):
    if not isinstance(q, list) or not q or q == ['input']: return 0
    return 1 + sum(n_ops(c) for c in q[1:] if isinstance(c, list))


def band(k):
    for lo, hi, name in BANDS:
        if lo <= k <= hi: return name
    return 'other'


def draw_inputs(rng, regime, n):
    lo, hi, mx = REGIMES[regime]; xs, seen = [], set()
    for _ in range(100000):
        if len(xs) == n: break
        x = [rng.randint(0, mx) for _ in range(rng.randint(lo, hi))]
        if dump(x) not in seen: seen.add(dump(x)); xs.append(x)
    return xs if len(xs) == n else None


def build(fam):
    """Usable tasks (no search). Exclusion reasons are counted, never printed with content."""
    excl, tasks, per_family, declared_mismatch = {}, [], [], 0
    def x(reason): excl[reason] = excl.get(reason, 0) + 1
    fams = fam.get('families') if isinstance(fam, dict) else None
    if not isinstance(fams, list): raise SystemExit('family file has no "families" list')
    with installed(A3), higher_installed(HIGHER_OPS):
        for fi, F in enumerate(fams):
            regime = F.get('inputs') if isinstance(F, dict) else None; mine, seen = [], set()
            entries = F.get('tasks', []) if isinstance(F, dict) else []
            if regime not in REGIMES:
                for _ in entries: x('unknown_regime')
                per_family.append({'family': fi, 'authored': len(entries), 'usable': 0, 'regime': None, 'kept': False}); continue
            for ti, E in enumerate(entries):
                p = E.get('program') if isinstance(E, dict) else None
                if not isinstance(p, list) or not p: x('malformed'); continue
                if dump(p) in seen: x('duplicate_program'); continue
                seen.add(dump(p))
                xs = draw_inputs(random.Random(f'{INPUT_SEED}:{fi}:{ti}'), regime, N_VISIBLE + N_HIDDEN)
                if xs is None: x('inputs'); continue
                try: ys = [execute(p, v, {}) for v in xs]
                except Exception: x('runtime_error'); continue
                f = form_of(ys)
                if f is None: x('output_form'); continue
                if len({dump(y) for y in ys[:N_VISIBLE]}) < 2: x('constant_on_visible'); continue
                if all(dump(y) == dump(v) for v, y in zip(xs[:N_VISIBLE], ys[:N_VISIBLE])): x('identity_on_visible'); continue
                if E.get('output') != f: declared_mismatch += 1
                k = n_ops(p)
                mine.append({'id': f'f{fi:02d}:t{ti:02d}', 'family': fi, 'regime': regime, 'form': f, 'ops': k, 'band': band(k),
                             'cases': [{'input': v, 'output': y} for v, y in zip(xs[:N_VISIBLE], ys[:N_VISIBLE])],
                             'hidden': [{'input': v, 'output': y} for v, y in zip(xs[N_VISIBLE:], ys[N_VISIBLE:])]})
            kept = len(mine) >= MIN_TASKS_PER_FAMILY
            if kept: tasks += mine
            per_family.append({'family': fi, 'authored': len(entries), 'usable': len(mine), 'regime': regime, 'kept': kept})
    validity = {'families_authored': len(fams), 'families_kept': sum(f['kept'] for f in per_family),
                'tasks_authored': sum(f['authored'] for f in per_family), 'tasks_usable_in_kept_families': len(tasks),
                'excluded': excl, 'declared_form_mismatch': declared_mismatch, 'per_family': per_family,
                'forms': {f: sum(t['form'] == f for t in tasks) for f in ('number', 'list', 'nested')},
                'bands': {b: sum(t['band'] == b for t in tasks) for b in ('2-4', '5-7', '8-12', 'other')},
                'regimes': {r: sum(t['regime'] == r for t in tasks) for r in REGIMES}}
    return tasks, validity


def meta(t): return {k: t[k] for k in ('id', 'family', 'regime', 'form', 'ops', 'band')}


# ------------------------------------------------------------------------------------------------ jobs
def work(a):
    if a[0] == 'SENTINEL':
        t0 = time.perf_counter(); n = PC.sentinel(a[1])
        return {'arm': 'SENTINEL', 'index': a[1], 'phase': a[2], 'executed': n, 'wall': round(time.perf_counter() - t0, 3), 'finished_at': time.time()}
    assert P1.V3, 'v3 stack not active'
    c0 = time.process_time(); w0 = time.perf_counter()
    r = P1.job(a)  # r['time'] = time to solution (None if unsolved); kept as is
    r.update(cpu=round(time.process_time() - c0, 3), wall=round(time.perf_counter() - w0, 3), peak_mb=PC.peak_mb(), finished_at=time.time())
    return r


def run(fam_path, out_dir, workers, smoke=False, seconds=SECONDS):
    d = Path(out_dir)
    if (d / 'run_info.json').exists() or (d / 'rows.jsonl').exists(): raise SystemExit(f'{d} already holds a run: one run per directory')
    if not smoke:
        bad = verify_pins()
        if bad: raise SystemExit('pinned files differ from PREREG_PROP1A_EXT.md:\n' + '\n'.join(bad))
    fam, fam_sha = load_family(fam_path, 'fake' if smoke else 'sealed')
    ts, validity = build(fam)
    d.mkdir(parents=True, exist_ok=True)
    (d / 'validity.json').write_text(json.dumps(validity, indent=1), encoding='utf-8')
    print('validity:', json.dumps({k: v for k, v in validity.items() if k != 'per_family'}), flush=True)
    min_fam = 1 if smoke else MIN_FAMILIES
    if validity['families_kept'] < min_fam:
        print(f'INSUFFICIENT: {validity["families_kept"]} usable families < {min_fam}; no search was run', flush=True); return None
    archive = json.loads(ARCHIVE.read_text(encoding='utf-8'))
    extra = archive['discovery_cpu'] / len(ts)
    pre = PC.machine('pre')
    (d / 'pre.json').write_text(json.dumps(pre, indent=1), encoding='utf-8')
    if not smoke and pre['cpu_load_percent'] is not None and pre['cpu_load_percent'] > PC.MAX_PRE_LOAD:
        raise SystemExit(f'pre-run CPU load {pre["cpu_load_percent"]}% > {PC.MAX_PRE_LOAD}%: not started')
    if not smoke and statistics.median(pre['single_process_probe']) < PC.MIN_PRE_SINGLE * PC.REFERENCE_SINGLE:
        raise SystemExit(f'pre-run single-process throughput {statistics.median(pre["single_process_probe"])} < {PC.MIN_PRE_SINGLE} x {PC.REFERENCE_SINGLE}: not started')
    n_cal, n_sent = (2, 4) if smoke else (PC.CALIB_TASKS, N_SENTINELS)
    # calibration burst: the real arm mix on DEV family 1 (no external data), same worker count, interleaved sentinels
    cjobs = [(a, t, seconds, str(ARCHIVE.parent), extra) for a in P1.ARMS for t in PC.tasks((1,))[:n_cal]]
    random.Random(1).shuffle(cjobs); cjobs = PC.with_sentinels(cjobs, max(4 if smoke else 12, workers), 'calibration')
    with Pool(workers) as p: calib = [r['executed'] for r in p.imap_unordered(work, cjobs, chunksize=1) if r['arm'] == 'SENTINEL']
    jobs = [(a, t, seconds, str(ARCHIVE.parent), extra) for a in P1.ARMS for t in ts]
    random.Random(SHUFFLE_SEED).shuffle(jobs); jobs = PC.with_sentinels(jobs, n_sent, 'in-run')
    info = {'protocol': PROTOCOL.name, 'smoke': smoke, 'family_file': Path(fam_path).name, 'family_sha256': fam_sha,
            'families': sorted({t['family'] for t in ts}), 'tasks': len(ts), 'task_meta': [meta(t) for t in ts],
            'arms': list(P1.ARMS), 'workers': workers, 'seconds': seconds, 'input_seed': INPUT_SEED, 'shuffle_seed': SHUFFLE_SEED,
            'extra_seconds_B+': extra, 'discovery_cpu': archive['discovery_cpu'],
            'pins': {f: PC.sha(f) for f in PC.pinned_files()}, 'stamp': pulsar.stamp(budget={'wall_seconds': seconds}),
            'pre': pre, 'calibration': calib, 'started': time.strftime('%Y-%m-%d %H:%M:%S')}
    (d / 'run_info.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
    t0 = time.perf_counter(); n = 0
    with open(d / 'rows.jsonl', 'w', encoding='utf-8') as fh, Pool(workers) as p:
        for r in p.imap_unordered(work, jobs, chunksize=1):
            fh.write(json.dumps(r) + '\n'); fh.flush(); n += 1
            if n % max(1, len(jobs) // 20) == 0: print(f'[{n}/{len(jobs)}] {time.perf_counter() - t0:.0f}s', flush=True)
    info['post'] = PC.machine('post'); info['finished'] = time.strftime('%Y-%m-%d %H:%M:%S'); info['wall_total'] = round(time.perf_counter() - t0, 1)
    (d / 'run_info.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
    return analyze(out_dir)


# ------------------------------------------------------------------------------------------------ analysis (fixed in the protocol)
def boot_ci(xs, n=10000, seed=0):
    """Percentile bootstrap of the mean over families (the resampling unit), 10,000 resamples, seed 0."""
    rng = random.Random(seed); k = len(xs)
    ms = sorted(sum(rng.choice(xs) for _ in range(k)) / k for _ in range(n))
    return [round(ms[int(0.025 * n)], 4), round(ms[int(0.975 * n) - 1], 4)]


def analyze(out_dir):
    d = Path(out_dir); info = json.loads((d / 'run_info.json').read_text(encoding='utf-8'))
    rows = [json.loads(l) for l in (d / 'rows.jsonl').read_text(encoding='utf-8').splitlines()]
    sent = [r['executed'] for r in rows if r['arm'] == 'SENTINEL']; R = [r for r in rows if r['arm'] != 'SENTINEL']
    fams = info['families']; arms = info['arms']; secs = info['seconds']; M = {m['id']: m for m in info['task_meta']}
    size = {f: sum(m['family'] == f for m in M.values()) for f in fams}
    cal = statistics.median(info['calibration']); inrun = statistics.median(sent) if sent else None
    pre1 = statistics.median(info['pre']['single_process_probe']); post1 = statistics.median(info['post']['single_process_probe']) if 'post' in info else None
    comp = {'calibration_median': cal, 'in_run_median': inrun, 'in_run_ratio': round(inrun / cal, 3) if inrun else None,
            'pre_single_median': pre1, 'post_single_median': post1, 'post_ratio': round(post1 / pre1, 3) if post1 else None,
            'in_run_min': min(sent) if sent else None, 'pre_load': info['pre']['cpu_load_percent'], 'post_load': info.get('post', {}).get('cpu_load_percent')}
    comp['compromised'] = bool((comp['in_run_ratio'] is not None and comp['in_run_ratio'] < PC.COMPROMISE_INRUN) or
                               (comp['post_ratio'] is not None and comp['post_ratio'] < PC.COMPROMISE_POST))
    by = {}
    for r in R: by.setdefault(r['task'], {})[r['arm']] = r
    complete = all(len(v) == len(arms) for v in by.values()) and len(by) == len(M)
    S = {}
    for a in arms:
        A = [r for r in R if r['arm'] == a]
        pf = [sum(r['valid'] for r in A if r['family'] == f) for f in fams]
        S[a] = {'valid': sum(r['valid'] for r in A), 'per_family': pf, 'per_family_prop': [round(v / size[f], 4) for v, f in zip(pf, fams)],
                'visible_only': sum(r['solved'] and not r['valid'] for r in A), 'backward_returned': sum(r['how'] == 'backward' for r in A),
                'backward_valid': sum(r['how'] == 'backward' and r['valid'] for r in A),
                'censored_mean_time_to_valid': round(sum(r['time'] if r['valid'] else secs for r in A) / max(1, len(A)), 3),
                'cpu_total': round(sum(r['cpu'] for r in A), 1), 'wall_total': round(sum(r['wall'] for r in A), 1),
                'peak_mb_max': max((r['peak_mb'] or 0) for r in A) if A else None, 'backward_valid_operator_hist': {}}
        for r in A:
            if r['how'] == 'backward' and r['valid'] and r.get('program'):
                k = n_ops(r['program']); S[a]['backward_valid_operator_hist'][k] = S[a]['backward_valid_operator_hist'].get(k, 0) + 1
    def contrast(x, y):
        diff = [p - q for p, q in zip(S[x]['per_family_prop'], S[y]['per_family_prop'])]
        both = [v for v in by.values() if x in v and y in v]
        return {'per_family_prop_diff': [round(t, 4) for t in diff], 'mean_prop_diff': round(sum(diff) / len(diff), 4), 'ci95': boot_ci(diff),
                'pooled_valid_diff': S[x]['valid'] - S[y]['valid'], 'families_better': sum(t > 0 for t in diff), 'families_worse': sum(t < 0 for t in diff),
                'gained': sum(v[x]['valid'] and not v[y]['valid'] for v in both), 'lost': sum(v[y]['valid'] and not v[x]['valid'] for v in both)}
    C = {k: contrast(*k.split(' - ')) for k in CONTRASTS}
    prim = C['COSMOS - B']['ci95'][0] > 0; ctrl = C['COSMOS - B+']['ci95'][0] > 0 and C['COSMOS - SHAM']['ci95'][0] > 0
    verdict = 'CONFIRMED' if prim and ctrl else ('PARTIAL: above forward search, not above both controls' if prim else 'NOT CONFIRMED')
    def strata(key):
        out = {}
        for val in sorted({m[key] for m in M.values()}):
            ids = [i for i, m in M.items() if m[key] == val]
            out[str(val)] = {'n': len(ids), **{a: sum(by.get(i, {}).get(a, {}).get('valid', False) for i in ids) for a in arms}}
        return out
    b_ok = {i for i, v in by.items() if v.get('B', {}).get('valid')}
    strat = {'form': strata('form'), 'band': strata('band'), 'regime': strata('regime'),
             'B_outcome': {s: {'n': len(ids), **{a: sum(by[i][a]['valid'] for i in ids if a in by[i]) for a in arms}}
                           for s, ids in (('B_valid', sorted(b_ok)), ('B_not_valid', sorted(set(by) - b_ok)))}}
    loo = []
    for j in range(len(fams) if len(fams) > 1 else 0):
        diff = [p - q for k, (p, q) in enumerate(zip(S['COSMOS']['per_family_prop'], S['B']['per_family_prop'])) if k != j]
        loo.append(round(sum(diff) / len(diff), 4))
    amort = {'discovery_cpu': info['discovery_cpu'], 'per_task_this_run': round(info['extra_seconds_B+'], 3),
             'per_extra_valid_vs_B': round(info['discovery_cpu'] / max(1, S['COSMOS']['valid'] - S['B']['valid']), 2)}
    res = {'verdict': verdict, 'smoke': info.get('smoke', False), 'complete': complete,
           'primary': 'COSMOS - B: mean over families of the difference in valid proportion; percentile bootstrap over families '
                      '(10,000, seed 0); CONFIRMED needs CI lower bounds > 0 for COSMOS - B, COSMOS - B+ and COSMOS - SHAM',
           'timing': comp, 'arms': S, 'contrasts': C, 'strata': strat, 'leave_one_family_out_COSMOS_minus_B': loo,
           'amortization': amort, 'tasks': info['tasks'], 'families': fams, 'family_sizes': [size[f] for f in fams]}
    (d / 'analysis.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({'verdict': verdict, 'complete': complete, 'timing': comp, 'valid': {a: S[a]['valid'] for a in arms},
                      'contrasts': {k: {kk: v[kk] for kk in ('mean_prop_diff', 'ci95', 'pooled_valid_diff', 'families_better', 'gained', 'lost')}
                                    for k, v in C.items()}}, indent=1))
    return res


def main(argv):
    opt = lambda k, dflt: argv[argv.index(k) + 1] if k in argv else dflt
    cmd = argv[1] if len(argv) > 1 else ''
    if cmd == 'hashes':
        for f in PC.pinned_files(): print(f'| `{f}` | {PC.sha(f)} |')
    elif cmd == 'check':
        fam, _ = load_family(argv[2], 'sealed'); _, v = build(fam)
        print(json.dumps({k: v[k] for k in v if k != 'per_family'}, indent=1))
    elif cmd == 'run': run(argv[2], argv[3], int(opt('--workers', 12)))
    elif cmd == 'analyze': analyze(argv[2])
    elif cmd == 'smoke': run(argv[2], argv[3], int(opt('--workers', 4)), smoke=True, seconds=float(opt('--seconds', 2)))
    else: print(__doc__)


if __name__ == '__main__':
    main(sys.argv)
