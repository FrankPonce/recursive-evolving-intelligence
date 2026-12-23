"""PREREG_EXT2 readings (written after the REI run, before Qwen's result; implements the preregistered readings exactly).

  python examples/ext2_analyze.py
Reads results/ext2-rei-2026-12-07/rows.jsonl, results/ext2-qwen-2026-12-07/rows.jsonl, results/ext2-material/round2/meta.json,
and the visible cases of data/ext2/evaluation (for the evidence guard only). Writes results/ext2-2026-12-07/analysis.json.
"""
import collections
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo import evidence  # noqa: E402

REI, QWEN = ROOT / 'results' / 'ext2-rei-2026-12-07', ROOT / 'results' / 'ext2-qwen-2026-12-07'
META = json.loads((ROOT / 'results' / 'ext2-material' / 'round2' / 'meta.json').read_text())['tasks']
PRIMARY = 'BESTD-v2'; EXAMINED = 20 * 12000


def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def pair(A, B):
    g, l = sorted(A - B), sorted(B - A); return {'gains': g, 'losses': l, 'n_gains': len(g), 'n_losses': len(l), 'p': mcnemar(len(g), len(l))}


def main():
    rows = [json.loads(l) for l in (REI / 'rows.jsonl').open()]; ids = sorted({r['task'] for r in rows})
    arms = list(dict.fromkeys(r['arm'] for r in rows)); S = {a: {r['task'] for r in rows if r['arm'] == a and r['hidden_valid']} for a in arms}
    q = [json.loads(l) for l in (QWEN / 'rows.jsonl').open()] if (QWEN / 'rows.jsonl').exists() else []
    if q: S['qwen3:4b'] = {r['task'] for r in q if r['hidden_valid']}
    out = {'tasks': len(ids), 'solved': {a: len(s) for a, s in S.items()},
           'visible_only': {a: sum(r['found'] is not None and not r['hidden_valid'] for r in rows if r['arm'] == a) for a in arms},
           'rei_cpu_s': {a: round(sum(r['cpu'] for r in rows if r['arm'] == a), 1) for a in arms}}
    if q:
        out['visible_only']['qwen3:4b'] = sum(r['visible_only'] for r in q)
        out['qwen_cost'] = {'wall_s_summed': round(sum(r['wall'] for r in q), 1), 'tokens': sum(r['tokens'] for r in q),
                            'attempts': dict(collections.Counter(r['attempts'] for r in q if r['hidden_valid']))}
        R, Q = S[PRIMARY], S['qwen3:4b']
        out['R1_rei_vs_qwen'] = dict(pair(R, Q), both=len(R & Q), union=len(R | Q))
    out['R2_rei_vs_plain'] = dict(pair(S[PRIMARY], S['P'])); r2 = out['R2_rei_vs_plain']; r2['supported'] = r2['n_gains'] > r2['n_losses'] and r2['p'] < 0.05
    out['R3_memory'] = pair(S[PRIMARY], S['BESTDNM-v2'])
    fam, tier = collections.defaultdict(dict), collections.defaultdict(dict)
    for a, s in S.items():
        for k, d in (('family', fam), ('tier', tier)):
            c = collections.Counter(META[t][k] for t in s)
            for key in {META[t][k] for t in ids}: d[key][a] = c.get(key, 0)
    out['R4_by_family'] = {k: dict(v, tasks=sum(META[t]['family'] == k for t in ids)) for k, v in fam.items()}
    out['R4_by_tier'] = {k: dict(v, tasks=sum(META[t]['tier'] == k for t in ids)) for k, v in tier.items()}
    flag = collections.Counter()
    for r in rows:
        if r['arm'] != PRIMARY or r['found'] is None: continue
        vis = json.loads((ROOT / 'data' / 'ext2' / 'evaluation' / f"{r['task']}.json").read_text())['visible']
        conf = evidence.accept(vis, EXAMINED); flag[('confident' if conf else 'not_confident', 'right' if r['hidden_valid'] else 'wrong')] += 1
    out['R5_confidence_flag'] = {f'{a}_{b}': n for (a, b), n in flag.items()}
    (ROOT / 'results' / 'ext2-2026-12-07' / 'analysis.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if not k.startswith('R4')}, indent=1, default=str)[:3000])
    order = list(S)
    for name, d in (('family', out['R4_by_family']), ('tier', out['R4_by_tier'])):
        print(f'\nby {name}: ' + ' | '.join(order))
        for k in sorted(d): print(f"  {k[:34]:34s} ({d[k]['tasks']:2d}) " + ' '.join(f'{d[k].get(a, 0):3d}' for a in order))


if __name__ == '__main__':
    main()
