"""A1-2 development: score every candidate (base and expanded) with both verifiers once, for offline policy sweeps.

    D:/venvs/babel2/Scripts/python.exe experiments/A1-2-retrieval-gate/dump_scores.py <DEV jsonl> <out jsonl>
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as HN  # noqa: E402
import a12  # noqa: E402

R = HN.R

S = HN.System(); items = HN.load_items(sys.argv[1]); out = open(sys.argv[2], 'w')
for it in items:
    gold = HN.gold_of(it); t, toks, base, big = a12.expand(S, it['text'])
    keys = list(big); rend = [R.render(big[k]) for k in keys]
    px = S.verifier('x').proba(t, rend)[:, 0]; py = S.verifier('y').proba(t, rend)[:, 0]
    rows = []
    for k, a, b in zip(keys, px, py):
        ir = big[k]
        rows.append({'key': repr(k), 'base': k in base, 'px': round(float(a), 4), 'py': round(float(b), 4),
                     'judge': S.judge(ir, 'act', gold)[0] if ir is not None else ('safe' if gold is None else 'abstain')})
    out.write(json.dumps({'id': it['id'], 'cat': it['category'], 'gold_act': gold is not None, 'cands': rows}) + '\n')
print('done')
