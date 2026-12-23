"""G3: task-conditioned recognition over a portfolio of priors (docs/INVENTION_ENGINE.md 52.6).

Sources: CA2 generator tasks and tasks whose targets are left-hand sides of 51's certified laws (NUM, LIST2, COND, HO).
Experience: 40 tasks per source in CA2, NUM, LIST2, COND (HO withheld), solved by G0. Priors: one contextual grammar
per source plus a global one. G3-count: 5 nearest experience tasks on visible-case features; >= 4 of one source ->
that source's prior, else uniform. Arms: G0, G2-ALL, G3-count, SPLIT, G0-2x. Judging: 30 per experienced source, 30 HO,
Rule et al.'s 50 development tasks (diagnostic).

  python examples/guidance_g3.py OUT_DIR [--cands 200000] [--workers 5] [--strict strict-v1] [--seed 5300]
"""
import argparse
import json
import math
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import folds, guidance  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402
import ca2_diag  # noqa: E402
import guidance_r1 as R1  # noqa: E402

LAW_SOURCES = ('NUM', 'LIST2', 'COND', 'HO'); EXPERIENCED = ('CA2', 'NUM', 'LIST2', 'COND'); N_EXP, N_JUDGE = 40, 30


def law_tasks(fam, seed, n):
    laws = json.loads((ROOT / 'results' / 'law-mine2-2026-12-06' / f'{fam}.json').read_text())['certified']
    rng = random.Random(seed); rng.shuffle(laws); out, seen = [], set()
    for i, (lhs, _rhs) in enumerate(laws):
        t = ca2_diag.make_task(f'{fam}{i}', lhs, rng)
        if t is None: continue
        sig = dump([c['output'] for c in t['cases'] + t['hidden']])
        if sig in seen: continue                                              # one task per behaviour
        seen.add(sig); out.append({'id': f'{fam}:{i}', 'source': fam, 'cases': t['cases'], 'hidden': t['hidden']})
        if len(out) == n: break
    return out


def ca2_tasks(seeds, n):
    out = []
    for sd in seeds:
        _, train, related, unrelated = ca2_diag.generate(sd, 8, 8)
        for t in train + related + unrelated: out.append({'id': f'CA2:s{sd}:{t["id"]}', 'source': 'CA2', 'cases': t['cases'], 'hidden': t['hidden']})
    random.Random(seeds[0]).shuffle(out); return out[:n]


def build(seed):
    sub = R1.substrate(); tasks = {}
    with _ctx(sub), folds.installed():
        for fam in LAW_SOURCES:
            ts = law_tasks(fam, seed, N_EXP + N_JUDGE); tasks[fam] = ts
    tasks['CA2'] = ca2_tasks(list(range(seed + 1, seed + 6)), N_EXP + N_JUDGE)
    exp = [t for s in EXPERIENCED for t in tasks[s][:N_EXP]]
    judge = [t for s in EXPERIENCED for t in tasks[s][N_EXP:N_EXP + N_JUDGE]] + tasks['HO'][:N_JUDGE]
    return exp, judge


def rule_tasks():
    out = []
    for f in sorted((ROOT / 'data' / 'rule-sanitized' / 'development').glob('c*.json')):
        t = json.loads(f.read_text()); out.append({'id': f'RULE:{t["id"]}', 'source': 'RULE', 'cases': t['visible'], 'hidden': t['hidden']})
    return out


def features(cases):
    """Visible cases only. Numbers are capped so one huge value cannot dominate the distance."""
    def ln(v): return len(v) if isinstance(v, list) else -1
    def num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)
    ins = [c['input'] for c in cases]; outs = [c['output'] for c in cases]
    flat = lambda vs: [x for v in vs if isinstance(v, list) for x in v if num(x)]
    fi, fo = flat(ins), flat(outs)
    sub = all(isinstance(o, list) and isinstance(i, list) and all(x in i for x in o) for i, o in zip(ins, outs))
    clip = lambda x: max(-50.0, min(50.0, float(x)))
    return [float(all(isinstance(o, list) for o in outs)), float(all(num(o) for o in outs)),
            clip(sum(ln(i) for i in ins) / len(ins)), clip(sum(ln(o) for o in outs) / len(outs)),
            clip((sum(ln(o) for o in outs) + 1) / (sum(ln(i) for i in ins) + 1)),
            clip(max(fi) if fi else 0), clip(max(fo) if fo else (max(o for o in outs if num(o)) if any(num(o) for o in outs) else 0)),
            float(sub), float(len({dump(o) for o in outs}) == 1),
            float(any(isinstance(x, list) for i in ins if isinstance(i, list) for x in i))]


def selector(exp_rows):
    X = [r['features'] for r in exp_rows]; S = [r['source'] for r in exp_rows]
    mu = [sum(c) / len(c) for c in zip(*X)]; sd = [max(1e-6, math.sqrt(sum((x - m) ** 2 for x in c) / len(c))) for c, m in zip(zip(*X), mu)]
    Z = [[(x - m) / s for x, m, s in zip(v, mu, sd)] for v in X]
    def choose(f):
        z = [(x - m) / s for x, m, s in zip(f, mu, sd)]
        nn = sorted(range(len(Z)), key=lambda i: sum((a - b) ** 2 for a, b in zip(z, Z[i])))[:5]
        top = max(set(S[i] for i in nn), key=lambda s: sum(S[i] == s for i in nn))
        return top if sum(S[i] == top for i in nn) >= 4 else None
    return choose


def split_job(job):
    """SPLIT: C divided equally between uniform and each prior, run one after another; first visible fit wins."""
    t, cands, priors, strict = job; parts = [('G0', {})] + sorted(priors.items()); share = cands // len(parts); gen = cpu = 0
    for name, adj in parts:
        r = R1.solve(('SPLIT', dict(t, family=t['source'], kind=t['source']), share, {}, adj, strict))
        gen += r['generated']; cpu += r['cpu']
        if r['found'] is not None: return dict(r, generated=gen, cpu=round(cpu, 3), via=name)
    return dict(r, generated=gen, cpu=round(cpu, 3), via=None)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--cands', type=int, default=200000)
    ap.add_argument('--workers', type=int, default=5); ap.add_argument('--strict', default='strict-v1'); ap.add_argument('--seed', type=int, default=5300)
    ap.add_argument('--smoke', action='store_true')
    a = ap.parse_args()
    global N_EXP, N_JUDGE
    if a.smoke: N_EXP, N_JUDGE = 6, 3
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    exp, judge = build(a.seed); judge += rule_tasks()[:(3 if a.smoke else None)]
    J = lambda arm, t, c, adj: (arm, dict(t, family=t['source'], kind=t['source']), c, {}, adj, a.strict)
    with Pool(a.workers) as pool:
        er = pool.map(R1.solve, [J('G0', t, a.cands, {}) for t in exp], chunksize=1)
        for r, t in zip(er, exp): r['source'] = t['source']; r['features'] = features(t['cases'])
        c0 = time.process_time()
        enc = lambda adj: {json.dumps(list(k)): v for k, v in adj.items()}
        priors = {s: enc(guidance.fit_context([r['found'] for r in er if r['source'] == s and r['found'] is not None])) for s in EXPERIENCED}
        p_all = enc(guidance.fit_context([r['found'] for r in er if r['found'] is not None])); choose = selector(er)
        picks = {t['id']: choose(features(t['cases'])) for t in judge}; sel_cpu = time.process_time() - c0
        jobs = []
        for t in judge:
            jobs += [J('G0', t, a.cands, {}), J('G2-ALL', t, a.cands, p_all), J('G0-2x', t, 2 * a.cands, {})]
            jobs.append(J('G3-count', t, a.cands, priors[picks[t['id']]] if picks[t['id']] else {}))
        rows = pool.map(R1.solve, jobs, chunksize=1)
        rows += [dict(r, arm='SPLIT') for r in pool.map(split_job, [(t, a.cands, priors, a.strict) for t in judge], chunksize=1)]
    src = {t['id']: t['source'] for t in judge}
    with (out / 'rows.jsonl').open('w') as f:
        for r in er: f.write(json.dumps(dict(r, phase='experience')) + '\n')
        for r in rows: f.write(json.dumps(dict(r, phase='judge', source=src[r['task']], pick=picks[r['task']])) + '\n')
    groups = {'in-distribution': set(EXPERIENCED), 'HO (withheld)': {'HO'}, 'RULE (diagnostic)': {'RULE'}}
    arms = ('G0', 'G2-ALL', 'G3-count', 'SPLIT', 'G0-2x'); tab = {}
    for arm in arms:
        R = [r for r in rows if r['arm'] == arm]
        tab[arm] = {g: sum(r['hidden_valid'] for r in R if src[r['task']] in ss) for g, ss in groups.items()}
        tab[arm]['by_source'] = {s: sum(r['hidden_valid'] for r in R if src[r['task']] == s) for s in EXPERIENCED + ('HO', 'RULE')}
        tab[arm]['cpu'] = round(sum(r['cpu'] for r in R), 1); tab[arm]['visible_only'] = sum(r['found'] is not None and not r['hidden_valid'] for r in R)
    t3, t2, t0, ts = tab['G3-count'], tab['G2-ALL'], tab['G0'], tab['SPLIT']
    reading = {'1_in_distribution_within_5pct_of_G2': t3['in-distribution'] >= 0.95 * t2['in-distribution'],
               '2_no_negative_transfer': t3['HO (withheld)'] >= t0['HO (withheld)'] - 2 and t3['RULE (diagnostic)'] >= t0['RULE (diagnostic)'] - 2,
               '3_selection_adds_value': (t3['HO (withheld)'] + t3['RULE (diagnostic)']) - (t2['HO (withheld)'] + t2['RULE (diagnostic)']) >= 3
                                          or sum(t3[g] for g in groups) > sum(ts[g] for g in groups)}
    pick_counts = {}
    for t in judge: k = (t['source'], picks[t['id']] or 'uniform'); pick_counts[f'{k[0]}->{k[1]}'] = pick_counts.get(f'{k[0]}->{k[1]}', 0) + 1
    summ = {'design': 'docs/INVENTION_ENGINE.md 52.6', 'experience': {s: {'tasks': sum(1 for r in er if r['source'] == s), 'fit_visible': sum(1 for r in er if r['source'] == s and r['found'] is not None)} for s in EXPERIENCED},
            'judge_tasks': {g: sum(1 for t in judge if t['source'] in ss) for g, ss in groups.items()}, 'selector_cpu': round(sel_cpu, 3),
            'picks': pick_counts, 'arms': tab, 'reading': reading,
            'stamp': R1.pulsar.stamp(a.seed, {'cands': a.cands, 'workers': a.workers, 'strict': a.strict})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
