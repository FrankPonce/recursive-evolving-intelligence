"""ASK-1 pre-test frozen verdict (experiments/ASK1-PRETEST/PLAN.md; rule written before any search result). Counts only.

    python3 -I experiments/ASK1-PRETEST/verdict_pretest.py OUT [--unit-ok 0|1]

OUT/search/rows.jsonl (pretest.py search), OUT/express/express.json (pretest.py express).
A concept is ACQUIRED AT CELL (n, b) when a majority of its case sets (2 of 3) produced a program exact on the hidden cases
at a budget <= b with n visible cases (a set's first solving budget; budgets are monotone by design, see pretest.py).
  control   E12 acquired at some cell >= 8 of 12, else INVALID (the generator or harness, not REI, is in doubt)
  GO        some single cell (n, b) has >= 4 H12 acquired: ASK-1 stage 1 goes ahead with the cheapest such cell
  SEARCH    otherwise (<= 3 H12 at every cell) and >= 6 H12 with a verified witness: search is the limit; lessons need
            more than examples (worked steps or sub-concepts)
  LANGUAGE  otherwise (<= 3 H12 at every cell) and < 6 verified witnesses: the language is the limit
Integrity: a fatal worker, any row error, or a missing (concept, set, n) job makes the run INCOMPLETE.
"""
import collections
import json
import sys
from pathlib import Path


def main():
    out = Path(sys.argv[1]); unit_ok = '--unit-ok' not in sys.argv or sys.argv[sys.argv.index('--unit-ok') + 1] == '1'
    cfg = json.loads((out / 'search' / 'config.json').read_text(encoding='utf-8'))
    status = json.loads((out / 'search' / 'status.json').read_text(encoding='utf-8'))
    rows = [json.loads(l) for l in open(out / 'search' / 'rows.jsonl', encoding='utf-8') if l.strip()]
    ex = json.loads((out / 'express' / 'express.json').read_text(encoding='utf-8'))
    errors = [r for r in rows if 'error' in r]
    first = {}                                                     # (key, set, n) -> first solving budget or None
    for r in rows:
        k = (r['key'], r['set'], r['n'])
        first.setdefault(k, None)
        if r.get('hidden_ok') and first[k] is None:
            first[k] = r['budget']
    want = {(k, s, n) for k in cfg['keys'] for s in range(cfg['sets']) for n in cfg['ns']}
    missing = want - set(first)
    if status.get('fatal') or errors or missing:
        print(f"INCOMPLETE: fatal {len(status.get('fatal') or [])}, row errors {len(errors)}, missing jobs {len(missing)}")
        return 2
    need = cfg['sets'] // 2 + 1
    group = {k: ('H12' if cfg['group_of'][k] == 'H12' else 'E12') for k in cfg['keys']}
    cells = [(n, b) for b in cfg['budgets'] for n in cfg['ns']]

    def acquired(k, n, b):
        return sum(1 for s in range(cfg['sets']) if first[(k, s, n)] is not None and first[(k, s, n)] <= b) >= need
    table = {g: {f'n={n} b={int(b)}': sum(1 for k in cfg['keys'] if group[k] == g and acquired(k, n, b)) for n, b in cells}
             for g in ('H12', 'E12')}
    acq_any = {g: sum(1 for k in cfg['keys'] if group[k] == g and any(acquired(k, n, b) for n, b in cells)) for g in ('H12', 'E12')}
    best = max(table['H12'].values()) if table['H12'] else 0
    cheapest = next((c for c in sorted(cells, key=lambda c: (c[1], c[0])) if table['H12'][f'n={c[0]} b={int(c[1])}'] >= 4), None)
    wrong = collections.Counter(group[r['key']] for r in rows if r.get('fit') and not r.get('hidden_ok'))
    wrong_only = {g: sum(1 for k in cfg['keys'] if group[k] == g and not any(acquired(k, n, b) for n, b in cells)
                         and any(r.get('fit') for r in rows if r['key'] == k)) for g in ('H12', 'E12')}
    verified = ex['H12_with_verified_witness']
    if not unit_ok:
        verdict = 'INVALID (unit gate failed)'
    elif acq_any['E12'] < 8:
        verdict = 'INVALID (positive control: E12 acquired at some cell < 8 of 12)'
    elif best >= 4:
        verdict = f'GO: ASK-1 stage 1 with n={cheapest[0]} visible cases at {int(cheapest[1])} reference s'
    elif verified >= 6:
        verdict = 'SEARCH IS THE LIMIT: lessons need more than examples (worked steps or sub-concepts)'
    else:
        verdict = 'LANGUAGE IS THE LIMIT'
    print('acquired at a cell (majority of case sets), by cell:')
    for g in ('H12', 'E12'):
        print(f'  {g}: ' + ', '.join(f'{c} {v}' for c, v in table[g].items()))
    print(f"acquired at some cell: H12 {acq_any['H12']} of 12, E12 {acq_any['E12']} of 12")
    print(f"visible-fit but hidden-wrong programs: H12 {wrong.get('H12', 0)}, E12 {wrong.get('E12', 0)}; "
          f"concepts with only wrong fits: H12 {wrong_only['H12']}, E12 {wrong_only['E12']}")
    print(f"H12 witnesses verified: {verified} of 12; sizes {ex.get('sizes_verified')}; not found {ex['H12_not_found_by_custodian']}; "
          f"failing {ex['H12_witness_fails']}")
    forms = collections.Counter()
    for r in ex['per_key'].values():
        for f, v in (r.get('forms') or {}).items():
            forms[f] += bool(v)
    print('generic operator forms the verified witnesses use (counts of concepts):', dict(forms))
    print(f'\nVERDICT: {verdict}')
    (out / 'verdict.json').write_bytes((json.dumps({'table': table, 'acquired_any': acq_any, 'best_H12_cell': best,
                                                    'cheapest_go_cell': cheapest, 'wrong_fit_programs': dict(wrong),
                                                    'wrong_fit_only_concepts': wrong_only, 'witnesses_verified': verified,
                                                    'forms': dict(forms), 'verdict': verdict}, indent=1) + '\n').encode())
    return 0


if __name__ == '__main__':
    sys.exit(main())
