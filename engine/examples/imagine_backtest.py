"""Backtest the imagination engine on the Devpost timeline: imagine at cutoff T, check what happened in the 2 years after.

For each cutoff T, every generator sees only projects that ended before T and proposes idea skeletons (domain, capability A,
capability B) that NOBODY had built in that domain before T. Then, over projects in (T, T+730 days]:
  realized      share of skeletons later built by at least one project (were they real, buildable adjacent possibles?)
  won           share of skeletons later built by at least one prize winner
  winner_rr     Mantel-Haenszel risk ratio that a project builds one of the skeletons, winners vs non-winners,
                stratified by event x tag count x capability-tag count x domain count (adversary: winners list more tags,
                and projects naming more domains or capabilities have more chances to hit by accident)
Events are split by a NEW salt (exnihilo-imagine-v1): dev events at dev cutoffs 2016-2018; sealed events at 2019-2022.
Usage: python examples/imagine_backtest.py [--sealed]   (sealed needs PREREG_IMAGINE.md with this file's hash; one shot)
"""
import hashlib
import json
import random
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import imagination as I  # noqa: E402
from idea_judge import load  # noqa: E402
from idea_generator import mh_rr  # noqa: E402

SALT = 'exnihilo-imagine-v1:'
CUTS = {'dev': [date(y, 1, 1) for y in (2016, 2017, 2018)], 'sealed': [date(y, 1, 1) for y in (2019, 2020, 2021, 2022)]}
OUT = ROOT / 'results/imagine'
PREREG = ROOT / 'PREREG_IMAGINE.md'
WINDOW = 730


def split_of(event):
    return 'dev' if hashlib.sha256(f'{SALT}{event}'.encode()).digest()[0] < 128 else 'sealed'


def evaluate(rows, which):
    per_cut = {}
    for cut in CUTS[which]:
        T = cut.toordinal(); h = I.History(rows, T)
        window = [r for r in rows if T <= r['s'] and r['n'] < T + WINDOW]
        mine = [r for r in window if split_of(r['e']) == which]
        profiles = {id(r): I.profile(r) for r in window}
        res = {}
        for kind in I.GENERATORS:
            ideas = I.generate(h, kind, seed=T)
            built, won = set(), set()
            for r in window:
                for idea in I.ideas_of(*profiles[id(r)]):
                    if idea in ideas: built.add(idea); won.add(idea) if r['w'] else None
            cells = defaultdict(list)
            for r in mine:
                hit = int(any(i in ideas for i in I.ideas_of(*profiles[id(r)])))
                doms, caps = profiles[id(r)]   # adversary: more domains/capabilities = more chances to hit by accident
                cells[r['e']].append((r['w'], (min(len(r['tags']), 8), min(len(caps), 4), min(len(doms), 3)), hit))
            res[kind] = {'n_ideas': len(ideas), 'realized': len(built) / max(len(ideas), 1), 'won': len(won) / max(len(ideas), 1),
                         'cells': cells, 'hit_rate': mean(h for c in cells.values() for _, _, h in c) if cells else 0}
        per_cut[cut.isoformat()] = res
        print(cut, {k: (round(v['realized'], 3), round(v['won'], 3), round(mh_rr(list(v['cells'].values())), 3)) for k, v in res.items()}, flush=True)
    return summarize(per_cut, which)


def summarize(per_cut, which):
    rng = random.Random(29); table = {}
    events = {k: [(c, e) for c, v in per_cut.items() for e in v['frequency']['cells']] for k in ('all',)}['all']
    samples = [[events[rng.randrange(len(events))] for _ in events] for _ in range(1000)]
    rr = lambda kind, idx: mh_rr([per_cut[c][kind]['cells'][e] for c, e in idx])
    pct = lambda xs: [xs[int(.025 * len(xs))], xs[int(.975 * len(xs)) - 1]] if xs else [float('nan')] * 2
    for kind in I.GENERATORS:
        boots = sorted(x for x in (rr(kind, s) for s in samples) if x == x)
        table[kind] = {'winner_rr': rr(kind, events), 'rr_ci': pct(boots), 'valid_boots': len(boots),
                       'realized': mean(v[kind]['realized'] for v in per_cut.values()),
                       'won': mean(v[kind]['won'] for v in per_cut.values()),
                       'hit_rate': mean(v[kind]['hit_rate'] for v in per_cut.values())}
    for ctrl in ('frequency', 'obvious'):
        diffs = sorted(x for x in (rr('portfolio', s) - rr(ctrl, s) for s in samples) if x == x)
        table[f'portfolio_minus_{ctrl}'] = {'diff': table['portfolio']['winner_rr'] - table[ctrl]['winner_rr'], 'ci': pct(diffs)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{which}.json').write_text(json.dumps(table, indent=1), encoding='utf-8')
    print(f'\n{which}: per generator (mean over cutoffs)')
    for kind, v in table.items():
        if 'minus' in kind: print(f"  {kind:26s} {v['diff']:+.3f} [{v['ci'][0]:+.3f}, {v['ci'][1]:+.3f}]"); continue
        print(f"  {kind:10s} winner RR {v['winner_rr']:.3f} [{v['rr_ci'][0]:.3f}, {v['rr_ci'][1]:.3f}]  realized {v['realized']:.3f}  "
              f"won {v['won']:.3f}  project hit rate {v['hit_rate']:.3f}")
    return table


def file_hash():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest() + ':' + hashlib.sha256((ROOT / 'exnihilo/imagination.py').read_bytes()).hexdigest()


if __name__ == '__main__':
    if '--freeze' in sys.argv:
        PREREG.write_text(PREREG.read_text(encoding='utf-8').replace('FROZEN_SHA256', file_hash()), encoding='utf-8'); print(file_hash()); sys.exit()
    if '--sealed' in sys.argv:
        if not PREREG.exists() or file_hash() not in PREREG.read_text(encoding='utf-8'): sys.exit('refusing: not frozen or changed')
        if (OUT / 'sealed.json').exists(): sys.exit('refusing: already ran')
        evaluate(load(), 'sealed')
    else:
        evaluate(load(), 'dev')
