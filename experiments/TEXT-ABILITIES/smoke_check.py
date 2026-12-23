"""TEXT-ABILITIES: the gates of the smoke (toy pairs only). Exit status 1 if one fails.

    python -I smoke_check.py OUT      OUT holds toy_A_native3, toy_A_python, toy_C_native3, toy_C_python, toy_B_native3
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
SAME = ('id', 'program', 'right', 'wrong', 'via', 'units', 'exhausted')


def gates(rows):
    """[(gate, passed)] for {run name: rows}"""
    by = {k: {r['id']: r for r in v} for k, v in rows.items()}; every = [r for v in rows.values() for r in v]
    g = [('no row has an error', all(not r.get('error') for r in every)), ('no stage failed inside a solve', all(not r.get('soft_errors') for r in every)),
         ('six rows in arms A and C', all(len(by[f'toy_{a}_{b}']) == 6 for a in 'AC' for b in ('native3', 'python')))]
    if not all(ok for _, ok in g): return g
    c = by['toy_C_native3']; back = [r['inside'] for r in c.values()]
    g += [('arm C runs natively: text layer, kernel and search', all(x[k] == 'native3' for x in back for k in ('text_layer', 'kernel', 'search'))),
          ('the Python runs are Python', all(r['inside'][k] == 'python' for a in 'AC' for r in by[f'toy_{a}_python'].values() for k in ('text_layer', 'kernel', 'search'))),
          ('the constant is installed for its pair only', all(r['inside']['constants'] == (r['pair'] == 'toy2') for r in c.values()) and all(r['inside']['constants'] == 0 for r in by['toy_A_native3'].values())),
          ('arm C solves the constant toy with the constant', c['toy2-test']['right'] and 'd_kt6b78' in c['toy2-test']['program']),
          ('the easy toys are solved', all(by[f'toy_{a}_native3'][i]['right'] for a in 'AC' for i in ('toy1-test', 'toy1-control', 'toy2-control', 'toy3-control')))]
    g += [(f'arm {a}: native and Python give the same programs and work', all({k: x.get(k) for k in SAME} == {k: by[f'toy_{a}_python'][i].get(k) for k in SAME} for i, x in by[f'toy_{a}_native3'].items())) for a in 'AC']
    gap = {i for i, r in by['toy_A_native3'].items() if r['role'] == 'test' and not r['right']}
    return g + [('arm B runs exactly the gaps of arm A', set(by['toy_B_native3']) == gap and bool(gap))]


def main():
    from run import read_rows
    out = Path(sys.argv[1]); names = [f'toy_{a}_{b}' for a in 'AC' for b in ('native3', 'python')] + ['toy_B_native3']
    rows = {n: read_rows(out / n) for n in names}; g = gates(rows)
    for r in rows['toy_C_native3']: print('arm C', r['id'], r.get('inside'), 'right:', r.get('right'), 'via:', r.get('via'))
    for name, ok in g: print('PASS' if ok else 'FAIL', name)
    (out / 'smoke_gates.json').write_text(json.dumps(dict(g), indent=1), encoding='utf-8')
    return 0 if all(ok for _, ok in g) else 1


if __name__ == '__main__':
    sys.exit(main())
