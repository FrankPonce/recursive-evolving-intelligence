"""Determinism replicate comparison (LANG-2b prereg section 6): two CPS-FULL arm outputs must be identical per concept in
every deterministic field (per allowance: visible fit, hidden validity, charged units, contamination, route).

    py -3.12 -I compare_runs.py FIRST.jsonl REPLICATE.jsonl [FIRST2.jsonl REPLICATE2.jsonl ...]
"""
import json
import sys


def load(p):
    out = {}
    for l in open(p, encoding='utf-8'):
        r = json.loads(l)
        if 'scales' in r:
            out[r['id']] = {sc: {k: v.get(k) for k in ('fit', 'hidden_ok', 'units', 'contaminated', 'via')}
                            for sc, v in sorted(r['scales'].items())}
        elif 'error' in r or 'note' in r:
            out[r.get('id')] = {'non-result': 'error' if 'error' in r else 'note'}
    return out


def main():
    args = sys.argv[1:]
    total = diff = 0
    for a, b in zip(args[::2], args[1::2]):
        x, y = load(a), load(b)
        ids = sorted(set(x) | set(y), key=str)
        d = [i for i in ids if x.get(i) != y.get(i)]
        total += len(ids); diff += len(d)
        print(f'{a} vs {b}: {len(ids)} concepts, {len(d)} differ' + (f' (first: {d[0]})' if d else ''))
    print('DETERMINISM REPLICATE:', 'IDENTICAL' if diff == 0 and total else 'DIFFERENT')
    sys.exit(0 if diff == 0 and total else 1)


if __name__ == '__main__':
    main()
