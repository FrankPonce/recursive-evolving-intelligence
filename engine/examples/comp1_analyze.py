"""PREREG_COMP1 analysis (written after the run, implementing the preregistered readings exactly; reads meta only here)."""
import collections
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'results' / 'comp1-2026-12-07' / 'run'
META = json.loads((ROOT / 'data' / 'competence' / '6909' / 'meta.json').read_text())['tasks']
BANDS = [(2, 3), (4, 6), (7, 9), (10, 13), (14, 19), (20, 999)]
R1 = {'DEC-v2': 29, 'BESTD-v2': 26}           # EXT-2 round 1 (69.11), fixed in the preregistration


def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def band(n): return next(f'{a}-{b}' if b < 999 else f'{a}+' for a, b in BANDS if a <= n <= b)


def main():
    rows = [json.loads(l) for l in (RUN / 'rows.jsonl').open()]
    arms = list(dict.fromkeys(r['arm'] for r in rows)); S = collections.defaultdict(set); out = {'arms': {}}
    for r in rows:
        if r['hidden_valid']: S[r['arm']].add(r['task'])
    for a in arms:
        ar = [r for r in rows if r['arm'] == a]
        bb, sh, vb = collections.Counter(), collections.Counter(), collections.Counter()
        for r in ar:
            m = META[r['task']]; s = m['structure']; key = f"{s['steps']}x{s['body_depth']}{'+agg' if s['final'] else ''}"
            if r['hidden_valid']: bb[band(m['rei_size'])] += 1; sh[key] += 1
            elif r['found'] is not None: vb[band(m['rei_size'])] += 1
        out['arms'][a] = {'solved': len(S[a]), 'visible_only': sum(r['found'] is not None and not r['hidden_valid'] for r in ar),
                          'cpu': round(sum(r['cpu'] for r in ar), 1), 'by_band': dict(bb), 'visible_only_by_band': dict(vb), 'by_shape': dict(sh),
                          'via': dict(collections.Counter(r['via'] for r in ar if r['hidden_valid']))}
    tot = collections.Counter(band(m['rei_size']) for m in META.values()); out['band_totals'] = dict(tot)
    shp = collections.Counter(f"{m['structure']['steps']}x{m['structure']['body_depth']}{'+agg' if m['structure']['final'] else ''}" for m in META.values()); out['shape_totals'] = dict(shp)
    tests = {}
    for h, (a, b) in {'H1': ('DEC-v2', 'ST-v2'), 'H2': ('BESTD-v2', 'BEST-v2'), 'H3': ('DEC-v2', 'BESTD-v2'), 'H4': ('DEC-v2-p2', 'DEC-v2')}.items():
        g, l = sorted(S[a] - S[b]), sorted(S[b] - S[a]); tests[h] = {'a': a, 'b': b, 'gains': g, 'losses': l, 'p': mcnemar(len(g), len(l))}
    ps = sorted(('H1', 'H2'), key=lambda h: tests[h]['p'])
    holm = {ps[0]: min(1, tests[ps[0]]['p'] * 2)}; holm[ps[1]] = min(1, max(holm[ps[0]], tests[ps[1]]['p']))
    for h in ('H1', 'H2'):
        t = tests[h]; t['holm_p'] = holm[h]; t['supported'] = len(t['gains']) > len(t['losses']) and t['p'] < 0.05
    out['tests'] = tests
    tot2 = {a: len(S[a]) + R1[a] for a in R1}
    choice = None if not tests['H1']['supported'] else ('BESTD-v2' if tot2['BESTD-v2'] > tot2['DEC-v2'] else 'DEC-v2')
    out['configuration_rule'] = {'totals_240_plus_round1': tot2, 'choice': choice}
    (ROOT / 'results' / 'comp1-2026-12-07' / 'analysis.json').write_text(json.dumps(out, indent=1))
    order = [f'{a}-{b}' if b < 999 else f'{a}+' for a, b in BANDS]
    print('arm         solved vis-only   cpu  ' + ' '.join(f'{b:>6s}' for b in order)); print('tasks                          ' + ' '.join(f'{tot[b]:6d}' for b in order))
    for a in arms:
        x = out['arms'][a]; print(f"{a:11s} {x['solved']:5d} {x['visible_only']:6d} {x['cpu']:7.1f}  " + ' '.join(f"{x['by_band'].get(b, 0):6d}" for b in order), x['via'])
    for h, t in tests.items(): print(h, t['a'], 'vs', t['b'], f"+{len(t['gains'])} -{len(t['losses'])} p={t['p']:.4g}", f"holm={t.get('holm_p', 0):.4g} supported={t.get('supported')}" if 'holm_p' in t else '')
    print('rule', out['configuration_rule'])


if __name__ == '__main__':
    main()
