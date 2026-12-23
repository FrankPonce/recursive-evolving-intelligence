"""Idea-judge benchmark on 262k Devpost projects (judge half of "grading an idea machine").

Question: can EX NIHILO-style novelty measures, computed from *idea content only*
(title + tagline + built-with tags), tell hackathon winners from non-winners inside the
same event, and do they add anything beyond effort (description length)?

Measures (direction fixed before any scoring: higher = predicted winner):
  prior_novelty       1 - max rare-token cosine to projects of events that ENDED BEFORE this
                      event started (grounded novelty: what the world had already seen).
  rival_distinct      1 - max rare-token cosine to the other projects in the same event.
  tag_atypicality     -min over tag pairs of log((n_ab+1)/(E_ab+1)), counts from earlier events
                      only (Uzzi et al. 2013 atypical combinations; higher = rarer combination).
Baselines: full description words (effort), number of tags, tagline words, title words.

Adversaries: `effort_stratified` AUC compares projects only within the same event AND the same
within-event full-description-length quintile; `effort_and_tagcount_stratified` also requires the
same number of tags (capped at 8), so a measure that merely tracks effort or tag count cannot score.

Split: events are hashed with a fixed salt; 25% DEV (used for development), 75% SEALED.
`--sealed` refuses to run unless PREREG_JUDGE.md exists and its frozen hash of this file matches.

Usage (engine .venv, stdlib only):
  python examples/idea_judge.py            # dev split
  python examples/idea_judge.py --freeze   # write prereg hash of this file
  python examples/idea_judge.py --sealed   # one-shot confirmation
"""
import hashlib
import json
import math
import random
import re
import sys
from array import array
from collections import Counter, defaultdict
from datetime import date
from itertools import combinations
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'data/external/devpost_200k'
COMPACT = D / 'compact_v1.jsonl'
OUT = ROOT / 'results/idea_judge'
PREREG = ROOT / 'PREREG_JUDGE.md'
SALT = 'exnihilo-judge-v1:'
DEV_EVENTS, SEALED_EVENTS = 400, 1500
DF_CAP = 1000          # tokens in more than this many projects are too common to signal sameness
MIN_PROJECTS = 10

MONTHS = {m: i + 1 for i, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}
STOP = set('''the and for with that this our your you are was were from into using use app can will
have has its their they them who what when where which how all any more most our out not but just
able make made makes help helps allow allows users user also over than then project platform system
based through about while web website application tool simple easy new way get one'''.split())
TOKEN = re.compile(r'[a-z][a-z0-9+#]{2,}')


def parse_dates(s):
    """'Oct 01 - Dec 04, 2024', 'Nov 02 - 11, 2024', 'Dec 28, 2023 - Jan 05, 2024' -> (start, end)."""
    if not s or ' - ' not in s: return None
    left, right = (x.strip() for x in s.split(' - ', 1))
    m = re.match(r'(?:([A-Za-z]{3})\w*\s+)?(\d{1,2}),\s*(\d{4})', right)
    if not m: return None
    left_m = re.match(r'([A-Za-z]{3})\w*\s+(\d{1,2})(?:,\s*(\d{4}))?', left)
    if not left_m: return None
    sm = MONTHS.get(left_m.group(1).lower()); em = MONTHS.get((m.group(1) or left_m.group(1)).lower())
    if not sm or not em: return None
    ey = int(m.group(3)); sy = int(left_m.group(3)) if left_m.group(3) else (ey - 1 if sm > em else ey)
    try: return date(sy, sm, int(left_m.group(2))).toordinal(), date(ey, em, int(m.group(2))).toordinal()
    except ValueError: return None


def tokens(r):
    text = f"{r.get('title') or ''} {r.get('brief_desc') or ''}".lower()
    words = {w for w in TOKEN.findall(text) if w not in STOP}
    return sorted(words | {'t:' + t.lower() for t in (r.get('tags') or [])})


def build_compact():
    """Idea content + effort features only; full descriptions are reduced to a word count."""
    hacks = {h['id']: h for h in json.load(open(D / 'hackathons.json', encoding='utf-8'))}
    with open(COMPACT, 'w', encoding='utf-8') as out:
        for line in open(D / 'projects.jsonl', encoding='utf-8'):
            r = json.loads(line); h = hacks.get(r['hackathon_id']); span = parse_dates(h and h.get('submission_period_dates'))
            if not span: continue
            out.write(json.dumps({'e': r['hackathon_id'], 's': span[0], 'n': span[1], 'w': int(r['is_winner']),
                                  'tok': tokens(r), 'tags': sorted({t.lower() for t in r.get('tags') or []}),
                                  'full': len((r.get('full_desc') or '').split()), 'brief': len((r.get('brief_desc') or '').split()),
                                  'title': len((r.get('title') or '').split())}) + '\n')


def load():
    if not COMPACT.exists(): build_compact()
    return [json.loads(l) for l in open(COMPACT, encoding='utf-8')]


def split_of(event):
    return 'dev' if hashlib.sha256(f'{SALT}{event}'.encode()).digest()[0] < 64 else 'sealed'


def eligible_events(rows, which):
    by = defaultdict(list)
    for i, r in enumerate(rows): by[r['e']].append(i)
    ok = sorted(e for e, ix in by.items() if split_of(e) == which and len(ix) >= MIN_PROJECTS
                and 0 < sum(rows[i]['w'] for i in ix) < len(ix))
    ok.sort(key=lambda e: hashlib.sha256(f'{SALT}pick:{e}'.encode()).hexdigest())
    return ok[:DEV_EVENTS if which == 'dev' else SEALED_EVENTS], by


class Index:
    """Rare-token TF-IDF postings over all projects; queries only see projects from events ended earlier."""
    def __init__(self, rows):
        df = Counter(t for r in rows for t in r['tok']); n = len(rows)
        self.idf = {t: math.log(n / c) for t, c in df.items()}
        self.rare = {t for t, c in df.items() if 2 <= c <= DF_CAP}
        self.ix, self.wt = defaultdict(lambda: array('i')), defaultdict(lambda: array('f'))
        self.end = array('i', (r['n'] for r in rows)); self.vec = []
        for i, r in enumerate(rows):
            v = self.vector(r['tok'])
            for t, w in v.items(): self.ix[t].append(i); self.wt[t].append(w)

    def vector(self, toks):
        w = {t: self.idf.get(t, 0.) for t in toks}; norm = math.sqrt(sum(x * x for x in w.values())) or 1.
        return {t: x / norm for t, x in w.items() if t in self.rare}

    def max_prior_cosine(self, toks, before):
        acc = defaultdict(float); end = self.end
        for t, q in self.vector(toks).items():
            for d, w in zip(self.ix[t], self.wt[t]):
                if end[d] < before: acc[d] += q * w
        return max(acc.values(), default=0.)


def pair_atypicality(tags, pair, single, total):
    if len(tags) < 2 or total == 0: return 0.
    worst = 0.
    for a, b in combinations(tags[:12], 2):
        expected = single[a] * single[b] / total
        worst = min(worst, math.log((pair[(a, b)] + 1) / (expected + 1)))
    return -worst


def auc(scores, labels):
    pos = [s for s, y in zip(scores, labels) if y]; neg = [s for s, y in zip(scores, labels) if not y]
    if not pos or not neg: return None
    neg_sorted = sorted(neg); import bisect
    wins = sum(bisect.bisect_left(neg_sorted, p) + .5 * (bisect.bisect_right(neg_sorted, p) - bisect.bisect_left(neg_sorted, p)) for p in pos)
    return wins / (len(pos) * len(neg))


def stratified_auc(scores, labels, strata):
    """Pairs only within the same stratum; returns (auc, n_pairs)."""
    groups = defaultdict(list)
    for s, y, g in zip(scores, labels, strata): groups[g].append((s, y))
    num = pairs = 0.
    for items in groups.values():
        a = auc([s for s, _ in items], [y for _, y in items])
        if a is None: continue
        k = sum(y for _, y in items) * sum(1 - y for _, y in items); num += a * k; pairs += k
    return (num / pairs if pairs else None), pairs


def quintile_strata(values):
    order = sorted(range(len(values)), key=lambda i: values[i]); q = [0] * len(values)
    for rank, i in enumerate(order): q[i] = rank * 5 // len(values)
    return q


def evaluate(which):
    rows = load(); events, by = eligible_events(rows, which)
    print(f'{len(rows)} projects; {which}: {len(events)} events', flush=True)
    index = Index(rows)
    # tag pair counts from events that ENDED before each event STARTED (incremental by date)
    order = sorted(by, key=lambda e: rows[by[e][0]]['n']); pending = 0
    pair, single, total = Counter(), Counter(), 0
    starts = sorted(events, key=lambda e: rows[by[e][0]]['s'])
    feats, per_event = defaultdict(dict), {}
    for k, e in enumerate(starts):
        start = rows[by[e][0]]['s']
        while pending < len(order) and rows[by[order[pending]][0]]['n'] < start:
            for i in by[order[pending]]:
                tg = rows[i]['tags'][:12]; total += 1; single.update(tg); pair.update(combinations(tg, 2))
            pending += 1
        ix = by[e]; rs = [rows[i] for i in ix]
        vecs = [index.vector(r['tok']) for r in rs]
        rival = []
        for a, va in enumerate(vecs):
            best = 0.
            for b, vb in enumerate(vecs):
                if a != b: best = max(best, sum(w * vb.get(t, 0.) for t, w in va.items()))
            rival.append(1 - best)
        f = {
            'prior_novelty': [1 - index.max_prior_cosine(r['tok'], start) for r in rs],
            'rival_distinct': rival,
            'tag_atypicality': [pair_atypicality(r['tags'], pair, single, total) for r in rs],
            'effort_full_words': [r['full'] for r in rs],
            'n_tags': [len(r['tags']) for r in rs],
            'tagline_words': [r['brief'] for r in rs],
            'title_words': [r['title'] for r in rs],
        }
        y = [r['w'] for r in rs]; strata = quintile_strata([r['full'] for r in rs])
        both = [(q, min(len(r['tags']), 8)) for q, r in zip(strata, rs)]
        per_event[e] = {name: {'auc': auc(v, y), 'strat': stratified_auc(v, y, strata),
                               'both': stratified_auc(v, y, both)} for name, v in f.items()}
        if k % 100 == 0: print(f'  {k}/{len(starts)} events', flush=True)
    return summarize(per_event, which)


def bootstrap(values, reps=2000, seed=7):
    rng = random.Random(seed); n = len(values)
    means = sorted(mean(rng.choice(values) for _ in range(n)) for _ in range(reps))
    return mean(values), means[int(.025 * reps)], means[int(.975 * reps)]


def summarize(per_event, which):
    names = list(next(iter(per_event.values())))
    table = {}
    for name in names:
        plain = [v[name]['auc'] for v in per_event.values() if v[name]['auc'] is not None]
        strat = [v[name]['strat'][0] for v in per_event.values() if v[name]['strat'][0] is not None]
        both = [v[name]['both'][0] for v in per_event.values() if v[name]['both'][0] is not None]
        table[name] = {'auc': bootstrap(plain), 'effort_stratified_auc': bootstrap(strat),
                       'effort_and_tagcount_stratified_auc': bootstrap(both), 'events': len(plain)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{which}.json').write_text(json.dumps({'table': table, 'per_event': per_event}, indent=1), encoding='utf-8')
    print(f'\n{which}: within-event AUC vs winner flag (mean [95% CI over events])')
    for name, v in sorted(table.items(), key=lambda x: -x[1]['auc'][0]):
        a, s, b = v['auc'], v['effort_stratified_auc'], v['effort_and_tagcount_stratified_auc']
        print(f'  {name:18s} AUC {a[0]:.3f} [{a[1]:.3f}, {a[2]:.3f}]   effort-strat {s[0]:.3f} [{s[1]:.3f}, {s[2]:.3f}]'
              f'   effort+tagcount-strat {b[0]:.3f} [{b[1]:.3f}, {b[2]:.3f}]')
    return table


def file_hash():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def main():
    if '--freeze' in sys.argv:
        PREREG.write_text(PREREG.read_text(encoding='utf-8').replace('FROZEN_SHA256', file_hash()), encoding='utf-8')
        print('frozen', file_hash()); return
    if '--sealed' in sys.argv:
        if not PREREG.exists() or file_hash() not in PREREG.read_text(encoding='utf-8'):
            sys.exit('refusing: PREREG_JUDGE.md missing or this file changed since it was frozen')
        if (OUT / 'sealed.json').exists(): sys.exit('refusing: sealed evaluation already ran (one shot)')
        evaluate('sealed'); return
    evaluate('dev')


if __name__ == '__main__':
    main()
