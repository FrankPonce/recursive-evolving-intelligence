"""CS-1 summary and the frozen decision (experiments/CS-1/PREREG.md).

    python -I experiments/CS-1/summary.py OUT
"""
import json, sys
from pathlib import Path


def main():
    out = Path(sys.argv[1])
    rows = [json.loads(l) for f in sorted(out.glob('rows-w*.jsonl')) for l in open(f, encoding='utf-8') if l.strip()]
    by = {}
    for r in rows: by.setdefault(r['arm'], {})[r['id']] = r
    arms = [a for a in ('BASE', 'FIXED', 'TAUGHT') if a in by]
    per = {}
    for a in arms:
        rs = by[a].values()
        per[a] = {'C_hidden': sum(r['hidden'] for r in rs if r['family'].startswith('C-')),
                  'D_hidden': sum(r['hidden'] for r in rs if r['family'].startswith('D-')),
                  'wrong_fits': sum(r['fit'] and not r['hidden'] for r in rs),
                  'D_wrong_fits': sum(r['fit'] and not r['hidden'] for r in rs if r['family'].startswith('D-')),
                  'calls_procedure': sum(r.get('calls_procedure', False) for r in rs),
                  'hidden_ids': sorted(r['id'] for r in rs if r['hidden'])}
    base = by.get('BASE', {})
    gains = {}
    for a in ('FIXED', 'TAUGHT'):
        if a not in by: continue
        g = []
        for k, r in by[a].items():
            if r['family'].startswith('C-') and r['hidden'] and r.get('calls_procedure') and not base.get(k, {}).get('hidden'):
                abl = r.get('ablation')
                g.append({'id': k, 'program': r['program'], 'ablation_hidden': abl.get('hidden') if abl else None,
                          'established': a == 'TAUGHT' and abl is not None and not abl.get('hidden')})
        gains[a] = g
    taught_ok = any(x['established'] for x in gains.get('TAUGHT', []))
    fixed_ok = bool(gains.get('FIXED'))
    decision = ('TEACHING GAIN ESTABLISHED' if taught_ok else
                'ONLY FIXED IMPROVES: report where the teaching path failed' if fixed_ok else
                'NEITHER IMPROVES: trace one failure (representation / retrieval / composition / budget)')
    lesson = json.loads((out / 'lesson.json').read_text()) if (out / 'lesson.json').exists() else None
    scaling = {a: {r['id']: [(s['n'], s['k'], s['correct'], s['visits']) for s in r.get('scaling', [])]
                   for r in by[a].values() if r.get('scaling')} for a in arms}
    summ = {'per_arm': per, 'gains_vs_BASE': gains, 'decision': decision,
            'lesson_cost': {k: lesson.get(k) for k in ('units', 'seconds_reference', 'wall_s', 'name')} if lesson else None,
            'lesson_constructed': lesson['provenance'].get('constructed') if lesson else None,
            'lesson_supplied': lesson['provenance'].get('supplied') if lesson else None,
            'per_task': {k: {a: {f: by[a].get(k, {}).get(f) for f in ('via', 'fit', 'hidden', 'calls_procedure', 'program')} for a in arms}
                         for k in sorted({r['id'] for r in rows})},
            'scaling_visits': scaling, 'errors': [p.name for p in out.glob('*.error')]}
    (out / 'CS1_SUMMARY.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: summ[k] for k in ('per_arm', 'gains_vs_BASE', 'decision', 'lesson_cost', 'errors')}, indent=1))


if __name__ == '__main__':
    main()
