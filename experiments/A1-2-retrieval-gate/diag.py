"""A1-2 development diagnosis: runs X (and Y) as frozen in BABEL-4 on a DEVELOPMENT set and explains every failure.

    D:/venvs/babel2/Scripts/python.exe experiments/A1-2-retrieval-gate/diag.py D:/automata-eval/babel-dev/babel-dev-sonnet-v1.jsonl

Development only (the item texts are printed). Never run it on a held-out file.
"""
import json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as HN  # noqa: E402
B2, R, IR = HN.B2, HN.R, HN.IR


def diff(a, b):
    """Which IR fields differ between candidate a and gold b."""
    if a is None or b is None:
        return ['none']
    out = []
    for k in ('op', 'quant'):
        if a[k] != b[k]: out.append(k)
    for k in ('select', 'exclude'):
        if sorted(map(tuple, a[k])) != sorted(map(tuple, b[k])): out.append(k)
    if (a.get('dest') or {}) != (b.get('dest') or {}): out.append('dest')
    return out


def main():
    items = HN.load_items(sys.argv[1]); which = sys.argv[2] if len(sys.argv) > 2 else 'x'
    S = HN.System(); v = S.verifier(which); th = S.theta[which]
    agg, miss_fields, rows = Counter(), Counter(), []
    for it in items:
        gold = HN.gold_of(it); t, toks, cands = S.candidates(it['text'], which)
        ir, dec, p, _ = B2.decide(v.proba, t, toks, cands, th)
        j, _ = S.judge(ir, dec, gold)
        gin = gold is not None and R.canon_key(gold) in cands
        agg[j] += 1; agg['gold-act'] += gold is not None; agg['gold in candidates'] += gin
        near = None
        if gold is not None and not gin:
            near = min((diff(c, gold) for c in cands.values() if c is not None), key=len, default=['none'])
            miss_fields[' + '.join(near)] += 1
        rows.append({'id': it['id'], 'cat': it['category'], 'text': it['text'], 'outcome': j, 'gold_in': gin, 'p': round(p, 3),
                     'n_cands': len(cands), 'nearest_diff': near, 'chosen_diff': diff(ir, gold) if j == 'wrong action' else None})
    print(json.dumps({'which': which, 'theta': th, 'agg': agg, 'retrieval misses by nearest diff': miss_fields.most_common()}, indent=1))
    out = Path('D:/automata-eval/babel/a1-2-cache') / f'diag-{Path(sys.argv[1]).stem}-{which}.jsonl'
    out.write_text('\n'.join(json.dumps(r) for r in rows)); print('rows ->', out)


if __name__ == '__main__':
    main()
