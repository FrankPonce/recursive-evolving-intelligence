"""P3 VERIFIER benchmark summary: the frozen default-on rule of experiments/VERIFIER/PREREG.md.

    python -I experiments/VERIFIER/summary.py results/verifier

Reads bench_mode outputs work_{dev592,dev83,sm55} (arms B = NEW+ALL+M2r+W2, V = NEW+ALL+M2r+W2+V, M = ...+M diagnostic)
and rep_dev83 (V replicate). ADOPT iff hidden-valid(V) >= hidden-valid(B) on EACH set, total wrong fits(V) < total(B),
the unit gate passed (OUT/unit_gate.ok exists) and the V replicate on dev83 is row-identical (program, fit, hidden).
"""
import json
import sys
from pathlib import Path

B, V, M = 'NEW+ALL+M2r+W2', 'NEW+ALL+M2r+W2+V', 'NEW+ALL+M2r+W2+M'
SETS = ('dev592', 'dev83', 'sm55')


def rows(d):
    return [json.loads(l) for f in sorted(d.glob('rows-w*.jsonl')) for l in open(f, encoding='utf-8') if l.strip()]


def per_arm(rs, arm):
    a = [r for r in rs if r['arm'] == arm]
    if not a:
        return None
    ok = {r['id'] for r in a if r.get('hidden_kernel')}
    wrong = {r['id'] for r in a if r.get('fit') is True and r.get('hidden_kernel') is False}
    return {'tasks': len(a), 'hidden_valid': len(ok), 'wrong_fit': len(wrong), 'errors': sum(1 for r in a if r.get('error')),
            '_ok': ok, '_wrong': wrong}


def main():
    out = Path(sys.argv[1]); res = {}; complete = True
    for s in SETS:
        d = out / f'work_{s}'
        rs = rows(d) if d.exists() else []
        e = {arm: per_arm(rs, arm) for arm in (B, V, M)}
        if e[B] is None or e[V] is None:
            complete = False
        else:
            e['wins_V'] = sorted(e[V]['_ok'] - e[B]['_ok']); e['losses_V'] = sorted(e[B]['_ok'] - e[V]['_ok'])
            e['wrong_removed_V'] = sorted(e[B]['_wrong'] - e[V]['_wrong']); e['wrong_new_V'] = sorted(e[V]['_wrong'] - e[B]['_wrong'])
        for arm in (B, V, M):
            if e[arm]:
                e[arm] = {k: v for k, v in e[arm].items() if not k.startswith('_')}
        res[s] = e
    rule1 = complete and all(res[s][V]['hidden_valid'] >= res[s][B]['hidden_valid'] for s in SETS)
    tw = lambda arm: sum(res[s][arm]['wrong_fit'] for s in SETS if res[s].get(arm))
    rule2 = complete and tw(V) < tw(B)
    rule3 = (out / 'unit_gate.ok').exists()
    rep, first = rows(out / 'rep_dev83') if (out / 'rep_dev83').exists() else [], rows(out / 'work_dev83') if (out / 'work_dev83').exists() else []
    key = lambda rs: {r['id']: (r.get('program'), r.get('fit'), r.get('hidden_kernel')) for r in rs if r['arm'] == V}
    rule4 = bool(rep) and key(rep) == key(first)
    errors = sum((res[s][a] or {}).get('errors', 0) for s in SETS for a in (B, V) if res[s].get(a))
    verdict = 'ADOPT' if (rule1 and rule2 and rule3 and rule4 and errors == 0) else 'KEEP OFF'
    summary = {'sets': res, 'wrong_total': {'B': tw(B), 'V': tw(V), 'M': tw(M) if all(res[s].get(M) for s in SETS) else None},
               'rule1_hidden_valid_each_set': rule1, 'rule2_fewer_wrong_total': rule2, 'rule3_unit_gate': rule3,
               'rule4_determinism': rule4, 'errors': errors, 'verdict': verdict}
    (out / 'VERIFIER_SUMMARY.json').write_text(json.dumps(summary, indent=1))
    for s in SETS:
        e = res[s]
        print(s, {n: e[a] and (e[a]['hidden_valid'], e[a]['wrong_fit']) for n, a in (('B', B), ('V', V), ('M', M))},
              'wins', len(e.get('wins_V', [])), 'losses', len(e.get('losses_V', [])),
              'wrong removed', len(e.get('wrong_removed_V', [])), 'wrong new', len(e.get('wrong_new_V', [])))
    print(json.dumps({k: v for k, v in summary.items() if k != 'sets'}, indent=1))
    print('VERIFIER VERDICT:', verdict)


if __name__ == '__main__':
    main()
