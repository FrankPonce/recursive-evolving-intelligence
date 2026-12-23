"""LANG-2b Stage A gate (docs/research/lang-2b-prereg.md section 5.1), computed from CPS-FULL arm outputs.
Custodian inputs (counts and digests only): the target set T (digests of CLASSIFY-V verified, previously unreached
concepts, F and DEV) and optionally each concept's CLASSIFY category. Family of a concept: from acquirability.jsonl.

    py -3.12 -I stage_a_gate.py --arm-dir A0_OUT[,A0_OUT2] --arm I1 --targets T_F.json[,T_DEV.json] [--categories CAT.json] [--out GATE.json]
    py -3.12 -I stage_a_gate.py --check
T files: ["<digest>", ...] or {"F": [...]} / {"DEV": [...]}, united (prereg section 4: T = T_F union T_DEV); CAT.json: {"<digest>": "<CLASSIFY primary>"}.
Reads concept_screen_full_family.jsonl (B0), ..._family_B1.jsonl and ..._family_<ARM>.jsonl in each A0_OUT.
"""
import json
import sys
from pathlib import Path


def load(path):
    out = {}
    if Path(path).exists():
        for l in open(path, encoding='utf-8'):
            r = json.loads(l)
            if 'scales' in r:
                out[r['id']] = r
    return out


def solved(r, scale):
    return bool(r and r['scales'].get(str(scale), {}).get('hidden_ok'))


def wrong_fit(r):
    return bool(r) and any(v['fit'] and not v['hidden_ok'] for v in r['scales'].values())


def families(dirs):
    fam = {}
    for d in dirs:
        p = Path(d) / 'acquirability.jsonl'
        if p.exists():
            for l in open(p, encoding='utf-8'):
                r = json.loads(l)
                for e in r.get('concept_audit') or []:
                    fam[e['id']] = r['meta']['family']
    return fam


def gate(arms, T, fam, cat=None, scale=1.0):
    """arms: {'B0': {id: rec}, 'B1': {...}, 'ARM': {...}} merged over directories."""
    b0, b1, a = arms['B0'], arms['B1'], arms['ARM']
    T = [t for t in T if t in a]
    C = [i for i in b0 if solved(b0[i], scale)]
    rec = [t for t in T if solved(a.get(t), scale)]
    loss_vs = {k: [i for i in C if not solved(a.get(i), scale) and solved(base.get(i), scale)]
               for k, base in (('B0', b0), ('B1', b1))}
    gain_vs = {k: [t for t in T if solved(a.get(t), scale) and not solved(base.get(t), scale)] for k, base in (('B0', b0), ('B1', b1))}
    spread_f = len({fam.get(t) for t in rec if fam.get(t)})
    spread_c = len({(cat or {}).get(t) for t in rec if (cat or {}).get(t)})
    wf = {k: sum(wrong_fit(r) for r in d.values()) for k, d in (('B0', b0), ('ARM', a))}
    res = {'|T|': len(T), '|C|': len(C), 'recovered': len(rec), 'recovery': round(len(rec) / len(T), 3) if T else None,
           'recovered families': spread_f, 'recovered categories': spread_c,
           'net gain vs B0': len(gain_vs['B0']) - len(loss_vs['B0']), 'net gain vs B1': len(gain_vs['B1']) - len(loss_vs['B1']),
           'losses on C (vs B0)': len(loss_vs['B0']), 'wrong visible fits B0 / arm': (wf['B0'], wf['ARM'])}
    checks = {'1 recovery >= 30 %': bool(T) and len(rec) >= 0.3 * len(T),
              '2 spread >= 3 families or categories': spread_f >= 3 or spread_c >= 3,
              '3 net gain > 0 vs B0 and vs B1': res['net gain vs B0'] > 0 and res['net gain vs B1'] > 0,
              '4a losses on C <= max(1, 5 %)': len(loss_vs['B0']) <= max(1, 0.05 * len(C)),
              '4b wrong visible fits rise <= 2': wf['ARM'] - wf['B0'] <= 2}
    verdict = 'inconclusive (|T| < 10)' if len(T) < 10 else ('pass (integrity checked separately, section 6)'
                                                             if all(checks.values()) else 'fail')
    return {'scale': scale, **res, 'checks': checks, 'verdict': verdict}


def load_targets(paths):
    """Target files: a JSON list of digests, or {material: [digests]}; several files are united. Returns (T, by material)."""
    T, by = [], {}
    for p in paths:
        d = json.loads(Path(p).read_text())
        items = d.items() if isinstance(d, dict) else [(Path(p).stem, d)]
        for m, ts in items:
            by.setdefault(m, [])
            for t in ts:
                if t not in T:
                    T.append(t)
                by[m].append(t)
    return T, by


def main():
    import run as D
    dirs = D.opt('--arm-dir').split(',')
    arm = D.opt('--arm', 'I1')
    arms = {'B0': {}, 'B1': {}, 'ARM': {}}
    for d in dirs:
        arms['B0'].update(load(Path(d) / 'concept_screen_full_family.jsonl'))
        arms['B1'].update(load(Path(d) / 'concept_screen_full_family_B1.jsonl'))
        arms['ARM'].update(load(Path(d) / f'concept_screen_full_family_{arm}.jsonl'))
    T, by_material = load_targets(D.opt('--targets').split(','))
    cat = json.loads(Path(D.opt('--categories')).read_text()) if D.opt('--categories') else None
    fam = families(dirs)
    out = {'arm': arm, 'directories': len(dirs),
           'gate (prereg sections 4 and 5.1: T = T_F union T_DEV, one joint verdict)': {
               '1x': gate(arms, T, fam, cat, 1.0), '4x (diagnostic)': gate(arms, T, fam, cat, 4.0)},
           'per material (descriptive only, not a gate)': {
               m: {'|T_m|': len([t for t in ts if t in arms['ARM']]),
                   'recovered at 1x': sum(solved(arms['ARM'].get(t), 1.0) for t in ts),
                   'recovered at 4x': sum(solved(arms['ARM'].get(t), 4.0) for t in ts)} for m, ts in by_material.items()}}
    if D.opt('--out'):
        Path(D.opt('--out')).write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def check():
    def rec(h1, h4=None, fit_wrong=False):
        return {'scales': {'1.0': {'fit': h1 or fit_wrong, 'hidden_ok': h1}, '4.0': {'fit': bool(h4 or h1), 'hidden_ok': bool(h4 or h1)}}}
    T = [f't{i}' for i in range(10)]
    fam = {f't{i}': f'F{i % 4}' for i in range(10)}
    b0 = {**{t: rec(False) for t in T}, 'c1': rec(True), 'c2': rec(True)}
    b1 = {**{t: rec(False) for t in T}, 'c1': rec(True), 'c2': rec(True)}
    arm = {**{t: rec(i < 4) for i, t in enumerate(T)}, 'c1': rec(True), 'c2': rec(False)}
    g = gate({'B0': b0, 'B1': b1, 'ARM': arm}, T, fam)
    assert g['recovered'] == 4 and g['recovery'] == 0.4 and g['recovered families'] == 4
    assert g['net gain vs B0'] == 3 and g['losses on C (vs B0)'] == 1 and g['verdict'].startswith('pass'), g
    g2 = gate({'B0': b0, 'B1': b1, 'ARM': arm}, T[:6], fam)
    assert g2['verdict'].startswith('inconclusive'), g2
    import tempfile, os
    with tempfile.TemporaryDirectory() as d:
        Path(d, 'a.json').write_text(json.dumps({'F': T[:6]})); Path(d, 'b.json').write_text(json.dumps({'DEV': T[6:]}))
        TT, by = load_targets([str(Path(d, 'a.json')), str(Path(d, 'b.json'))])
        assert TT == T and len(by['F']) == 6 and len(by['DEV']) == 4
    print('stage_a_gate check PASSED')


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'MBX-A0-S0-diagnostics'))
    if sys.argv[1] == '--check':
        check()
    else:
        main()
