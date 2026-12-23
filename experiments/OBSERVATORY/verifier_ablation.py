"""OBSERVATORY-1 P2: offline neuron and feature ablations of the MH2V verifier on recorded episodes (counts only).

    python -I experiments/OBSERVATORY/verifier_ablation.py TRACE.jsonl [TRACE2.jsonl ...] [--model rei/verifier_model.json]
Reads NEURAL_INFERENCE events (recording level DETAILED or DEEP: named input features per hypothesis). For every
episode with at least two hypotheses it recomputes the verifier's decision (keep the incumbent unless p(best) >=
p(incumbent) + margin) with: no ablation (must reproduce the recorded scores), each input feature set to its training
mean, and each hidden unit zeroed. Reports, per ablation, how many decisions change and the mean |delta p|. No hidden
test is used: decisions are compared with the verifier's own recorded decisions only.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def decide(ps, inc, margin):
    best = max(range(len(ps)), key=lambda i: (round(ps[i], 9), i == inc))
    return best if best != inc and ps[best] >= ps[inc] + margin else inc


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    mpath = sys.argv[sys.argv.index('--model') + 1] if '--model' in sys.argv else None
    if mpath in args:
        args.remove(mpath)
    from rei import verifier as VF
    model = VF.load(mpath)
    names = VF.feature_names()
    eps = []
    for p in args:
        for l in open(p, encoding='utf-8'):
            e = json.loads(l)
            if e['kind'] == 'NEURAL_INFERENCE' and all('features' in h for h in e['outputs']['hypotheses']):
                hs = e['outputs']['hypotheses']
                if len(hs) >= 2:
                    eps.append(([[h['features'][n] for n in names] for h in hs], next(i for i, h in enumerate(hs) if h['incumbent']),
                                [h['p'] for h in hs]))
    margin = model.get('margin', 0.0)
    base, repro = [], 0
    for X, inc, rec in eps:
        ps = [VF.explain(model, x)['p'] for x in X]
        repro += all(abs(a - b) < 1e-6 for a, b in zip(ps, rec))
        base.append((ps, decide(ps, inc, margin)))
    out = {'episodes': len(eps), 'reproduced_scores': repro, 'replacements_recorded': sum(d != inc for (ps, d), (_, inc, _) in zip(base, eps)),
           'features': {}, 'units': {}}

    def run(kw):
        changed, dp = 0, 0.0
        for (X, inc, _), (ps0, d0) in zip(eps, base):
            ps = [VF.explain(model, x, **kw)['p'] for x in X]
            changed += decide(ps, inc, margin) != d0
            dp += sum(abs(a - b) for a, b in zip(ps, ps0)) / len(ps)
        return {'decisions_changed': changed, 'mean_abs_dp': round(dp / max(1, len(eps)), 6)}
    for i, n in enumerate(names):
        out['features'][n] = run({'ablate_features': [i]})
    for li, L in enumerate(model['layers'][:-1]):
        for u in range(len(L['b'])):
            out['units'][f'L{li}.{u}'] = run({'ablate_units': [(li, u)]})
    top = lambda d: sorted(d.items(), key=lambda kv: (-kv[1]['decisions_changed'], -kv[1]['mean_abs_dp']))[:10]
    out['top_features'] = top(out['features']); out['top_units'] = top(out['units'])
    print(json.dumps({k: out[k] for k in ('episodes', 'reproduced_scores', 'replacements_recorded', 'top_features', 'top_units')}, indent=1))
    Path(args[0]).with_suffix('.ablation.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
