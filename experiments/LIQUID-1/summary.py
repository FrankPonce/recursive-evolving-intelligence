"""LIQUID-1 P1 verdict under the frozen rule of experiments/LIQUID-1/PREREG.md.    python -I summary.py OUT_DIR"""
import json
import sys
from pathlib import Path


def med(block, cond):
    c = block.get(cond)
    return None if c is None else c['median_mm']


def main():
    out = Path(sys.argv[1])
    m = json.loads((out / 'metrics.json').read_text(encoding='utf-8'))
    cfcs = sorted((k for k in m['models'] if k.startswith('cfc-')), key=lambda k: int(k.split('-')[1]))
    sel = min(cfcs, key=lambda k: (med(m['models'][k]['val'], 'all'), int(k.split('-')[1])))
    T = lambda name: m['models'][name]['test'] if name in m['models'] else m['baselines'][name]['test']
    c = T(sel); g, v = T('geometric'), T('constvel')
    lt = lambda a, b: a is not None and b is not None and a < b
    r1 = lt(med(c, 'all'), med(g, 'all')) and lt(med(c, 'all'), med(v, 'all'))
    r2 = all(lt(med(c, k), min(med(g, k), med(v, k))) for k in ('moving', 'long') if med(g, k) is not None)
    rnn = min(med(T('gru'), 'all'), med(T('lstm'), 'all'))
    r3 = med(c, 'all') <= 1.10 * rnn
    gp = med(g, 'planet')
    r4 = gp is None or med(c, 'planet') <= max(1.10 * gp, gp + 50)
    rt = m['models'][sel].get('runtime', {})
    r5 = rt.get('ms_per_step_batch1', 9e9) <= 1.0 and rt.get('params', 9e9) <= 50_000 and rt.get('max_abs_diff', 1) <= 1e-5
    verdict = 'ADVANCE (P3 integration)' if all((r1, r2, r3, r4, r5)) else 'DO NOT ADVANCE'
    conds = ['all', 'kinematic', 'planet', 'moving', 'static_kin', 'long', 'span60', 'span20', 'span5', 'natural',
             'irregular', 'regular', 'walked_far', 'turned_much']
    table = {name: {k: med(T(name), k) for k in conds} for name in list(m['models']) + list(m['baselines'])}
    s = {'selected_cfc': sel, 'selection': {k: med(m['models'][k]['val'], 'all') for k in cfcs},
         'rule1_beats_baselines_overall': r1, 'rule2_moving_and_long': r2, 'rule3_vs_param_matched_rnn': r3,
         'rule4_planet_guard': r4, 'rule5_runtime': r5, 'verdict': verdict, 'test_medians_mm': table,
         'params': {k: m['models'][k]['params'] for k in m['models']},
         'train_cpu_s': {k: m['models'][k]['train_cpu_s'] for k in m['models']},
         'runtime': {k: m['models'][k].get('runtime') for k in cfcs}}
    (out / 'LIQUID1_SUMMARY.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s, indent=1))
    print('LIQUID-1 P1 VERDICT:', verdict)


if __name__ == '__main__':
    main()
