"""NEURO-C2 summary: the frozen adoption rule (PREREG.md).

    python -I summary.py RESULTS_DIR      (work_{dev592,dev83,sm55}/ and wall_dev83/ from bench_mode)
"""
import glob, json, sys
from pathlib import Path

BASE, ARM = 'NEW+ALL+M2r+W2', 'NEW+ALL+M2r+W2+NC2'


def rows(d):
    out = []
    for f in glob.glob(str(Path(d) / 'rows-*.jsonl')):
        out += [json.loads(l) for l in open(f, encoding='utf-8') if l.strip()]
    return [r for r in out if 'arm' in r]


def tally(rs, arm):
    R = {r['id']: r for r in rs if r['arm'] == arm}
    return R, sum(bool(r.get('hidden_kernel')) for r in R.values()), sum(r.get('fit') is True and r.get('hidden_kernel') is False for r in R.values())


def main():
    root = Path(sys.argv[1]); rep = {'work': {}, 'gains': [], 'losses': []}
    tot = {BASE: [0, 0], ARM: [0, 0]}; c1 = True
    for s in ('dev592', 'dev83', 'sm55'):
        rs = rows(root / f'work_{s}')
        if not rs:
            rep['work'][s] = 'missing'; c1 = False; continue
        Rb, hb, wb = tally(rs, BASE); Ra, ha, wa = tally(rs, ARM)
        tot[BASE][0] += hb; tot[BASE][1] += wb; tot[ARM][0] += ha; tot[ARM][1] += wa; c1 = c1 and ha >= hb
        rep['work'][s] = {'default': [hb, wb], 'NC2': [ha, wa], 'tasks': [len(Rb), len(Ra)],
                          'neuro_c2 route (fit, hidden-valid)': [sum(r.get('via') == 'neuro_c2' for r in Ra.values()),
                                                                 sum(r.get('via') == 'neuro_c2' and bool(r.get('hidden_kernel')) for r in Ra.values())]}
        for i in Ra:
            a, b = bool(Ra[i].get('hidden_kernel')), bool(Rb.get(i, {}).get('hidden_kernel'))
            if a != b:
                (rep['gains'] if a else rep['losses']).append({'set': s, 'task': i, 'nc2_via': Ra[i].get('via'),
                                                               'default_via': Rb.get(i, {}).get('via'),
                                                               'default_units': Rb.get(i, {}).get('units')})
    wr = rows(root / 'wall_dev83')
    if wr:
        _, hwb, wwb = tally(wr, BASE); _, hwa, wwa = tally(wr, ARM)
        rep['wall_dev83'] = {'default': [hwb, wwb], 'NC2': [hwa, wwa]}; c4 = hwa >= hwb
    else:
        rep['wall_dev83'] = 'missing'; c4 = False
    rep['total'] = tot
    c2 = tot[ARM][0] > tot[BASE][0]; c3 = tot[ARM][1] <= tot[BASE][1]
    rep['rule'] = {'not lower on any work set': c1, 'higher in total': c2, 'wrong fits not higher': c3, 'wall dev83 not lower': c4}
    rep['verdict'] = 'ADOPT NC2' if all(rep['rule'].values()) else 'KEEP OFF'
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
