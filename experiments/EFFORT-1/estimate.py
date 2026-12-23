"""EFFORT-1 estimate (PLAN.md, frozen): per solver decision, the value of acting
V = dhv - dwrong - LAMBDA * dunits on tasks where BOTH alternatives were run (pairs listed in INVENTORY.md), oracle
headroom H and predictor-recoverable benefit R on separate tasks (sha256 split; logistic fitted on FIT, judged on EVAL).

    python -I experiments/EFFORT-1/estimate.py OUT.json
Reads saved rows under D:/Repos/rei-build (read-only), visible cases only for features: dev592 from a staged copy whose
sha256 matches the runs' data_sha256.txt, dev83 from rei-build/ext3-data-converted, SM55 from experiments/SM-0/dev,
generated tasks from META-1 Stage A's tasks.jsonl and TEACH's family code. Light: one process.
"""
import glob
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RB = Path('D:/Repos/rei-build')
LAMBDA = 1.65e-13
SCALE = 1e11
D, NOMH, PRENC, NOSPEC = 'NEW+ALL+M2r+W2', 'NEW+ALL+M2r+W2-noMH2V', 'NEW+ALL+M2r+W2-preNC2', 'NEW+ALL+M2r+W2-noSPEC'
MH2V, NC2, MH2V1, PREMH = 'NEW+ALL+M2r+W2+MH2V', 'NEW+ALL+M2r+W2+NC2', 'NEW+ALL+M2r+W2+MH2V1', 'NEW+ALL+M2r+W2-preMH2V'
SETS = ('work_dev592', 'work_dev83', 'work_sm55')
# (decision, source label, run dirs, arm with the action, arm without) -- INVENTORY.md
PAIRS = [('mh2', 'dev:p1-run2', [RB / 'mh2/out/results/candidates-p1-run2' / s for s in SETS], MH2V, D),
         ('mh2', 'dev:mh2v-confirm', [RB / 'mhc/out/results/mh2v-confirm' / s for s in SETS], D, PREMH),
         ('nc2', 'dev:nc2-run2', [RB / 'nc2/out/results/neuro-c2' / s for s in SETS], NC2, D),
         ('nc2', 'dev:nc2-confirm', [RB / 'ncc/out/results/nc2-confirm' / s for s in SETS], D, PRENC),
         ('nc2', 'dev:nc2-prereg4', [RB / 'nc4b/out/results/nc2-prereg4' / s for s in SETS], NC2, D),
         ('sel', 'dev:mh2v1', [RB / 'mv1/out/results/mh2v1' / s for s in SETS], MH2V1, D)]
GEN = RB / 'm1a/out/results/meta1-a'
BUDGETS = (10.0, 10.5, 11.0, 11.5, 12.0, 13.0)
for B in BUDGETS:
    PAIRS += [('mh2', f'gen:meta1-a@{B:g}', [GEN / f'work_{B:g}'], D, NOMH),
              ('nc2', f'gen:meta1-a@{B:g}', [GEN / f'work_{B:g}'], D, PRENC),
              ('spec', f'gen:meta1-a@{B:g}', [GEN / f'work_{B:g}'], D, NOSPEC)]


def _mod(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


A = _mod(ROOT / 'experiments/META-1/analyze.py', 'meta1_analyze')


def split_of(tid):
    return 'EVAL' if int(hashlib.sha256(str(tid).encode()).hexdigest()[:8], 16) % 2 else 'FIT'


def visible_cases():
    """task id -> visible cases (bench ids: '<session>:<id>' for io files, the plain id for jsonl files)"""
    vc = {}
    for f in sorted((RB / 'benchcal/stage/data').glob('S[0-3][AB]-io.json')):
        s = f.name[:-len('-io.json')]
        for t in json.loads(f.read_text(encoding='utf-8'))['tasks']:
            vc[f'{s}:{t["id"]}'] = t['cases']
    for l in open(RB / 'ext3-data-converted/dev_native_all.jsonl', encoding='utf-8'):
        if l.strip():
            t = json.loads(l); vc[t['id']] = t['cases']
    for f in sorted((ROOT / 'experiments/SM-0/dev').glob('SM0-*-io.json')):
        s = f.name[:-len('-io.json')]
        for t in json.loads(f.read_text(encoding='utf-8'))['tasks']:
            vc[f'{s}:{t["id"]}'] = t['cases']
    for l in open(GEN / 'tasks.jsonl', encoding='utf-8'):
        if l.strip():
            t = json.loads(l); vc[t['id']] = t['cases']
    return vc


def rows(d):
    R = {}
    for f in glob.glob(str(Path(d) / 'rows-*.jsonl')):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                if 'arm' in r:
                    R[(r['arm'], r['id'])] = r
    return R


def feats(dec, t_cases, w, d, budget):
    f = A.task_features({'cases': t_cases})
    if dec in ('mh2', 'sel'):
        f += A.row_features('mh2', w, d, budget)
    elif dec in ('nc2', 'budget-retry'):
        f += [min(1.5, (w.get('units') or 0) / (budget * SCALE)), A.routed(d)]
    else:                                               # budget-up, spec: the decision precedes the solve
        f += [A.routed(d)]
    return [float(v) for v in f]


def collect(vc):
    S = []
    for dec, label, dirs, arm_a, arm_b in PAIRS:
        for d in dirs:
            R = rows(d)
            budget = float(json.loads((Path(d) / 'config.json').read_text(encoding='utf-8'))['budget'][1])
            for (arm, tid), ra in R.items():
                if arm != arm_a or (arm_b, tid) not in R or tid not in vc:
                    continue
                rb = R[(arm_b, tid)]
                app = {'mh2': bool(rb.get('found')), 'nc2': not rb.get('found'),
                       'sel': bool((rb.get('mh') or {}).get('candidates')), 'spec': A.routed(ra)}[dec]
                if not app:
                    continue
                v = (A.hv(ra) - A.hv(rb)) - (A.wrong(ra) - A.wrong(rb)) - LAMBDA * ((ra.get('units') or 0) - (rb.get('units') or 0))
                S.append({'dec': dec, 'source': label, 'task': tid, 'split': split_of(tid), 'V': v,
                          'dhv': A.hv(ra) - A.hv(rb), 'dwrong': A.wrong(ra) - A.wrong(rb), 'dunits': (ra.get('units') or 0) - (rb.get('units') or 0),
                          'x': feats(dec, vc[tid], rb, ra, budget)})
    # budget-up (generated, same Stage A run): default at B vs default at 10 s
    R10 = rows(GEN / 'work_10')
    for B in BUDGETS[1:]:
        RB_ = rows(GEN / f'work_{B:g}')
        for (arm, tid), ra in RB_.items():
            if arm != D or (D, tid) not in R10 or tid not in vc:
                continue
            rb = R10[(D, tid)]
            v = (A.hv(ra) - A.hv(rb)) - (A.wrong(ra) - A.wrong(rb)) - LAMBDA * ((ra.get('units') or 0) - (rb.get('units') or 0))
            S.append({'dec': 'budget-up', 'source': f'gen:meta1-a 10->{B:g}', 'task': tid, 'split': split_of(tid), 'V': v,
                      'dhv': A.hv(ra) - A.hv(rb), 'dwrong': A.wrong(ra) - A.wrong(rb), 'dunits': (ra.get('units') or 0) - (rb.get('units') or 0),
                      'x': feats('budget-up', vc[tid], rb, rb, 10.0)})
    # budget-retry (generated TEACH tasks): retry at 60 s after a failure at 10 s, vs stop
    sys.path.insert(0, str(ROOT / 'experiments/TEACH'))
    import families as F
    for f in sorted(glob.glob(str(ROOT / 'experiments/TEACH/results/2026-12-21/solve/rows-*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if not l.strip():
                continue
            r = json.loads(l); tr = r.get('tries') or []
            if len(tr) < 2 or tr[0]['fit']:
                continue
            _, fam, seed, k = r['id'].split(':')
            t = F.make_task(fam, int(k), int(seed))
            if t is None:
                continue
            fit60 = bool(tr[1]['fit'])
            hv = int(fit60 and bool(r.get('hidden_valid'))); wr = int(fit60 and not r.get('hidden_valid'))
            w = {'units': tr[0]['units']}
            S.append({'dec': 'budget-retry', 'source': 'gen:teach-solve', 'task': r['id'], 'split': split_of(r['id']),
                      'V': hv - wr - LAMBDA * tr[1]['units'], 'dhv': hv, 'dwrong': wr, 'dunits': tr[1]['units'],
                      'x': feats('budget-retry', t['cases'], w, {}, 10.0)})
    return S


def evaluate(ss, act):
    tot = sum(s['V'] for s in ss)
    fixed = max(tot, 0.0); oracle = sum(max(s['V'], 0.0) for s in ss)
    learned = sum(s['V'] for s in ss if act(s))
    return {'samples': len(ss), 'gains': sum(s['dhv'] > 0 for s in ss), 'losses': sum(s['dhv'] < 0 for s in ss),
            'wrong +/-': [sum(s['dwrong'] > 0 for s in ss), sum(s['dwrong'] < 0 for s in ss)],
            'mean work cost (s-eq)': round(sum(s['dunits'] for s in ss) / max(1, len(ss)) / SCALE, 3),
            'always act (sum V)': round(tot, 3), 'fixed best': round(fixed, 3), 'oracle': round(oracle, 3),
            'H': round(oracle - fixed, 3), 'R': round(learned - fixed, 3), 'acted': sum(1 for s in ss if act(s))}


def main():
    vc = visible_cases()
    S = collect(vc)
    rep = {'lambda': LAMBDA, 'decisions': {}}
    for dec in ('mh2', 'nc2', 'sel', 'budget-up', 'budget-retry', 'spec'):
        ss = [s for s in S if s['dec'] == dec]
        fit = [s for s in ss if s['split'] == 'FIT']; ev = [s for s in ss if s['split'] == 'EVAL']
        y = [s['V'] > 0 for s in fit]
        if fit and 0 < sum(y) < len(y):
            m = A.fit_logistic([s['x'] for s in fit], y)
            act = lambda s, m=m: A.apply(m, s['x']) >= 0.5
        else:                                           # one class only on FIT: the constant policy it implies
            const = bool(y and all(y))
            act = lambda s, c=const: c
        out = {'FIT': evaluate(fit, act), 'EVAL': evaluate(ev, act)}
        for grp in ('dev', 'gen'):
            sub = [s for s in ev if s['source'].startswith(grp)]
            if sub:
                out[f'EVAL {grp}'] = evaluate(sub, act)
        out['sources'] = sorted({s['source'] for s in ss})
        out['qualifies (>= 20 EVAL samples)'] = len(ev) >= 20
        rep['decisions'][dec] = out
    q = [(v['EVAL']['R'], v['EVAL']['H'], d) for d, v in rep['decisions'].items() if v['qualifies (>= 20 EVAL samples)']]
    q.sort(reverse=True)
    if q and q[0][0] > 0:
        rep['choice'] = {'decision': q[0][2], 'by': 'largest R on EVAL'}
    elif q:
        h = max(q, key=lambda t: (t[1], t[0]))
        rep['choice'] = {'decision': h[2], 'by': 'no R > 0: largest H on EVAL; the test begins with a predictor stage on generated tasks'}
    print(json.dumps(rep, indent=1))
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(rep, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
