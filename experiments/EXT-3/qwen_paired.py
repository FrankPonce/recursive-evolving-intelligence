"""EXT-3: today's REI against Qwen3.5-2B, paired by task id, from saved rows only (QWEN_PAIRED.md).

    python -I qwen_paired.py REI_RUN_DIR[,REI_RUN_DIR...] ARM QWEN_JSON[,QWEN_JSON...] > results/qwen_paired.json
Scored: the tasks with hidden cases (Qwen's hidden_pass is not null). Refuses runs whose task ids differ."""
import glob, json, sys
from math import comb
from pathlib import Path


def rei_rows(d, arm):
    R = {}
    for f in sorted(glob.glob(str(Path(d) / 'rows-*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            r = json.loads(l)
            if r['arm'] == arm:
                assert r['id'] not in R, f"{r['id']} twice in {d}"
                R[r['id']] = r
    return R


def main():
    runs, arm, qwens = sys.argv[1].split(','), sys.argv[2], sys.argv[3].split(','); out = {'arm': arm, 'comparisons': []}
    for qf in qwens:
        q = json.load(open(qf, encoding='utf-8')); Q = {r['id']: r for r in q['rows']}
        scored = {i for i, r in Q.items() if r['hidden_pass'] is not None}; qs = {i for i in scored if Q[i]['hidden_pass']}
        for d in runs:
            R = rei_rows(d, arm)
            if set(R) != set(Q): sys.exit(f'task ids differ: {d} and {qf}')
            rs = {i for i in scored if R[i].get('hidden_kernel') is True}; a, b = len(rs - qs), len(qs - rs)
            p = min(1.0, 2 * sum(comb(a + b, x) for x in range(max(a, b), a + b + 1)) / 2 ** (a + b)) if a + b else 1.0
            out['comparisons'].append({
                'qwen': Path(qf).stem, 'max_tokens': q['config']['max_tokens'], 'rei_run': Path(d).name, 'tasks': len(Q), 'scored': len(scored),
                'rei': len(rs), 'qwen_solved': len(qs), 'both': len(rs & qs), 'rei_only': a, 'qwen_only': b, 'neither': len(scored - rs - qs),
                'sign_test_p_two_sided': round(p, 4),
                'rei_wrong_fits': sum(R[i].get('fit') is True and R[i].get('hidden_kernel') is False for i in scored),
                'qwen_visible_pass_hidden_fail': sum(bool(Q[i]['visible_pass']) and not Q[i]['hidden_pass'] for i in scored),
                'by_source': {s: [sum(i.split('/')[0] == s for i in x) for x in (scored, rs, qs)] for s in sorted({i.split('/')[0] for i in scored})}})
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
