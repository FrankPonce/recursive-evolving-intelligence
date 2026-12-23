"""Retrospective usefulness of G3's priors (docs/INVENTION_ENGINE.md 52.6, added analyses). Evaluator-side: rebuilds G3's
judging tasks and priors deterministically from a finished G3 run, runs every single prior on every judging task at the
same C (uniform is taken from the G3 run's G0 rows), and reports selection accuracy and confident wrong picks.

  python examples/guidance_g3_usefulness.py G3_RUN_DIR [--cands 200000] [--workers 5] [--strict strict-v1] [--seed 5300]
"""
import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import guidance  # noqa: E402
import guidance_g3 as G  # noqa: E402
import guidance_r1 as R1  # noqa: E402
import math  # noqa: E402


def agreement(exp_rows, f):
    X = [r['features'] for r in exp_rows]; S = [r['source'] for r in exp_rows]
    mu = [sum(c) / len(c) for c in zip(*X)]; sd = [max(1e-6, math.sqrt(sum((x - m) ** 2 for x in c) / len(c))) for c, m in zip(zip(*X), mu)]
    Z = [[(x - m) / s for x, m, s in zip(v, mu, sd)] for v in X]; z = [(x - m) / s for x, m, s in zip(f, mu, sd)]
    nn = sorted(range(len(Z)), key=lambda i: sum((a - b) ** 2 for a, b in zip(z, Z[i])))[:5]
    top = max(set(S[i] for i in nn), key=lambda s: sum(S[i] == s for i in nn)); return top, sum(S[i] == top for i in nn)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('run'); ap.add_argument('--cands', type=int, default=200000)
    ap.add_argument('--workers', type=int, default=5); ap.add_argument('--strict', default='strict-v1'); ap.add_argument('--seed', type=int, default=5300)
    ap.add_argument('--smoke', action='store_true')
    a = ap.parse_args(); run = Path(a.run)
    if a.smoke: G.N_EXP, G.N_JUDGE = 6, 3
    rows = [json.loads(x) for x in (run / 'rows.jsonl').read_text().splitlines()]
    er = [r for r in rows if r['phase'] == 'experience']; jr = [r for r in rows if r['phase'] == 'judge']
    enc = lambda adj: {json.dumps(list(k)): v for k, v in adj.items()}
    priors = {s: enc(guidance.fit_context([r['found'] for r in er if r['source'] == s and r['found'] is not None])) for s in G.EXPERIENCED}
    _exp, judge = G.build(a.seed); judge += G.rule_tasks()[:(3 if a.smoke else None)]
    jobs = [(f'P_{s}', dict(t, family=t['source'], kind=t['source']), a.cands, {}, priors[s], a.strict) for t in judge for s in G.EXPERIENCED]
    with Pool(a.workers) as pool: pr = pool.map(R1.solve, jobs, chunksize=1)
    ok = {}
    for r in pr: ok[(r['task'], r['arm'][2:])] = r['hidden_valid']
    for r in jr:
        if r['arm'] == 'G0': ok[(r['task'], 'uniform')] = r['hidden_valid']
        if r['arm'] == 'G3-count': ok[(r['task'], 'G3')] = r['hidden_valid']
    opts = list(G.EXPERIENCED) + ['uniform']; res = {'tasks': len(judge), 'by_group': {}}
    groups = {'in-distribution': set(G.EXPERIENCED), 'HO (withheld)': {'HO'}, 'RULE (diagnostic)': {'RULE'}}
    for g, ss in groups.items():
        T = [t for t in judge if t['source'] in ss]; solvable = [t for t in T if any(ok[(t['id'], o)] for o in opts)]
        conf_wrong = []; acc = 0
        for t in solvable:
            pick, agree = agreement(er, G.features(t['cases'])); chosen = pick if agree >= 4 else 'uniform'
            acc += ok[(t['id'], chosen)]
            if agree >= 4 and not ok[(t['id'], chosen)]: conf_wrong.append({'task': t['id'], 'pick': pick, 'agreement': agree, 'solved_by': [o for o in opts if ok[(t['id'], o)]]})
        res['by_group'][g] = {'tasks': len(T), 'solvable_by_some_option': len(solvable), 'single_option_solves': {o: sum(ok[(t['id'], o)] for t in T) for o in opts},
                              'oracle_best_option': len(solvable), 'selection_accuracy_on_solvable': round(acc / len(solvable), 3) if solvable else None,
                              'confident_wrong_picks': len(conf_wrong), 'examples': conf_wrong[:8]}
    (run / 'usefulness.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
