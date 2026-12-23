"""POOL-SIGN: the frozen rule (PREREG.md) over the screen's bench_mode outputs.

    python -I experiments/POOL-SIGN/summary.py OUT
"""
import json, sys
from pathlib import Path

A, B = 'NEW+ALL+M2r+W2', 'NEW+ALL+M2r+W2+POOLSIGN'
SETS = ('dev592', 'dev83', 'sm55', 'strings')


def read(d):
    rows = [json.loads(l) for f in sorted(d.glob('rows-w*.jsonl')) for l in open(f, encoding='utf-8') if l.strip()]
    r = {}
    for a in (A, B):
        rs = {x['id']: x for x in rows if x['arm'] == a}
        r[a] = {'tasks': len(rs), 'hidden': sum(bool(x.get('hidden_kernel')) for x in rs.values()),
                'wrong': sum(x.get('fit') is True and x.get('hidden_kernel') is False for x in rs.values()),
                'errors': sum('error' in x for x in rs.values()), 'units': sum(x.get('units') or 0 for x in rs.values()),
                'compiled_disagree': sum('hidden_compiled' in x and x['hidden_compiled'] != x.get('hidden_kernel') for x in rs.values()),
                '_ok': {k for k, x in rs.items() if x.get('hidden_kernel')}, '_w': {k for k, x in rs.items() if x.get('fit') is True and x.get('hidden_kernel') is False}}
    r['wins'] = sorted(r[B]['_ok'] - r[A]['_ok']); r['losses'] = sorted(r[A]['_ok'] - r[B]['_ok']); r['new_wrong'] = sorted(r[B]['_w'] - r[A]['_w'])
    for a in (A, B): r[a] = {k: v for k, v in r[a].items() if k[0] != '_'}
    return r


def main():
    out = Path(sys.argv[1]); res = {s: read(out / s) for s in SETS}
    tot = lambda a, k: sum(res[s][a][k] for s in SETS)  # noqa: E731
    unit = (out / 'unit.log').read_text(encoding='utf-8').strip().splitlines()
    rule = {'1_not_lower_on_any_set': all(res[s][B]['hidden'] >= res[s][A]['hidden'] for s in SETS),
            '2_higher_in_total': tot(B, 'hidden') > tot(A, 'hidden'), '3_wrong_not_higher_in_total': tot(B, 'wrong') <= tot(A, 'wrong'),
            '4_gate': bool(unit) and unit[-1].startswith('OK') and all(res[s][A]['tasks'] == res[s][B]['tasks'] > 0 for s in SETS)
            and all(tot(a, k) == 0 for a in (A, B) for k in ('errors', 'compiled_disagree'))}
    s = {'verdict': 'ADOPT' if all(rule.values()) else 'KEEP OFF', 'rule': rule, 'total_hidden_wrong': {a: [tot(a, 'hidden'), tot(a, 'wrong')] for a in (A, B)},
         'sets': res, 'signed_descriptive_only': read(out / 'signed')}
    (out / 'POOL_SIGN_SUMMARY.json').write_text(json.dumps(s, indent=1), encoding='utf-8'); print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
