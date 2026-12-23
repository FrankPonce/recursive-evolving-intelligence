"""Generator retrodiction on Devpost: can a generator name, BEFORE an event, combinations winners will use?

For each event, each generator sees only what existed before the event started: the event's themes and
projects from events that ended earlier. It outputs K technology pairs (built-with tag pairs). A project
"hits" if it uses a predicted pair. Score = Mantel-Haenszel risk ratio of hitting for winners vs
non-winners, stratified by event and tag count (adversary: winners list more tags, so they hit more by
chance), plus the winner hit rate (how often the generator names something a winner actually did).

Generators:
  resample   pairs sampled in proportion to how often they were used before (themed events)      [control]
  popular    pairs most used by earlier WINNERS (themed events)                                     [control]
  adjacent   EX NIHILO adjacent possible: two technologies each RISING in the event's themes over the
             last year, under-combined so far (fewer joint uses than independence predicts)
Split and salt match idea_judge.py. --sealed is one-shot and needs PREREG_GENERATOR.md's frozen hash.
Usage: python examples/idea_generator.py [--k 50] [--freeze | --sealed]
"""
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from datetime import date
from itertools import combinations
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
from idea_judge import load, eligible_events, bootstrap, OUT, D  # noqa: E402

K = int(sys.argv[sys.argv.index('--k') + 1]) if '--k' in sys.argv else 50
TOP_TAGS = 40
MAX_TAGS = 12


def month(ordinal):
    d = date.fromordinal(ordinal); return d.year * 12 + d.month


def themes_of():
    return {h['id']: [t['name'] for t in h.get('themes') or []] or ['(none)']
            for h in json.load(open(D / 'hackathons.json', encoding='utf-8'))}


class History:
    """Everything known before a date: cumulative pair/tag counts, winner pairs, per-theme monthly tag counts."""
    def __init__(self):
        self.pair, self.single, self.total = Counter(), Counter(), 0
        self.win_pair_theme = defaultdict(Counter); self.pair_theme = defaultdict(Counter)
        self.theme_month = defaultdict(lambda: defaultdict(Counter))

    def add(self, r, themes):
        tg = r['tags'][:MAX_TAGS]; m = month(r['n']); pairs = list(combinations(tg, 2))
        self.total += 1; self.single.update(tg); self.pair.update(pairs)
        for th in themes:
            self.theme_month[th][m].update(tg); self.pair_theme[th].update(pairs)
            if r['w']: self.win_pair_theme[th].update(pairs)

    def window(self, themes, start_month, lo, hi):
        c = Counter()
        for th in themes:
            for m in range(start_month - hi, start_month - lo): c.update(self.theme_month[th].get(m, {}))
        return c


def gen_resample(h, themes, sm, rng):
    pool = Counter()
    for th in themes: pool.update(h.pair_theme[th])
    if not pool: return set()
    items = sorted(pool.items()); keys = [p for p, _ in items]; weights = [c for _, c in items]
    out = set()
    for _ in range(K * 20):
        out.add(rng.choices(keys, weights)[0])
        if len(out) == K: break
    return out


def gen_popular(h, themes, sm, rng):
    pool = Counter()
    for th in themes: pool.update(h.win_pair_theme[th])
    return {p for p, _ in sorted(pool.items(), key=lambda x: (-x[1], x[0]))[:K]}


def gen_adjacent(h, themes, sm, rng):
    recent, older = h.window(themes, sm, 0, 12), h.window(themes, sm, 12, 24)
    cand = [t for t, _ in sorted(recent.items(), key=lambda x: (-x[1], x[0]))[:TOP_TAGS]]
    if len(cand) < 2 or h.total == 0: return set()
    rsum, osum = sum(recent.values()) or 1, sum(older.values()) or 1
    growth = {t: math.log(((recent[t] + 1) / rsum) / ((older[t] + 1) / osum)) for t in cand}
    scored = []
    for a, b in combinations(sorted(cand), 2):
        expected = h.single[a] * h.single[b] / h.total; seen = h.pair[(a, b)]
        if seen >= expected: continue                       # already a convention
        scored.append((growth[a] + growth[b] + math.log((expected + 1) / (seen + 1)), (a, b)))
    return {p for _, p in sorted(scored, reverse=True)[:K]}


GENERATORS = {'resample': gen_resample, 'popular': gen_popular, 'adjacent': gen_adjacent}


def run(which):
    rows = load(); events, by = eligible_events(rows, which); th = themes_of()
    print(f'{which}: {len(events)} events, K={K}', flush=True)
    order = sorted(by, key=lambda e: rows[by[e][0]]['n']); pending = 0; h = History()
    per_event = {}
    for k, e in enumerate(sorted(events, key=lambda e: rows[by[e][0]]['s'])):
        start = rows[by[e][0]]['s']
        while pending < len(order) and rows[by[order[pending]][0]]['n'] < start:
            ev = order[pending]
            for i in by[ev]: h.add(rows[i], th.get(ev, ['(none)']))
            pending += 1
        themes = th.get(e, ['(none)']); rs = [rows[i] for i in by[e]]
        res = {}
        for name, g in GENERATORS.items():
            pred = g(h, themes, month(start), random.Random(f'{e}:{name}'))
            hits = [int(any(p in pred for p in combinations(r['tags'][:MAX_TAGS], 2))) for r in rs]
            res[name] = [(r['w'], min(len(r['tags']), 8), hit) for r, hit in zip(rs, hits)]
        per_event[e] = res
        if k % 100 == 0: print(f'  {k}/{len(events)}', flush=True)
    return summarize(per_event, which)


def mh_rr(cells):
    """Mantel-Haenszel risk ratio of hit for winners vs non-winners over strata (event, tag-count)."""
    num = den = 0.
    for strata in cells:
        groups = defaultdict(list)
        for w, nt, hit in strata: groups[nt].append((w, hit))
        for items in groups.values():
            n1 = sum(w for w, _ in items); n0 = len(items) - n1; n = len(items)
            if not n1 or not n0: continue
            a = sum(hit for w, hit in items if w); c = sum(hit for w, hit in items if not w)
            num += a * n0 / n; den += c * n1 / n
    return num / den if den else float('nan')


def summarize(per_event, which):
    table = {}; ev = list(per_event)
    rng0 = random.Random(11); samples = [[rng0.randrange(len(ev)) for _ in ev] for _ in range(1000)]
    for name in GENERATORS:
        cells = [per_event[e][name] for e in ev]
        win = [h for c in cells for w, _, h in c if w]; non = [h for c in cells for w, _, h in c if not w]
        rng = random.Random(11); boots = []
        for idx in samples:
            boots.append(mh_rr([cells[i] for i in idx]))
        boots = sorted(b for b in boots if b == b)
        table[name] = {'mh_rr': mh_rr(cells), 'ci': [boots[int(.025 * len(boots))], boots[int(.975 * len(boots))]],
                       'winner_hit_rate': mean(win), 'nonwinner_hit_rate': mean(non)}
    diffs = []
    for idx in samples:   # paired: same resampled events for both generators
        a = mh_rr([per_event[ev[i]]['adjacent'] for i in idx]); b = mh_rr([per_event[ev[i]]['popular'] for i in idx])
        if a == a and b == b: diffs.append(a - b)
    diffs.sort(); table['adjacent_minus_popular'] = {'diff': table['adjacent']['mh_rr'] - table['popular']['mh_rr'],
        'ci': [diffs[int(.025 * len(diffs))], diffs[int(.975 * len(diffs))]]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'generator_{which}_k{K}.json').write_text(json.dumps(table, indent=1), encoding='utf-8')
    print(f'\n{which} (K={K}): risk ratio winner vs non-winner of using a predicted pair, MH-stratified by event x tag count')
    for name, v in table.items():
        if name == 'adjacent_minus_popular':
            print(f"  adjacent - popular RR difference {v['diff']:.3f} [{v['ci'][0]:.3f}, {v['ci'][1]:.3f}]"); continue
        print(f"  {name:9s} RR {v['mh_rr']:.3f} [{v['ci'][0]:.3f}, {v['ci'][1]:.3f}]   winner hit {v['winner_hit_rate']:.3f}   non-winner hit {v['nonwinner_hit_rate']:.3f}")
    return table


PREREG = Path(__file__).resolve().parents[1] / 'PREREG_GENERATOR.md'


def file_hash():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


if __name__ == '__main__':
    if '--freeze' in sys.argv:
        PREREG.write_text(PREREG.read_text(encoding='utf-8').replace('FROZEN_SHA256', file_hash()), encoding='utf-8')
        print('frozen', file_hash()); sys.exit()
    if '--sealed' in sys.argv:
        if not PREREG.exists() or file_hash() not in PREREG.read_text(encoding='utf-8'):
            sys.exit('refusing: PREREG_GENERATOR.md missing or this file changed since it was frozen')
        if (OUT / f'generator_sealed_k{K}.json').exists(): sys.exit('refusing: sealed generator test already ran')
        run('sealed')
    else:
        run('dev')
