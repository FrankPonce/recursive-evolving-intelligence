"""TEXTBOOK-DEFAULT, second run: the verdict under PLAN-2.md (frozen). The parts use gate.py, unchanged. Prints counts only.

    python gate2.py RESULTS      a folder with single/, unit-first/ and unit-last/: writes verdict.json and verdict.md there
Exit 0: the candidate may become the single-shot default. 1: it may not, or a part is missing."""
import importlib.util
import json
import sys
from pathlib import Path

_s = importlib.util.spec_from_file_location('tbd_gate', Path(__file__).resolve().with_name('gate.py')); G = importlib.util.module_from_spec(_s); _s.loader.exec_module(G)
PARTS = ('single', 'unit-first', 'unit-last')


def names_only(check, place):
    """a check that names just this place"""
    return check.startswith((f'{place}:', f'{place},')) or f', {place}:' in check


def decide(single, units):
    """PLAN-2.md's rule on the summaries: (candidate, what it lacks)"""
    dev = single['sets']['dev']; place = 'last' if dev['last against first']['score'] > 0 else 'first'; other = 'first' if place == 'last' else 'last'
    d = dev[f'{place} against today']; lacks = [f'check failed: {k}' for k, v in single['checks'].items() if not v and not names_only(k, other)]
    if d['score'] <= 0 or d['p'] >= G.ALPHA: lacks.append('not above today on the 724 with p < 0.05')
    if not all(units[place]['checks'].values()): lacks.append('unit modules fail: ' + ', '.join(units[place]['failing']))
    return place, lacks


def main(root):
    root = Path(root); got = {p: json.loads((root / p / 'summary.json').read_text(encoding='utf-8')) for p in PARTS if (root / p / 'summary.json').exists()}
    missing = [p for p in PARTS if p not in got]
    if missing: print('incomplete, no verdict: ' + ', '.join(missing) + ' missing'); return 1
    place, lacks = decide(got['single'], {p: got[f'unit-{p}'] for p in G.PLACES}); md = ['# TEXTBOOK-DEFAULT, second run: taught knowledge, development evidence', '']
    for s, title in (('dev', 'The 724, work budget'), ('f', 'F0-F7, reused, warning only')):
        x = got['single']['sets'][s]; md += [f'## {title}', '', '| arm | right / wrong | score | newly right | lost | p | wall s |', '|---|---|---|---|---|---|---|']
        for a, v in x['arms'].items():
            c = x.get(f'{a} against today'); md.append(f'| {a} | {v["right"]} / {v["wrong"]} | ' + (f'{c["score"]:+d} | {c["gained"]} | {c["lost"]} | {c["p"]:.4f}' if c else '| | |') + f' | {v["wall_s"]:.0f} |')
        c = x['last against first']; md += ['', f'last against first: {c["score"]:+d} ({c["gained"]} newly right, {c["lost"]} lost, {c["more_wrong"]:+d} wrong)', '']
    md += ['| part | check | |', '|---|---|---|'] + [f'| {p} | {k} | {"PASS" if v else "FAIL"} |' for p, g in got.items() for k, v in g['checks'].items()] + ['']
    f = got['single']['sets']['f'][f'{place} against today']['score']
    text = f'candidate {place}: ' + ('may become the single-shot default' if not lacks else 'may NOT become the default; ' + '; '.join(lacks)) + ('' if f > 0 else f'. WARNING from F: score {f:+d}')
    md.append(f'**Verdict: {text}.**')
    (root / 'verdict.json').write_text(json.dumps({'candidate': place, 'lacks': lacks, 'f_score': f, 'verdict': text}, indent=1) + '\n', encoding='utf-8')
    (root / 'verdict.md').write_text('\n'.join(md) + '\n', encoding='utf-8'); print('\n'.join(md))
    return 1 if lacks else 0


if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
