"""TEACH verdict: the frozen default-on rule of experiments/TEACH/PREREG.md section 4, applied mechanically.

    python -I experiments/TEACH/verdict.py OUT     (expects OUT/ss_<arm>_<set>/summary.json, OUT/ll_<arm>/summary.json,
                                                     OUT/unit.log)
Single-shot: TAUGHT is tested first; TAUGHT+M only if TAUGHT fails. Lifelong: TAUGHT.
"""
import json
import sys
from pathlib import Path

SETS = ('dev592', 'dev83', 'sm55')
ARM = 'NEW+ALL+M2r+W2'


def ss(out, arm, st):
    p = Path(out) / f'ss_{arm}_{st}' / 'summary.json'
    if not p.exists():
        return None
    arms = json.loads(p.read_text(encoding='utf-8'))['arms']
    s = arms[ARM] if ARM in arms else arms[ARM + '-noTEACH']     # since TEACH ships: BASE runs the -noTEACH arm
    return {'hidden_valid': s['hidden_valid'], 'wrong_fit': s['wrong_fit'], 'tasks': s['tasks'], 'errors': s['errors']}


def unit_ok(out):
    p = Path(out) / 'unit.log'
    if not p.exists():
        return False
    t = p.read_text(encoding='utf-8', errors='replace')
    return '\nOK' in t and 'FAILED' not in t


def single_shot(out, arm):
    base = {s: ss(out, 'BASE', s) for s in SETS}; cand = {s: ss(out, arm, s) for s in SETS}
    if any(v is None for v in list(base.values()) + list(cand.values())):
        return {'arm': arm, 'complete': False, 'met': False}
    a = all(cand[s]['hidden_valid'] >= base[s]['hidden_valid'] for s in SETS)
    tb = sum(base[s]['hidden_valid'] for s in SETS); tc = sum(cand[s]['hidden_valid'] for s in SETS)
    wb = sum(base[s]['wrong_fit'] for s in SETS); wc = sum(cand[s]['wrong_fit'] for s in SETS)
    d = unit_ok(out)
    return {'arm': arm, 'complete': True, 'base': base, 'cand': cand, 'total': [tb, tc], 'wrong_fit': [wb, wc],
            'a_not_lower_any_set': a, 'b_higher_total': tc > tb, 'c_wrong_not_higher': wc <= wb, 'd_unit': d,
            'met': a and tc > tb and wc <= wb and d}


def lifelong(out):
    pb, pt = Path(out) / 'll_BASE' / 'summary.json', Path(out) / 'll_TAUGHT' / 'summary.json'
    if not (pb.exists() and pt.exists()):
        return {'complete': False, 'met': False}
    b, t = json.loads(pb.read_text(encoding='utf-8')), json.loads(pt.read_text(encoding='utf-8'))
    groups = sorted(set(b['by_group']) | set(t['by_group']))
    a = all(t['by_group'].get(g, {}).get('hidden_valid', 0) >= b['by_group'].get(g, {}).get('hidden_valid', 0) for g in groups)
    d = unit_ok(out)
    return {'complete': True, 'base': [b['hidden_valid'], b['wrong_fit']], 'cand': [t['hidden_valid'], t['wrong_fit']],
            'by_group': {g: [b['by_group'].get(g, {}).get('hidden_valid'), t['by_group'].get(g, {}).get('hidden_valid')] for g in groups},
            "a'_not_lower_any_group": a, "b'_higher_total": t['hidden_valid'] > b['hidden_valid'],
            "c'_wrong_not_higher": t['wrong_fit'] <= b['wrong_fit'], "d'_unit": d,
            'met': a and t['hidden_valid'] > b['hidden_valid'] and t['wrong_fit'] <= b['wrong_fit'] and d}


def main():
    out = sys.argv[1]
    first = single_shot(out, 'TAUGHT')
    second = single_shot(out, 'TAUGHT+M') if not first['met'] else None
    ll = lifelong(out)
    ship_ss = 'TAUGHT' if first['met'] else ('TAUGHT+M' if second and second['met'] else None)
    v = {'single_shot': {'TAUGHT': first, 'TAUGHT+M': second, 'ships': ship_ss},
         'lifelong': dict(ll, ships='TAUGHT' if ll['met'] else None)}
    text = json.dumps(v, indent=1, sort_keys=True)
    (Path(out) / 'verdict.json').write_text(text + '\n', encoding='utf-8')
    print(text)


if __name__ == '__main__':
    main()
