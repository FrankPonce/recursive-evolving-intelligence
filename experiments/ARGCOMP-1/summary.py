"""ARGCOMP-1 summary and the frozen decision (experiments/ARGCOMP-1/PREREG.md).

    python -I experiments/ARGCOMP-1/summary.py OUT
"""
import json, sys
from pathlib import Path

ARMS = ('BASE', 'FIXED', 'TAUGHT', 'BASE+AC', 'FIXED+AC', 'TAUGHT+AC')


def main():
    out = Path(sys.argv[1])
    rows = [json.loads(l) for f in sorted(out.glob('rows-w*.jsonl')) for l in open(f, encoding='utf-8') if l.strip()]
    by = {}
    for r in rows: by.setdefault(r['arm'], {})[r['id']] = r
    arms = [a for a in ARMS if a in by]
    fam = lambda r: r['family'][0]  # noqa: E731   'A' / 'B' (ARGCOMP-1) or 'C' / 'D' (CS-1 debugging set)
    per = {a: {'compositions_hidden': sum(r['hidden'] for r in by[a].values() if fam(r) in 'AC'),
               'distractors_hidden': sum(r['hidden'] for r in by[a].values() if fam(r) in 'BD'),
               'wrong_fits': sum(r['fit'] and not r['hidden'] for r in by[a].values()),
               'distractor_wrong_fits': sum(r['fit'] and not r['hidden'] for r in by[a].values() if fam(r) in 'BD'),
               'calls_procedure': sum(r.get('calls_procedure', False) for r in by[a].values()),
               'transformed_argument': sum(r.get('transformed_argument', False) for r in by[a].values()),
               'via_argcompose': sum(r.get('via') == 'argcompose' for r in by[a].values()),
               'hidden_ids': sorted(k for k, r in by[a].items() if r['hidden'])} for a in arms}

    def gains(arm, ref):
        g = []
        for k, r in by.get(arm, {}).items():
            if fam(r) in 'AC' and r['hidden'] and r.get('transformed_argument') and not by.get(ref, {}).get(k, {}).get('hidden'):
                abl = r.get('ablation')
                g.append({'id': k, 'program': r['program'], 'via': r.get('via'), 'ablation_hidden': abl.get('hidden') if abl else None})
        return g
    g_t, g_f = gains('TAUGHT+AC', 'TAUGHT'), gains('FIXED+AC', 'FIXED')
    est = [x for x in g_t if x['ablation_hidden'] is False]
    dwf = lambda a: per.get(a, {}).get('distractor_wrong_fits', 0)  # noqa: E731
    wf_ok = dwf('TAUGHT+AC') <= dwf('TAUGHT')
    inert = None
    if 'BASE' in by and 'BASE+AC' in by:                 # no registered procedure: the stage must change nothing
        inert = all((by['BASE'][k].get('program'), by['BASE'][k]['hidden']) == (by['BASE+AC'][k].get('program'), by['BASE+AC'][k]['hidden'])
                    for k in by['BASE'] if k in by['BASE+AC'])
    decision = 'ARGUMENT-PRESERVING COMPOSITION GAIN ESTABLISHED' if (est and wf_ok) else \
        ('NOT ESTABLISHED: distractor wrong fits rose' if est else 'NOT ESTABLISHED: trace one failure')
    summ = {'per_arm': per, 'gains_TAUGHT+AC_vs_TAUGHT': g_t, 'gains_FIXED+AC_vs_FIXED': g_f, 'established': est,
            'distractor_wrong_fits_not_higher': wf_ok, 'BASE+AC_identical_to_BASE': inert, 'decision': decision,
            'per_task': {k: {a: {f: by[a].get(k, {}).get(f) for f in ('via', 'fit', 'hidden', 'calls_procedure', 'transformed_argument', 'program')}
                             for a in arms} for k in sorted({r['id'] for r in rows})},
            'scaling_visits': {a: {k: [(s['n'], s['k'], s['correct'], s['visits']) for s in r.get('scaling', [])] for k, r in by[a].items() if r.get('scaling')} for a in arms},
            'errors': [p.name for p in out.glob('*.error')]}
    (out / 'ARGCOMP1_SUMMARY.json').write_text(json.dumps(summ, indent=1))
    for a in arms: per[a].pop('hidden_ids')
    print(json.dumps({k: summ[k] for k in ('per_arm', 'gains_TAUGHT+AC_vs_TAUGHT', 'gains_FIXED+AC_vs_FIXED', 'BASE+AC_identical_to_BASE', 'decision', 'errors')}, indent=1))


if __name__ == '__main__':
    main()
