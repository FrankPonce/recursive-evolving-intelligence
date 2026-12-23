"""Backtest situation-level ideas (exnihilo/situations.py) on the Devpost timeline.

Same outcomes as imagine_backtest.py (realized within the window; MH winner risk ratio stratified by event x tag count x
capability count x domain count x closes-any-loop; the last adversary was added after dev showed that closing ANY sense->act
loop is winner-associated, so the question becomes whether closing an UNBUILT loop adds anything). DEV: cutoffs 2016-2022 (all events; these years were already used by earlier backtests).
SEALED: cutoff 2024-01-01, window 2024-01-01 to 2025-01-31 (end of the corpus). Events in 2024 have never been inside any
earlier evaluation window (the latest earlier window ended 2024-01-01).
Usage: python examples/situations_backtest.py [--freeze | --sealed]   (PREREG_SITUATIONS.md; one shot)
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
from exnihilo import situations as S  # noqa: E402
from exnihilo.imagination import profile  # noqa: E402
from exnihilo import imagination as I  # noqa: E402
from idea_judge import load  # noqa: E402
from idea_generator import mh_rr  # noqa: E402

CUTS = {'dev': [date(y, 1, 1) for y in (2016, 2018, 2020, 2022)], 'sealed': [date(2024, 1, 1)]}
WINDOW = {'dev': 730, 'sealed': 400}
OUT = ROOT / 'results/situations'
PREREG = ROOT / 'PREREG_SITUATIONS.md'


def evaluate(rows, which):
    per_cut = {}
    for cut in CUTS[which]:
        T = cut.toordinal(); h = S.Situations(rows, T); hp = I.History(rows, T)
        window = [r for r in rows if T <= r['s'] and r['n'] < T + WINDOW[which]]
        prof = {id(r): profile(r) for r in window}; res = {}
        for kind in S.GENERATORS + ('pairs_adjacent',):
            # pairs_adjacent = the frozen Gen 29 `adjacent` generator (I1 in PREREG_IMAGINE.md), replicated on fresh years
            ideas = hp_ideas = I.generate(hp, 'adjacent', seed=T) if kind == 'pairs_adjacent' else h.generate(kind, seed=T)
            built, won = set(), set(); cells = defaultdict(list)
            for r in window:
                doms, caps = prof[id(r)]
                found = I.ideas_of(doms, caps) if kind == 'pairs_adjacent' else S.loops_of(doms, caps)
                mine = [i for i in found if i in ideas]
                built |= set(mine)
                if r['w']: won |= set(mine)
                strata = (min(len(r['tags']), 8), min(len(caps), 4), min(len(doms), 3))      # exactly I1's strata for pairs
                if kind != 'pairs_adjacent':   # adversary for loops: closing ANY sense->act loop is itself winner-associated
                    strata += (any(True for _ in S.loops_of(doms, caps)),)
                cells[r['e']].append((r['w'], strata, int(bool(mine))))
            res[kind] = {'n': len(ideas), 'realized': len(built) / max(len(ideas), 1), 'won': len(won) / max(len(ideas), 1), 'cells': cells}
        per_cut[cut.isoformat()] = res
        print(cut, {k: (v['n'], round(v['realized'], 3), round(v['won'], 3), round(mh_rr(list(v['cells'].values())), 3)) for k, v in res.items()}, flush=True)
    rng = random.Random(30); events = [(c, e) for c, v in per_cut.items() for e in v['loop_frequency']['cells']]
    samples = [[events[rng.randrange(len(events))] for _ in events] for _ in range(1000)]
    rr = lambda kind, idx: mh_rr([per_cut[c][kind]['cells'][e] for c, e in idx])
    pct = lambda xs: [xs[int(.025 * len(xs))], xs[int(.975 * len(xs)) - 1]] if xs else [float('nan')] * 2
    table = {}
    for kind in S.GENERATORS + ('pairs_adjacent',):
        boots = sorted(x for x in (rr(kind, s) for s in samples) if x == x)
        table[kind] = {'winner_rr': rr(kind, events), 'rr_ci': pct(boots), 'n_ideas': mean(v[kind]['n'] for v in per_cut.values()),
                       'realized': mean(v[kind]['realized'] for v in per_cut.values()), 'won': mean(v[kind]['won'] for v in per_cut.values())}
    OUT.mkdir(parents=True, exist_ok=True); (OUT / f'{which}.json').write_text(json.dumps(table, indent=1), encoding='utf-8')
    print(f'\n{which}:')
    for kind, v in table.items():
        print(f"  {kind:14s} ideas {v['n_ideas']:.0f}  winner RR {v['winner_rr']:.3f} [{v['rr_ci'][0]:.3f}, {v['rr_ci'][1]:.3f}]  "
              f"realized {v['realized']:.3f}  won {v['won']:.3f}")
    return table


def file_hash():
    return ':'.join(hashlib.sha256(p.read_bytes()).hexdigest()[:32] for p in (Path(__file__), ROOT / 'exnihilo/situations.py', ROOT / 'exnihilo/imagination.py'))


if __name__ == '__main__':
    if '--freeze' in sys.argv:
        PREREG.write_text(PREREG.read_text(encoding='utf-8').replace('FROZEN_SHA256', file_hash()), encoding='utf-8'); print(file_hash()); sys.exit()
    if '--sealed' in sys.argv:
        if not PREREG.exists() or file_hash() not in PREREG.read_text(encoding='utf-8'): sys.exit('refusing: not frozen or changed')
        if (OUT / 'sealed.json').exists(): sys.exit('refusing: already ran')
        evaluate(load(), 'sealed')
    else:
        evaluate(load(), 'dev')
