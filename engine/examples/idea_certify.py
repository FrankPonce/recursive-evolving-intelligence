"""EX NIHILO idea certifier: an LLM proposes hackathon ideas, the engine certifies them. It never generates or ranks.

Principles turned into checks (see VISION_V5.md, Gen 28):
  - Usefulness must not grade itself: the certifier only measures; a frozen scorer judges later.
  - Every measure gets an adversary: `conventional` flags technology pairs most used by earlier WINNERS
    (sealed Devpost test: winners use these LESS than comparable non-winners, RR 0.94).
  - Adjacent possible: `adjacent` pairs = two technologies rising at top hackathons in the last year, still
    combined less often than independence predicts (beat copying past winners on sealed events, +0.157 RR).
  - Explore differences the incumbent ignores: `underpriced` tags = technologies whose shrunken winner rate at top
    hackathons exceeds the base rate although few teams use them (Gen 17 applied to judges). In practice these are
    mostly sponsor technologies with their own prize tracks.
  - No single gradient: at most 3 adjacent pairs per technology, so one rising tool cannot own the menu.
  - Novelty is reported, not rewarded (sealed: text novelty predicted nothing once effort is controlled).

Everything uses only data from before CUTOFF. The sealed event (treehacks-2026) and later events are excluded
by name before any row is read into the context.

Usage:  python examples/idea_certify.py menu [--event cal-hacks-13]
        python examples/idea_certify.py check ideas.json [--event cal-hacks-13]   (ideas: [{"title","tagline","tags":[...]}])
Events and cutoffs: see EVENTS (default treehacks-2026).
"""
import ast
import json
import math
import pickle
import sys
from collections import Counter, defaultdict
from datetime import date
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from idea_judge import load, tokens, Index, pair_atypicality, parse_dates, D, ROOT  # noqa: E402

# devpost-hacks events with approximate public end dates; events after the cutoff or of unknown date are excluded.
ELITE_DATES = {'treehacks-2024': date(2024, 2, 18), 'pennapps-xxv': date(2024, 9, 22), 'treehacks-2025': date(2025, 2, 16),
               'hackgt-12': date(2025, 9, 28), 'cal-hacks-12-0': date(2025, 10, 26), 'madhacks-fall-2025': date(2025, 11, 9),
               'treehacks-2026': date(2026, 2, 15)}
# Target events: cutoff = event start (public schedule); excluded events never enter the context.
# hacktech-by-caltech-2026 has no winner labels (scraped before results), so it is never used.
EVENTS = {
    'treehacks-2026': {'cutoff': date(2026, 2, 13), 'exclude': {'treehacks-2026', 'hacktech-by-caltech-2026'}, 'cache': 'certifier_v2.pkl'},
    'hackgt-13': {'cutoff': date(2026, 9, 25), 'exclude': {'hacktech-by-caltech-2026'}, 'cache': 'certifier_hackgt13.pkl'},
    'cal-hacks-13': {'cutoff': date(2026, 10, 23), 'exclude': {'hacktech-by-caltech-2026'}, 'cache': 'certifier_calhacks13.pkl'},
}


def select(event):
    global EVENT, CUTOFF, SEALED, CACHE
    EVENT = event; cfg = EVENTS[event]
    CUTOFF, SEALED = cfg['cutoff'].toordinal(), cfg['exclude']
    CACHE = ROOT / 'results/idea_judge' / cfg['cache']


select(sys.argv[sys.argv.index('--event') + 1] if '--event' in sys.argv else 'treehacks-2026')
TOP = 50
MAX_TAGS = 12


def as_list(v):
    if isinstance(v, list): return v
    try:
        x = ast.literal_eval(v or '[]'); return [str(i) for i in x] if isinstance(x, (list, tuple)) else []
    except (ValueError, SyntaxError): return []


def elite_rows():
    out = []
    for line in open(D.parent / 'devpost_hacks/all_train.jsonl', encoding='utf-8'):
        r = json.loads(line)
        if r['hackathon'] in SEALED or r['hackathon'] not in ELITE_DATES: continue   # sealed rows are never kept
        end = ELITE_DATES[r['hackathon']].toordinal()
        if end >= CUTOFF: continue
        tags = sorted({t.lower() for t in as_list(r['built_with'])})
        out.append({'e': r['hackathon'], 'n': end, 's': end, 'w': int(str(r['is_winner']) == 'True'), 'tags': tags,
                    'title': r['title'], 'tok': tokens({'title': r['title'], 'brief_desc': r['tagline'], 'tags': tags})})
    return out


def titles_262k():
    hacks = {h['id']: h for h in json.load(open(D / 'hackathons.json', encoding='utf-8'))}
    out = []
    for line in open(D / 'projects.jsonl', encoding='utf-8'):
        r = json.loads(line); h = hacks.get(r['hackathon_id'])
        if parse_dates(h and h.get('submission_period_dates')): out.append(r.get('title') or '')
    return out


def build():
    rows = [r for r in load() if r['n'] < CUTOFF]; titles = titles_262k()[:len(rows)]
    for r, t in zip(rows, titles): r['title'] = t
    elite = elite_rows(); everything = rows + elite
    single, pair, win_pair = Counter(), Counter(), Counter()
    for r in everything:
        tg = r['tags'][:MAX_TAGS]; single.update(tg); pair.update(combinations(tg, 2))
        if r['w']: win_pair.update(combinations(tg, 2))
    # growth at top hackathons: last 12 months vs the 12 before
    recent, older = Counter(), Counter()
    for r in elite:
        age = CUTOFF - r['n']
        (recent if age < 365 else older if age < 730 else Counter()).update(r['tags'])
    rs, os_ = sum(recent.values()) or 1, sum(older.values()) or 1
    cand = [t for t, _ in recent.most_common(80)]
    growth = {t: math.log(((recent[t] + 1) / rs) / ((older[t] + 1) / os_)) for t in cand}
    total = len(everything); adj = []
    for a, b in combinations(sorted(cand), 2):
        exp = single[a] * single[b] / total; seen = pair[(a, b)]
        if seen < exp: adj.append((growth[a] + growth[b] + math.log((exp + 1) / (seen + 1)), (a, b)))
    adjacent, per_tag = [], Counter()          # diversity cap: one rising technology must not own the menu
    for _, (a, b) in sorted(adj, reverse=True):
        if per_tag[a] < 3 and per_tag[b] < 3: adjacent.append((a, b)); per_tag[a] += 1; per_tag[b] += 1
        if len(adjacent) == TOP: break
    conventional = [p for p, _ in sorted(win_pair.items(), key=lambda x: (-x[1], x[0]))[:TOP]]
    # under-priced at top hackathons: shrunken winner rate above base, used by few teams
    uses, wins = Counter(), Counter()
    for r in elite:
        for t in r['tags']: uses[t] += 1; wins[t] += r['w']
    base = sum(r['w'] for r in elite) / len(elite); alpha = 20
    under = sorted(((wins[t] + alpha * base) / (uses[t] + alpha) / base, t) for t in uses if 5 <= uses[t] <= 60)
    underpriced = [(t, round(x, 2), uses[t]) for x, t in reversed(under[-20:]) if x > 1.1]
    index = Index(everything)
    ctx = {'single': single, 'pair': pair, 'total': total, 'adjacent': adjacent, 'conventional': conventional,
           'underpriced': underpriced, 'titles': [r['title'] for r in everything], 'index': index, 'vocab': set(single)}
    index.ix, index.wt = dict(index.ix), dict(index.wt)
    CACHE.parent.mkdir(parents=True, exist_ok=True); pickle.dump(ctx, open(CACHE, 'wb'))
    return ctx


def context():
    return pickle.load(open(CACHE, 'rb')) if CACHE.exists() else build()


def nearest(ctx, toks, k=3):
    ix = ctx['index']; acc = defaultdict(float)
    for t, q in ix.vector(toks).items():
        for d, w in zip(ix.ix.get(t, ()), ix.wt.get(t, ())): acc[d] += q * w
    return [(ctx['titles'][d], round(s, 2)) for d, s in sorted(acc.items(), key=lambda x: -x[1])[:k]]


def certify(ctx, idea):
    tags = sorted({t.lower() for t in idea.get('tags') or []}); pairs = set(combinations(tags[:MAX_TAGS], 2))
    toks = tokens({'title': idea.get('title'), 'brief_desc': idea.get('tagline'), 'tags': tags})
    near = nearest(ctx, toks)
    return {'title': idea.get('title'),
            'nearest_prior_projects': near, 'novelty': round(1 - (near[0][1] if near else 0), 2),
            'conventional_pairs_used': sorted(p for p in pairs if p in set(map(tuple, ctx['conventional']))),
            'adjacent_pairs_used': sorted(p for p in pairs if p in set(map(tuple, ctx['adjacent']))),
            'underpriced_tags_used': [t for t in tags if t in {u[0] for u in ctx['underpriced']}],
            'atypicality': round(pair_atypicality(tags, ctx['pair'], ctx['single'], ctx['total']), 2),
            'unknown_tags': [t for t in tags if t not in ctx['vocab']]}


def main():
    ctx = context()
    if sys.argv[1:2] == ['menu']:
        print(json.dumps({'adjacent_pairs': ctx['adjacent'], 'conventional_pairs_to_avoid': ctx['conventional'],
                          'underpriced_tags (tag, winner-rate ratio, uses)': ctx['underpriced']}, indent=0))
    elif sys.argv[1:2] == ['check']:
        ideas = json.load(open(sys.argv[2], encoding='utf-8'))
        print(json.dumps([certify(ctx, i) for i in ideas], indent=1))
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
