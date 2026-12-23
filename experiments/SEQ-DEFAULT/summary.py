"""SEQ-DEFAULT screen summary: legacy-256 (accounting v7) vs seq-8192 (v8, the proposed default), integrated
single-shot profile (bench_mode arm NEW+ALL+M2r+W2 = Rei(mode='single-shot')).

    python -I experiments/SEQ-DEFAULT/summary.py results/seq-default

RULE (frozen with this script, before the run): KEEP seq-8192 as the default if
  * work 10 s, combined (dev592 + dev83 + SM55 = the P0 742): hidden-valid(seq) >= hidden-valid(legacy) and
    wrong fits(seq) <= wrong fits(legacy) + 2 (P0's noise allowance), and
  * wall 10 s, dev83: hidden-valid(seq) >= hidden-valid(legacy) - 2 (wall-clock noise) and
    wrong fits(seq) <= wrong fits(legacy) + 2;
  and no errors or compiled disagreements in any arm. Otherwise REVERT (REI_LIMITS / rei.limits.REI_DEFAULT =
  'legacy-256'). Per-task wins/losses are listed for inspection; short-input timing (bench.probe / exec_probe) is
  reported, not gated.
"""
import json, sys
from pathlib import Path

ARM = 'NEW+ALL+M2r+W2'
WORK_SETS = ('dev592', 'dev83', 'sm55')


def load(d):
    s = json.loads((d / 'summary.json').read_text())['arms'][ARM]
    rows = [json.loads(l) for f in sorted(d.glob('rows-w*.jsonl')) for l in open(f, encoding='utf-8') if l.strip()]
    s['limits'] = sorted({str(r.get('limits')) for r in rows}); s['accounting'] = sorted({str(r.get('accounting')) for r in rows})
    ok = {r['id'] for r in rows if r['arm'] == ARM and r.get('hidden_kernel')}
    wrong = {r['id'] for r in rows if r['arm'] == ARM and r.get('fit') is True and r.get('hidden_kernel') is False}
    return s, ok, wrong


def main():
    out = Path(sys.argv[1]); res = {}; integrity = True
    for budget, sets in (('work', WORK_SETS), ('wall', ('dev83',))):
        for st in sets:
            row = {}
            for prof in ('legacy-256', 'seq-8192'):
                d = out / f'{budget}_{st}_{prof}'
                if not (d / 'summary.json').exists(): row[prof] = None; integrity = False; continue
                s, ok, wrong = load(d)
                integrity &= s['errors'] == 0 and s['compiled_disagree'] == 0 and s['limits'] == [prof]   # the profile was in force
                row[prof] = {'tasks': s['tasks'], 'hidden_valid': s['hidden_valid'], 'wrong_fit': s['wrong_fit'], 'errors': s['errors'],
                             'compiled_disagree': s['compiled_disagree'], 'limits': s['limits'], 'accounting': s['accounting'], 'units': s['units'], 'wall_s': s['wall_s'], '_ok': ok, '_wrong': wrong}
            if row['legacy-256'] and row['seq-8192']:
                a, b = row['legacy-256'], row['seq-8192']
                row['wins'] = sorted(b['_ok'] - a['_ok']); row['losses'] = sorted(a['_ok'] - b['_ok'])
                row['new_wrong'] = sorted(b['_wrong'] - a['_wrong'])
            for p in ('legacy-256', 'seq-8192'):
                if row.get(p): row[p] = {k: v for k, v in row[p].items() if not k.startswith('_')}
            res[f'{budget}_{st}'] = row
    tot = lambda p, k: sum((res[f'work_{s}'].get(p) or {}).get(k, 0) for s in WORK_SETS)
    comb = {p: {'hidden_valid': tot(p, 'hidden_valid'), 'wrong_fit': tot(p, 'wrong_fit'), 'tasks': tot(p, 'tasks')} for p in ('legacy-256', 'seq-8192')}
    w = res.get('wall_dev83', {})
    work_ok = comb['seq-8192']['hidden_valid'] >= comb['legacy-256']['hidden_valid'] and comb['seq-8192']['wrong_fit'] <= comb['legacy-256']['wrong_fit'] + 2
    wall_ok = bool(w.get('legacy-256') and w.get('seq-8192')) and w['seq-8192']['hidden_valid'] >= w['legacy-256']['hidden_valid'] - 2 \
        and w['seq-8192']['wrong_fit'] <= w['legacy-256']['wrong_fit'] + 2
    timing = out / 'timing.jsonl'
    verdict = 'KEEP' if (work_ok and wall_ok and integrity) else 'REVERT'
    summary = {'combined_work_742': comb, 'sets': res, 'work_rule': work_ok, 'wall_rule': wall_ok, 'integrity': integrity,
               'timing': [json.loads(l) for l in open(timing)] if timing.exists() else None, 'verdict': verdict}
    (out / 'SEQ_DEFAULT_SUMMARY.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != 'sets'}, indent=1))
    for k, r in res.items():
        print(k, {p: (r[p] and (r[p]['hidden_valid'], r[p]['wrong_fit'])) for p in ('legacy-256', 'seq-8192')},
              'wins', len(r.get('wins', [])), 'losses', len(r.get('losses', [])), 'new wrong', len(r.get('new_wrong', [])))
    print('SEQ-DEFAULT VERDICT:', verdict)


if __name__ == '__main__':
    main()
