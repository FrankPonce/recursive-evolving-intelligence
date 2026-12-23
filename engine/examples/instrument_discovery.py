"""ID1: computational instrument discovery on real time series (development experiment).

Question: do executable measurements discovered by the engine add predictive information beyond a strong
conventional time-series feature set?

Data (UCR/UEA archive, official splits, already on disk): PowerCons (primary; household power, 144 ten-minute
readings per day, warm vs cold season; 180 train / 180 test) and ItalyPowerDemand (secondary; 24 hourly readings,
Oct-Mar vs Apr-Sep; 67 train / 1029 test). Series are integers (value x 100) so the DSL sees exact values.
Both datasets were used in earlier EX NIHILO experiments (E5 etc.), so this is development evidence only.

Arms (one classifier, one protocol): A standard statistics; B strong conventional features (hand-written,
tsfresh-style); C engine random6 control programs; D engine portfolio-discovered programs; E = B + D.
C and D: same operators, same trials, same seeds, same label-free search on unlabeled training series, then the
SAME supervised selection on training labels only (univariate train AUROC ranking, redundancy filter, K=10).
Classifier: L2 logistic regression (Newton), features standardized on train, lambda by stratified 5-fold CV on
train (log-loss). Held-out test labels are read only by `evaluate`, after `freeze` wrote the selected programs
and their hash.

Usage (write to a fresh directory):
  python examples/instrument_discovery.py pilot  OUTDIR   # train-only correctness pilot, never reads TEST
  python examples/instrument_discovery.py freeze OUTDIR   # search + selection on TRAIN, writes frozen.json + hash
  python examples/instrument_discovery.py evaluate OUTDIR # verifies hash, reads TEST, reports A-E
"""
import bisect
import cmath
import hashlib
import inspect
import json
import math
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.domains import installed, explore, programs  # noqa: E402
from exnihilo.realdata import SERIES_OPERATORS  # noqa: E402
import substrate_experiment as sx  # noqa: E402

DATA_DIRS = [ROOT / 'data/external', Path('C:/Users/frank/source/repos/ex nihilo/data/external')]
DATASETS = {'powercons': ('powercons', 'PowerCons'), 'italy_power': ('italy_power', 'ItalyPowerDemand')}
PRIMARY = 'powercons'
SEEDS = (0, 1, 2, 3, 4)
TRIALS = 3000
K = 10                 # programs kept per C/D arm
REDUNDANCY = 0.9       # |Spearman| above this with an already-kept program -> skip
LAMBDAS = (0.03, 0.3, 3.0, 30.0)
BOOT = 2000
OPERATORS = {**SERIES_OPERATORS, **sx.POSITIONAL}
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError)


def data_path(name, split):
    sub, stem = DATASETS[name]
    for d in DATA_DIRS:
        p = d / sub / f'{stem}_{split}.txt'
        if p.exists(): return p
    raise FileNotFoundError(f'{name} {split}')


def load(name, split):
    xs, ys = [], []
    for line in data_path(name, split).read_text().split('\n'):
        parts = line.split()
        if not parts: continue
        ys.append(1 if int(float(parts[0])) == 2 else 0)
        xs.append([int(round(float(v) * 100)) for v in parts[1:]])
    return xs, ys


# ---------------------------------------------------------------- arm A and B: hand-written features
def _mean(v): return sum(v) / len(v)


def _std(v):
    m = _mean(v); return math.sqrt(sum((a - m) ** 2 for a in v) / len(v))


def _q(s, q):  # s sorted
    pos = q * (len(s) - 1); lo = int(pos); hi = min(lo + 1, len(s) - 1); return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def standard(x):
    s = sorted(x)
    return {'mean': _mean(x), 'std': _std(x), 'min': s[0], 'max': s[-1], 'median': _q(s, .5), 'range': s[-1] - s[0]}


def _acf(x, lag, m, var):
    if lag >= len(x) or var == 0: return 0.0
    return sum((x[i] - m) * (x[i + lag] - m) for i in range(len(x) - lag)) / (len(x) * var)


def _strike(flags):
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0; best = max(best, cur)
    return best


def conventional(x):
    """Strong hand-written feature set (tsfresh-style): distribution, location of extremes, change, autocorrelation,
    trend, segment means, spectrum, strikes, crossings, peaks, entropy."""
    n = len(x); s = sorted(x); m = _mean(x); sd = _std(x); var = sd * sd
    f = dict(standard(x))
    for q in (.1, .25, .75, .9): f[f'q{int(q * 100)}'] = _q(s, q)
    f['iqr'] = f['q75'] - f['q25']
    f['skew'] = (sum((a - m) ** 3 for a in x) / n) / (sd ** 3) if sd else 0.0
    f['kurt'] = (sum((a - m) ** 4 for a in x) / n) / (var ** 2) - 3 if sd else 0.0
    f['cv'] = sd / m if m else 0.0
    f['peak_to_mean'] = s[-1] / m if m else 0.0
    f['argmax_rel'] = max(range(n), key=lambda i: (x[i], -i)) / n
    f['argmin_rel'] = min(range(n), key=lambda i: (x[i], i)) / n
    f['last_argmax_rel'] = max(range(n), key=lambda i: (x[i], i)) / n
    d = [x[i + 1] - x[i] for i in range(n - 1)]
    f['mean_abs_change'] = _mean([abs(a) for a in d]); f['std_change'] = _std(d); f['max_abs_change'] = max(abs(a) for a in d)
    f['mean_change'] = _mean(d)
    for lag in sorted({1, 2, 3, max(1, n // 8), max(1, n // 4), max(1, n // 2)}): f[f'acf_{lag}'] = _acf(x, lag, m, var)
    t_m = (n - 1) / 2; sxx = sum((i - t_m) ** 2 for i in range(n))
    f['slope'] = sum((i - t_m) * (a - m) for i, a in enumerate(x)) / sxx
    for k in range(8):
        seg = x[k * n // 8:(k + 1) * n // 8]; f[f'seg{k}_mean'] = _mean(seg)
    f['half_diff'] = _mean(x[:n // 2]) - _mean(x[n // 2:])
    for k in range(1, 6):
        c = sum(a * cmath.exp(-2j * math.pi * k * i / n) for i, a in enumerate(x)) / n
        f[f'fft{k}_abs'] = abs(c)
        if k <= 2: f[f'fft{k}_phase_cos'] = math.cos(cmath.phase(c)); f[f'fft{k}_phase_sin'] = math.sin(cmath.phase(c))
    f['frac_above_mean'] = sum(a > m for a in x) / n
    f['strike_above'] = _strike([a > m for a in x]) / n; f['strike_below'] = _strike([a < m for a in x]) / n
    f['mean_crossings'] = sum((x[i] > m) != (x[i + 1] > m) for i in range(n - 1))
    f['peaks_1'] = sum(x[i] > x[i - 1] and x[i] > x[i + 1] for i in range(1, n - 1))
    f['peaks_3'] = sum(all(x[i] > x[j] for j in range(i - 3, i + 4) if j != i) for i in range(3, n - 3))
    if s[-1] > s[0]:
        bins = [0] * 10
        for a in x: bins[min(9, int(10 * (a - s[0]) / (s[-1] - s[0])))] += 1
        f['entropy10'] = -sum(c / n * math.log(c / n) for c in bins if c)
    else: f['entropy10'] = 0.0
    return f


def hand_matrix(xs, fn):
    rows = [fn(x) for x in xs]; names = list(rows[0]); return names, [[float(r[k]) for k in names] for r in rows]


# ---------------------------------------------------------------- arm C and D: engine programs
def number(v):
    if isinstance(v, bool): return float(v)
    if isinstance(v, (int, float)) and math.isfinite(v): return float(v)
    return None


def program_values(p, xs):
    out = []
    for x in xs:
        try: out.append(number(execute(p, x, {})))
        except ERR: out.append(None)
    return out


def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]: j += 1
        for k in range(i, j + 1): r[order[k]] = (i + j) / 2
        i = j + 1
    return r


def auroc(scores, ys):
    r = ranks(scores); pos = sum(ys); neg = len(ys) - pos
    if not pos or not neg: return 0.5
    return (sum(ri for ri, y in zip(r, ys) if y) - pos * (pos - 1) / 2) / (pos * neg)


def pearson(a, b):
    ma, mb = _mean(a), _mean(b); sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return 0.0 if not sa or not sb else sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def select(cands, ys, k=K):
    """Identical for C and D. cands: list of (program, train_values). Training labels only."""
    scored = sorted(cands, key=lambda c: (-abs(auroc(c[1], ys) - 0.5), len(dump(c[0])), dump(c[0])))
    kept = []
    for p, v in scored:
        rv = ranks(v)
        if any(abs(pearson(rv, kr)) > REDUNDANCY for _, _, kr in kept): continue
        kept.append((p, v, rv))
        if len(kept) >= k: break
    return [{'program': p, 'train_auroc': round(auroc(v, ys), 4)} for p, v, _ in kept]


def discover(args):
    """Label-free engine search on the unlabeled training series, then supervised selection on training labels."""
    name, mode, seed, trials, fit_idx = args
    xs, ys = load(name, 'TRAIN')
    if fit_idx is not None: xs = [xs[i] for i in fit_idx]; ys = [ys[i] for i in fit_idx]
    t0 = time.perf_counter()
    with installed(OPERATORS):
        uniq = list({dump(x): x for x in xs}.values())  # the engine refuses duplicate situations
        n_probe = min(64, max(8, len(uniq) - 64)); search = uniq[:min(64, len(uniq) - n_probe)]
        s = explore(search, uniq[len(uniq) - n_probe:], trials, seed, mode)
        t_search = time.perf_counter() - t0
        seen, cands, n_progs = set(), [], 0
        for _, e in programs(s):
            n_progs += 1
            v = program_values(e, xs)
            if any(a is None for a in v) or len(set(v)) < 2: continue
            key = tuple(v)
            if key in seen: continue
            seen.add(key); cands.append((e, v))
        chosen = select(cands, ys)
    return {'dataset': name, 'mode': mode, 'seed': seed, 'trials': trials, 'engine_trials_run': len(s['trials']),
            'distinct_programs': n_progs, 'numeric_candidates': len(cands), 'selected': chosen,
            'seconds_search': round(t_search, 2), 'seconds_total': round(time.perf_counter() - t0, 2)}


def engine_matrix(selected, xs, train_medians=None):
    with installed(OPERATORS):
        cols = [program_values(d['program'], xs) for d in selected]
    if train_medians is None:
        train_medians = [sorted(a for a in c if a is not None)[len([a for a in c if a is not None]) // 2] for c in cols]
    cols = [[m if a is None else a for a in c] for c, m in zip(cols, train_medians)]
    return [list(r) for r in zip(*cols)], train_medians


# ---------------------------------------------------------------- classifier (identical for all arms)
def solve(A, b):
    n = len(b); M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]
        if abs(M[c][c]) < 1e-12: M[c][c] = 1e-12
        for r in range(c + 1, n):
            f = M[r][c] / M[c][c]
            if f:
                Mr, Mc = M[r], M[c]
                for j in range(c, n + 1): Mr[j] -= f * Mc[j]
    x = [0.0] * n
    for r in range(n - 1, -1, -1): x[r] = (M[r][n] - sum(M[r][j] * x[j] for j in range(r + 1, n))) / M[r][r]
    return x


def sig(z): return 1 / (1 + math.exp(-max(-35, min(35, z))))


def fit_logreg(X, y, lam, iters=25):
    """X already standardized; intercept column appended here, not penalized."""
    Xb = [r + [1.0] for r in X]; d = len(Xb[0]); w = [0.0] * d
    for _ in range(iters):
        p = [sig(sum(a * b for a, b in zip(r, w))) for r in Xb]
        g = [sum((p[i] - y[i]) * Xb[i][j] for i in range(len(Xb))) + (lam * w[j] if j < d - 1 else 0) for j in range(d)]
        H = [[0.0] * d for _ in range(d)]
        for i, r in enumerate(Xb):
            wi = p[i] * (1 - p[i])
            if wi < 1e-10: continue
            for a in range(d):
                ra = wi * r[a]; Ha = H[a]
                for b in range(a, d): Ha[b] += ra * r[b]
        for a in range(d):
            for b in range(a): H[a][b] = H[b][a]
            if a < d - 1: H[a][a] += lam
            H[a][a] += 1e-9
        step = solve(H, g); w = [wi - si for wi, si in zip(w, step)]
        if max(abs(si) for si in step) < 1e-6: break
    return w


def predict(w, X): return [sig(sum(a * b for a, b in zip(r + [1.0], w))) for r in X]


def standardizer(X):
    cols = list(zip(*X)); mu = [_mean(c) for c in cols]; sd = [_std(c) or 1.0 for c in cols]
    return lambda Z: [[max(-10.0, min(10.0, (a - m) / s)) for a, m, s in zip(r, mu, sd)] for r in Z]


def folds(y, k=5, seed=0):
    rng = random.Random(seed); out = [[] for _ in range(k)]
    for c in (0, 1):
        idx = [i for i, v in enumerate(y) if v == c]; rng.shuffle(idx)
        for j, i in enumerate(idx): out[j % k].append(i)
    return out


def logloss(p, y): return -_mean([math.log(max(1e-12, q if t else 1 - q)) for q, t in zip(p, y)])


def train_predict(Xtr, ytr, Xte):
    """Choose lambda by stratified 5-fold CV on training data, refit on all training data, predict."""
    cv = {}
    for lam in LAMBDAS:
        ps, ts = [], []
        for fold in folds(ytr):
            fs = set(fold); tr = [i for i in range(len(ytr)) if i not in fs]
            z = standardizer([Xtr[i] for i in tr])
            w = fit_logreg(z([Xtr[i] for i in tr]), [ytr[i] for i in tr], lam)
            ps += predict(w, z([Xtr[i] for i in fold])); ts += [ytr[i] for i in fold]
        cv[lam] = logloss(ps, ts)
    lam = min(LAMBDAS, key=lambda l: (cv[l], -l)); z = standardizer(Xtr)
    return predict(fit_logreg(z(Xtr), ytr, lam), z(Xte)), lam


def balanced_accuracy(p, y):
    pos = [q >= .5 for q, t in zip(p, y) if t]; neg = [q < .5 for q, t in zip(p, y) if not t]
    return (_mean(pos) + _mean(neg)) / 2


def arm_job(args):
    arm, seed, Xtr, ytr, Xte = args
    t0 = time.perf_counter(); p, lam = train_predict(Xtr, ytr, Xte)
    return arm, seed, p, lam, round(time.perf_counter() - t0, 2), len(Xtr[0])


# ---------------------------------------------------------------- stages
def protocol():
    eng = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / 'exnihilo').glob('*.py'))}
    return {'schema': 'exnihilo-instrument-discovery-v1', 'datasets': list(DATASETS), 'primary': PRIMARY, 'seeds': list(SEEDS),
            'trials': TRIALS, 'k': K, 'redundancy': REDUNDANCY, 'lambdas': list(LAMBDAS), 'bootstrap': BOOT,
            'operators': sorted(OPERATORS), 'engine_sha256': eng,
            'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'train_sha256': {n: hashlib.sha256(data_path(n, 'TRAIN').read_bytes()).hexdigest() for n in DATASETS},
            'test_sha256': {n: hashlib.sha256(data_path(n, 'TEST').read_bytes()).hexdigest() for n in DATASETS},
            'arms': {'A': 'standard statistics (6)', 'B': 'strong conventional features', 'C': 'engine random6 programs, K selected on train',
                     'D': 'engine portfolio programs, K selected on train', 'E': 'B + D'},
            'primary_endpoint': 'PowerCons test balanced accuracy, E minus B, mean over 5 search seeds; 95% paired bootstrap CI over test days',
            'decision_rule': 'E beats B iff the lower bound of the 95% CI of (E - B) is > 0; otherwise not shown'}


def freeze(out, trials=TRIALS, seeds=SEEDS):
    out.mkdir(parents=True, exist_ok=False)
    jobs = [(n, m, s, trials, None) for n in DATASETS for m in ('random6', 'portfolio') for s in seeds]
    t0 = time.perf_counter()
    with Pool(min(20, len(jobs))) as pool: rows = pool.map(discover, jobs)
    frozen = {'protocol': protocol(), 'discoveries': rows, 'wall_seconds': round(time.perf_counter() - t0, 1)}
    body = json.dumps(frozen, sort_keys=True)
    (out / 'frozen.json').write_text(json.dumps(frozen, indent=1, sort_keys=True), encoding='utf-8')
    (out / 'frozen.sha256').write_text(hashlib.sha256(body.encode()).hexdigest() + '\n', encoding='utf-8')
    print('frozen', hashlib.sha256(body.encode()).hexdigest(), f'{frozen["wall_seconds"]}s')


def design(name, frozen_rows, xtr, xte):
    """Feature matrices for every arm. Returns {(arm, seed): (Xtr, Xte)} plus timing per arm."""
    t = time.perf_counter(); _, Atr = hand_matrix(xtr, standard); _, Ate = hand_matrix(xte, standard); ta = time.perf_counter() - t
    t = time.perf_counter(); bnames, Btr = hand_matrix(xtr, conventional); _, Bte = hand_matrix(xte, conventional); tb = time.perf_counter() - t
    mats = {('A', None): (Atr, Ate), ('B', None): (Btr, Bte)}
    for r in frozen_rows:
        if r['dataset'] != name: continue
        Ztr, med = engine_matrix(r['selected'], xtr); Zte, _ = engine_matrix(r['selected'], xte, med)
        arm = 'C' if r['mode'] == 'random6' else 'D'
        mats[(arm, r['seed'])] = (Ztr, Zte)
        if arm == 'D': mats[('E', r['seed'])] = ([b + z for b, z in zip(Btr, Ztr)], [b + z for b, z in zip(Bte, Zte)])
    return mats, {'A_feature_seconds': round(ta, 3), 'B_feature_seconds': round(tb, 3), 'B_features': bnames}


def boot_ci(diff_fn, n, seed=0):
    rng = random.Random(seed); vals = []
    for _ in range(BOOT):
        idx = [rng.randrange(n) for _ in range(n)]; vals.append(diff_fn(idx))
    vals.sort(); return [round(vals[int(.025 * BOOT)], 4), round(vals[int(.975 * BOOT) - 1], 4)]


def score(preds, y, name):
    """preds: {(arm, seed): p}. Arms with seeds are averaged over seeds (metric of each seed, then mean)."""
    arms = {}
    for (a, s), p in preds.items(): arms.setdefault(a, []).append(p)
    def metric(a, idx, fn):
        yy = [y[i] for i in idx]; return _mean([fn([p[i] for i in idx], yy) for p in arms[a]])
    def safe_ba(p, yy): return balanced_accuracy(p, yy) if 0 < sum(yy) < len(yy) else 0.5
    full = list(range(len(y))); res = {}
    for a in sorted(arms):
        res[a] = {'balanced_accuracy': round(metric(a, full, safe_ba), 4), 'auroc': round(metric(a, full, auroc), 4),
                  'ba_ci': boot_ci(lambda idx: metric(a, idx, safe_ba), len(y), 1),
                  'per_seed_balanced_accuracy': [round(balanced_accuracy(p, y), 4) for p in arms[a]],
                  'per_seed_auroc': [round(auroc(p, y), 4) for p in arms[a]]}
    contrasts = {}
    for a, b in (('E', 'B'), ('D', 'C'), ('D', 'B'), ('B', 'A'), ('C', 'A'), ('D', 'A')):
        contrasts[f'{a}-{b}'] = {'balanced_accuracy': round(metric(a, full, safe_ba) - metric(b, full, safe_ba), 4),
                                 'ba_ci': boot_ci(lambda idx: metric(a, idx, safe_ba) - metric(b, idx, safe_ba), len(y), 2),
                                 'auroc': round(metric(a, full, auroc) - metric(b, full, auroc), 4),
                                 'auroc_ci': boot_ci(lambda idx: metric(a, idx, auroc) - metric(b, idx, auroc), len(y), 3)}
    return {'arms': res, 'contrasts': contrasts}


def run_eval(rows, name, xtr, ytr, xte, yte):
    mats, timing = design(name, rows, xtr, xte)
    jobs = [(a, s, Xtr, ytr, Xte) for (a, s), (Xtr, Xte) in mats.items()]
    with Pool(min(20, len(jobs))) as pool: outs = pool.map(arm_job, jobs)
    preds = {(a, s): p for a, s, p, _, _, _ in outs}
    fits = {f'{a}/{s}': {'lambda': lam, 'fit_seconds': sec, 'features': d} for a, s, _, lam, sec, d in outs}
    return {**score(preds, yte, name), 'fits': fits, 'timing': timing}


def evaluate(out):
    body = (out / 'frozen.json').read_text(encoding='utf-8'); frozen = json.loads(body)
    digest = hashlib.sha256(json.dumps(frozen, sort_keys=True).encode()).hexdigest()
    if digest != (out / 'frozen.sha256').read_text(encoding='utf-8').strip(): raise SystemExit('REFUSING: frozen.json changed')
    now = protocol()
    for k in ('engine_sha256', 'train_sha256', 'test_sha256', 'operators', 'seeds', 'k', 'lambdas'):
        if json.dumps(frozen['protocol'][k], sort_keys=True) != json.dumps(now[k], sort_keys=True): raise SystemExit(f'REFUSING: {k} changed')
    result = {'frozen_sha256': digest, 'datasets': {}}
    for name in DATASETS:
        xtr, ytr = load(name, 'TRAIN'); xte, yte = load(name, 'TEST')
        result['datasets'][name] = {'n_train': len(ytr), 'n_test': len(yte), 'test_positive_rate': round(_mean(yte), 3),
                                    **run_eval(frozen['discoveries'], name, xtr, ytr, xte, yte)}
    prim = result['datasets'][PRIMARY]['contrasts']['E-B']
    result['primary'] = {'E-B_balanced_accuracy': prim['balanced_accuracy'], 'ci': prim['ba_ci'],
                         'verdict': 'E beats B' if prim['ba_ci'][0] > 0 else 'E does not beat B (not shown)'}
    (out / 'results.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    print(json.dumps(result['primary'])); summarize(result)


def summarize(result):
    for name, r in result['datasets'].items():
        print(f'== {name}')
        for a, v in r['arms'].items(): print(f"  {a}: BA {v['balanced_accuracy']:.3f} {v['ba_ci']}  AUROC {v['auroc']:.3f}  per-seed BA {v['per_seed_balanced_accuracy']}")
        for c, v in r['contrasts'].items(): print(f"  {c}: dBA {v['balanced_accuracy']:+.3f} {v['ba_ci']}  dAUROC {v['auroc']:+.3f} {v['auroc_ci']}")


def pilot(out):
    """Train-only correctness pilot: split TRAIN into fit (2/3) and check (1/3); small budget; TEST is never read."""
    out.mkdir(parents=True, exist_ok=False); global BOOT; BOOT = 200
    res = {}
    for name in DATASETS:
        xs, ys = load(name, 'TRAIN'); f = folds(ys, 3, 99); chk = set(f[0]); fit = [i for i in range(len(ys)) if i not in chk]
        rows = [discover((name, m, s, 300, fit)) for m in ('random6', 'portfolio') for s in (0, 1)]
        xtr = [xs[i] for i in fit]; ytr = [ys[i] for i in fit]; xte = [xs[i] for i in sorted(chk)]; yte = [ys[i] for i in sorted(chk)]
        res[name] = {'discoveries': rows, **run_eval(rows, name, xtr, ytr, xte, yte)}
    (out / 'pilot.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    summarize({'datasets': res})
    for name, r in res.items():
        for d in r['discoveries']:
            print(name, d['mode'], d['seed'], 'progs', d['distinct_programs'], 'cands', d['numeric_candidates'], 'sel', len(d['selected']), f"{d['seconds_total']}s")


if __name__ == '__main__':
    cmd, out = sys.argv[1], Path(sys.argv[2])
    {'pilot': pilot, 'freeze': freeze, 'evaluate': evaluate}[cmd](out)
