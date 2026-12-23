"""Real-data adapter: find dimensions incumbent metrics ignore, in your own CSV data.

Situations come from a CSV: either one numeric series per entity (customer -> monthly
spend, site -> hourly load) or one text per row. Incumbent metrics (total, count,
peak, average, ...) are *binned into quantiles*, as markets segment, with bin edges
fitted on the training split only. Situations in the same bin on every incumbent
metric are "lumped". The engine explores the training split; each discovered program
is binned the same way and kept only if it splits lumped pairs in BOTH halves of the
held-out data (replication). A random6 control runs the identical pipeline.

Outputs are hypotheses with executable witnesses. Whether a dimension matters to a
customer, buyer or judge is not something this module can establish.

  python -m exnihilo.realdata series DATA.csv --entity customer --value amount --time month --out report.md
  python -m exnihilo.realdata text   DATA.csv --column review --out report.md
"""
from __future__ import annotations
import argparse
import bisect
import csv
import itertools
import json
import random
from pathlib import Path
from .cosmos import dump, execute, kind, bounded, size, OPS
from .domains import installed, explore, programs

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)

SERIES_OPERATORS = {
    'd_max': (('list',), 'number', lambda x: max(v for v in x if isinstance(v, (int, float))) if x else 0),
    'd_min': (('list',), 'number', lambda x: min(v for v in x if isinstance(v, (int, float))) if x else 0),
    'd_mean': (('list',), 'number', lambda x: round(sum(v for v in x if isinstance(v, (int, float))) / len(x), 6) if x else 0),
}
SERIES_BASELINES = [('total', ['sum', ['input']]), ('count', ['length', ['input']]),
                    ('peak', ['d_max', ['input']]), ('average', ['d_mean', ['input']]), ('trough', ['d_min', ['input']])]
TEXT_BASELINES = [('length', ['length', ['input']]), ('words', ['length', ['words', ['input']]])]

GLOSS = {'sum': 'total', 'length': 'count', 'unique': 'distinct values', 'sort': 'sorted', 'reverse': 'reversed',
         'delta': 'step-to-step changes', 'adjacent': 'consecutive pairs', 'histogram': 'frequency table',
         'values': 'values', 'keys': 'keys', 'flatten': 'flattened', 'abs': 'absolute value', 'words': 'words',
         'chars': 'characters', 'lower': 'lowercased', 'd_max': 'maximum', 'd_min': 'minimum', 'd_mean': 'average',
         'intersect': 'common elements', 'concat': 'joined', 'zip': 'paired up', 'pair': 'pair', 'equal': 'equal?',
         'add': 'sum of', 'subtract': 'difference of', 'columns': 'columns', 'rows': 'rows', 'items': 'items',
         'render': 'as text', 'graph': 'transition graph', 'lines': 'lines'}


def describe(p):
    if p == ['input']: return 'input'
    inner = ', '.join(describe(a) for a in p[1:])
    return f"{GLOSS.get(p[0], p[0])}({inner})"


def _number(text):
    try: return float(text)
    except (TypeError, ValueError): return None


def load_series(path, entity, value, time=None, max_len=48, min_len=3, max_entities=600, digits=0, outcome=None):
    """Group rows by entity, order by time (numeric if possible), keep the last max_len
    values rounded to `digits`. Returns (situations, entity_ids, notes, outcomes).
    `outcome` (optional) is a per-entity column used ONLY to report alignment afterwards."""
    groups = {}; skipped = 0; outcomes = {}
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for col in (entity, value) + ((time,) if time else ()) + ((outcome,) if outcome else ()):
            if col not in (reader.fieldnames or []): raise ValueError(f'column not found: {col}')
        for i, row in enumerate(reader):
            v = _number(row[value])
            if v is None: skipped += 1; continue
            key = row[time] if time else i; t = _number(key)
            groups.setdefault(row[entity], []).append(((0, t) if t is not None else (1, str(key)), v))
            if outcome: outcomes.setdefault(row[entity], row[outcome])
    situations, ids, seen = [], [], set(); dup = 0; outs = []
    for ent in sorted(groups)[:max_entities * 4]:
        series = [round(v, digits) if digits else int(round(v)) for _, v in sorted(groups[ent], key=lambda r: r[0])][-max_len:]
        if len(series) < min_len: continue
        key = dump(series)
        if key in seen: dup += 1; continue
        try: bounded(series)
        except ValueError: continue
        seen.add(key); situations.append(series); ids.append(ent); outs.append(outcomes.get(ent))
        if len(situations) >= max_entities: break
    return situations, ids, {'entities': len(groups), 'kept': len(situations), 'duplicates_dropped': dup, 'rows_skipped': skipped}, (outs if outcome else None)


def load_text(path, column, max_rows=600, max_chars=400):
    situations, seen, dup = [], set(), 0
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if column not in (reader.fieldnames or []): raise ValueError(f'column not found: {column}')
        for row in reader:
            t = (row[column] or '').strip()[:max_chars]
            if not t or t in seen: dup += bool(t); continue
            seen.add(t); situations.append(t)
            if len(situations) >= max_rows: break
    return situations, list(range(len(situations))), {'kept': len(situations), 'duplicates_dropped': dup}


class Binner:
    """Quantile bins for numeric readings, fitted on training readings only; categorical
    readings kept as-is if there are few categories, otherwise not a usable measure."""
    def __init__(self, readings, k=4):
        self.k = k; nums = [r for r in readings if type(r) in (int, float) and not isinstance(r, bool)]
        if nums and len(nums) == len(readings):
            xs = sorted(nums); self.edges = sorted({xs[int(len(xs) * q / k)] for q in range(1, k)}); self.numeric = True
        else:
            # Same resolution for every measure: at most k bins. Keep the k-1 most frequent
            # training categories plus 'other' (more bins would split more pairs trivially).
            self.numeric = False; freq = {}
            for r in readings: d = dump(r); freq[d] = freq.get(d, 0) + 1
            top = sorted(freq, key=lambda d: (-freq[d], d))
            self.categories = set(top[:k - 1]) if len(freq) <= 4 * k else None

    @property
    def usable(self): return self.numeric or self.categories is not None

    def __call__(self, r):
        if r is None: return 'undefined'
        if self.numeric: return bisect.bisect_right(self.edges, r) if type(r) in (int, float) else 'undefined'
        d = dump(r); return d if d in self.categories else 'other'


def readings(p, xs):
    out = []
    for x in xs:
        try: out.append(execute(p, x, {}))
        except ERR: out.append(None)
    return out


def lumped(binners, programs_, xs):
    sig = [tuple(b(r) for b, r in zip(binners, rs)) for rs in zip(*[readings(p, xs) for p in programs_])]
    return [(i, j) for i, j in itertools.combinations(range(len(xs)), 2) if sig[i] == sig[j]]


def alignment(r, pairs, outcome):
    """Split rate among outcome-discordant lumped pairs minus among concordant ones."""
    disc = [(i, j) for i, j in pairs if outcome[i] != outcome[j]]; conc = [(i, j) for i, j in pairs if outcome[i] == outcome[j]]
    if not disc or not conc: return None
    return sum(r[i] != r[j] for i, j in disc) / len(disc) - sum(r[i] != r[j] for i, j in conc) / len(conc)


def nudge(xs, seed=1):
    """Resolution adversary: move two values of each numeric series by one unit of the
    data's own resolution. A measurement whose bin flips under that is reading noise
    (found on ItalyPowerDemand: averages of z-normalized days read rounding noise)."""
    rng = random.Random(seed); out = []
    for x in xs:
        if not (isinstance(x, list) and x and all(type(v) in (int, float) for v in x)): return None
        y = list(x)
        for _ in range(2): i = rng.randrange(len(y)); y[i] += rng.choice([-1, 1])
        out.append(y)
    return out


def evaluate(s, baselines, train, half_a, half_b, k=4, top=12, outcomes=None, min_stability=0.9):
    base_progs = [p for _, p in baselines]
    base_bins = [Binner(readings(p, train), k) for p in base_progs]
    nudged_a, nudged_b = nudge(half_a, 1), nudge(half_b, 2)
    lumped_a, lumped_b = lumped(base_bins, base_progs, half_a), lumped(base_bins, base_progs, half_b)
    found = []
    for t, e in programs(s):
        tr = readings(e, train)
        if sum(r is None for r in tr) > len(tr) // 4: continue
        b = Binner([r for r in tr if r is not None], k)
        if not b.usable: continue
        ra = [b(r) for r in readings(e, half_a)]; rb = [b(r) for r in readings(e, half_b)]
        stability = None
        if nudged_a is not None:
            na = [b(r) for r in readings(e, nudged_a)]; nb = [b(r) for r in readings(e, nudged_b)]
            stability = min(sum(x == y for x, y in zip(ra, na)) / len(ra), sum(x == y for x, y in zip(rb, nb)) / len(rb))
            if stability < min_stability: continue
        if len(set(ra)) < 2 or len(set(rb)) < 2: continue
        sa = sum(ra[i] != ra[j] for i, j in lumped_a); sb = sum(rb[i] != rb[j] for i, j in lumped_b)
        if not sa or not sb: continue
        rate = min(sa / max(1, len(lumped_a)), sb / max(1, len(lumped_b)))
        extra = {}
        if outcomes:
            aa, ab = alignment(ra, lumped_a, outcomes[0]), alignment(rb, lumped_b, outcomes[1])
            extra['outcome_alignment'] = None if aa is None or ab is None else min(aa, ab)
        if stability is not None: extra['stability'] = stability
        found.append({**extra, 'program': e, 'description': describe(e), 'operators': size(e) - 1, 'replicated_split_rate': rate,
                      'split_a': sa, 'split_b': sb, 'bins': len(set(ra) | set(rb)), 'partition': dump(ra + rb), 'trial': t['trial']})
    # Simplicity among comparable splitters: split rate in 10-point bands, then fewer operators.
    # Fixed in advance; the outcome column never enters ranking.
    found.sort(key=lambda f: (-round(f['replicated_split_rate'], 1), f['operators'], dump(f['program'])))
    kept, parts = [], set()
    for f in found:
        if f['partition'] in parts: continue
        parts.add(f['partition']); kept.append({k2: v for k2, v in f.items() if k2 != 'partition'})
        if len(kept) >= top: break
    res = {'lumped_pairs': [len(lumped_a), len(lumped_b)], 'candidates': len(found), 'dimensions': kept}
    if outcomes:
        res['outcome_discordant_lumped_pairs'] = [sum(outcomes[0][i] != outcomes[0][j] for i, j in lumped_a),
                                                  sum(outcomes[1][i] != outcomes[1][j] for i, j in lumped_b)]
    return res


def analyze(situations, baselines, operators=None, trials=3000, seed=0, k=4, modes=('portfolio', 'random6'), outcomes=None):
    """`outcomes` (optional, aligned with situations) never reaches search or ranking; it is
    only used to report whether each dimension separates outcome-different lumped pairs."""
    if len(situations) < 40: raise ValueError('need at least 40 distinct situations')
    if len({kind(x) for x in situations}) != 1: raise ValueError('situations must share one kind')
    order = list(range(len(situations))); random.Random(seed).shuffle(order)
    xs = [situations[i] for i in order]; ys = [outcomes[i] for i in order] if outcomes else None
    n = len(xs); train, probe = xs[:int(n * .4)], xs[int(n * .4):int(n * .5)]
    held = xs[int(n * .5):]; half_a, half_b = held[::2], held[1::2]
    held_y = (ys[int(n * .5):][::2], ys[int(n * .5):][1::2]) if ys else None
    report = {'situations': n, 'train': len(train), 'search_sample': min(64, len(train)), 'held_out_halves': [len(half_a), len(half_b)], 'bins': k,
              'baselines': [{'name': nm, 'program': p, 'description': describe(p)} for nm, p in baselines], 'runs': {}}
    with installed(operators):
        for mode in modes:
            # The engine's world holds at most 64 training examples: search explores a
            # sample of 64; binning and evaluation still use every training/held-out situation.
            s = explore(train[:64], probe[:64], trials, seed, mode)
            report['runs'][mode] = evaluate(s, baselines, train, half_a, half_b, k, outcomes=held_y)
    report['status'] = 'hypotheses with executable witnesses, replicated on two held-out halves; value unvalidated'
    return report


def markdown(report, title, notes):
    L = [f'# Unpriced-dimension report: {title}', '',
         f"{report['situations']} situations; training {report['train']}; held-out halves {report['held_out_halves']}; "
         f"incumbent metrics binned into {report['bins']} quantiles fitted on training only.", '',
         'Loader notes: ' + json.dumps(notes), '', '## Incumbent metrics', '']
    L += [f"- **{b['name']}**: `{b['description']}`" for b in report['baselines']]
    for mode, run in report['runs'].items():
        L += ['', f"## {mode}: {run['candidates']} replicated candidates (lumped pairs per half: {run['lumped_pairs']})", '',
              '| # | measurement | operators | share of lumped pairs split (worse half) | bins | outcome alignment (worse half) |',
              '|---:|---|---:|---:|---:|---:|']
        fmt = lambda v: '' if v is None else f'{v:+.0%}'
        L += [f"| {i} | `{d['description']}` | {d['operators']} | {d['replicated_split_rate']:.0%} | {d['bins']} | {fmt(d.get('outcome_alignment'))} |"
              for i, d in enumerate(run['dimensions'], 1)]
    L += ['', '## What this does and does not show', '',
          '- Each row is a computable measurement that separates situations every incumbent metric (binned) treats as the same, in both held-out halves.',
          '- It says nothing about whether anyone values the distinction; that needs users, buyers or judges.',
          '- Compare the engine run with the random6 control before reading anything into the engine run.',
          '- Outcome alignment (if an outcome column was given) = split rate among lumped pairs with different outcomes minus among pairs with the same outcome. The outcome never influenced search or ranking. Positive values mean the measurement tracks the outcome where your metrics do not; it is still correlational.', '']
    return '\n'.join(L)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest='shape', required=True)
    a = sp.add_parser('series'); a.add_argument('csv'); a.add_argument('--entity', required=True); a.add_argument('--value', required=True)
    a.add_argument('--time'); a.add_argument('--max-len', type=int, default=48); a.add_argument('--digits', type=int, default=0)
    a.add_argument('--outcome', help='per-entity column used only to report alignment, never for search')
    a.add_argument('--baselines', default='total,count,peak,average', help='comma list from: ' + ','.join(n for n, _ in SERIES_BASELINES))
    b = sp.add_parser('text'); b.add_argument('csv'); b.add_argument('--column', required=True)
    for x in (a, b):
        x.add_argument('--trials', type=int, default=3000); x.add_argument('--seed', type=int, default=0)
        x.add_argument('--bins', type=int, default=4); x.add_argument('--out', required=True); x.add_argument('--max', type=int, default=600)
    args = p.parse_args(argv)
    if args.shape == 'series':
        xs, _, notes, ys = load_series(args.csv, args.entity, args.value, args.time, args.max_len, max_entities=args.max, digits=args.digits, outcome=args.outcome)
        chosen = [b for b in SERIES_BASELINES if b[0] in args.baselines.split(',')]
        if not chosen: raise SystemExit('no known baselines selected')
        report = analyze(xs, chosen, SERIES_OPERATORS, args.trials, args.seed, args.bins, outcomes=ys)
    else:
        xs, _, notes = load_text(args.csv, args.column, args.max)
        report = analyze(xs, TEXT_BASELINES, None, args.trials, args.seed, args.bins)
    out = Path(args.out)
    if out.exists(): raise SystemExit('output exists; choose a new path')
    out.write_text(markdown(report, Path(args.csv).name, notes), encoding='utf-8')
    out.with_suffix('.json').write_text(json.dumps({'notes': notes, **report}, indent=1), encoding='utf-8')
    print(f'wrote {out}')


if __name__ == '__main__':
    main()
