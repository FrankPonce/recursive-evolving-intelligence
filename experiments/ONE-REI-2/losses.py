"""ONE-REI-2, descriptive (after the result; not part of the rule): of the rows LL solves and ONE does not, which knowledge
LL's solve used. From the saved rows only (LL: cascade.py rows; ONE / ONE-OFF: run.py rows); counts only.

    python -I experiments/ONE-REI-2/losses.py RESULTS_DIR      (RESULTS_DIR holds ll/ and one/)
Categories, from LL's row: 'stored memory' (the program calls a stored procedural memory d_m...), else 'library entry'
(it calls a library entry d_l...), else 'neither'. Per phase: learn, cold, L3, control. Also LL's route (via) and
LIB-BOUND phase for the L3 rows, and how ONE and ONE-OFF ended on them.
"""
import collections
import glob
import json
import sys
from pathlib import Path


def load(p):
    with open(p, encoding='utf-8') as fh:
        return [json.loads(l) for l in fh if l.strip()]


def main(d):
    d = Path(d); key = lambda r: (r['si'], r['phase'], r['task_id'])
    rows = collections.defaultdict(collections.Counter); tasks = collections.defaultdict(set)
    l3 = {'LL route': collections.Counter(), 'LL LIB-BOUND phase': collections.Counter(), 'ONE': collections.Counter(), 'ONE-OFF': collections.Counter()}
    for p in sorted(glob.glob(str(d / 'll' / 'FIXED__*.jsonl'))):
        s = Path(p).name.split('__', 1)[1]
        one = {key(r): r for r in load(d / 'one' / f'ONE__{s}') if r['kind'] == 'solve'}
        off = {key(r): r for r in load(d / 'one' / f'ONE-OFF__{s}') if r['kind'] == 'solve'}
        for r in load(p):
            if r['kind'] != 'solve' or not r['hidden_ok'] or one[key(r)]['hidden_ok']:
                continue
            ph = r['phase'] if r['phase'] != 'eval' else ('L3' if r['level'] == 3 else 'control')
            cat = 'stored memory' if r.get('memories') else 'library entry' if r.get('library') else 'neither'
            for g in (ph, 'all'):
                rows[g][cat] += 1; tasks[(g, cat)].add(r['task_id']); tasks[(g, '*')].add(r['task_id'])
            if ph == 'L3':
                o, f = one[key(r)], off[key(r)]
                l3['LL route'][r.get('via')] += 1; l3['LL LIB-BOUND phase'][str((r.get('libbound') or {}).get('outcome'))] += 1
                l3['ONE']['wrong' if o['fit'] else 'none'] += 1
                l3['ONE-OFF']['right' if f['hidden_ok'] else 'wrong' if f['fit'] else 'none'] += 1
    out = {g: {'rows': sum(c.values()), 'distinct tasks': len(tasks[(g, '*')]),
               'by knowledge (rows, distinct tasks)': {k: [v, len(tasks[(g, k)])] for k, v in sorted(c.items())}} for g, c in rows.items()}
    out['L3 detail (rows)'] = {k: dict(v) for k, v in l3.items()}
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
