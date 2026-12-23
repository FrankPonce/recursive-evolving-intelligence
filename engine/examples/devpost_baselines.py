"""Trivial-feature baselines for judging hackathon projects (devpost-hacks).

Within each hackathon, rank projects by a feature and compute AUC against Devpost's
winner flag (0.5 = chance). Any idea judge or generator must beat these.
Note: 'winner' mostly means sponsor-track prizes, not grand prizes.
Usage: python examples/devpost_baselines.py
"""
import json
from pathlib import Path
from statistics import mean

ROWS = [json.loads(l) for l in open(Path(__file__).resolve().parents[1] / 'data/external/devpost_hacks/all_train.jsonl', encoding='utf-8')]


def auc(scores, labels):
    pos = [s for s, y in zip(scores, labels) if y]; neg = [s for s, y in zip(scores, labels) if not y]
    if not pos or not neg: return None
    wins = sum((p > q) + .5 * (p == q) for p in pos for q in neg)
    return wins / (len(pos) * len(neg))


FEATURES = {
    'description_words': lambda r: len((r['description'] or '').split()),
    'built_with_tags': lambda r: len(r['built_with'] or []),
    'has_video': lambda r: bool(r['video_link']),
    'has_readme': lambda r: bool(r['readmes']),
    'readme_chars': lambda r: sum(len(x['content'] or '') for x in (r['readmes'] or [])),
    'other_links': lambda r: len(r['other_links'] or []),
}


def main():
    events = sorted({r['hackathon'] for r in ROWS})
    table = {}
    for name, f in FEATURES.items():
        per = {}
        for e in events:
            rs = [r for r in ROWS if r['hackathon'] == e]
            a = auc([f(r) for r in rs], [r['is_winner'] for r in rs])
            if a is not None: per[e] = a
        table[name] = {'mean_auc': mean(per.values()), 'per_event': per}
    for name, v in sorted(table.items(), key=lambda x: -x[1]['mean_auc']):
        print(f"{name:18s} mean AUC {v['mean_auc']:.3f}  " + ' '.join(f"{e[:10]}={a:.2f}" for e, a in v['per_event'].items()))
    out = Path(__file__).resolve().parents[1] / 'results/devpost-baselines.json'
    out.write_text(json.dumps(table, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
