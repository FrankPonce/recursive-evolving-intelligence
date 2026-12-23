"""Heaps' law scaling experiment (EXPERIMENTS.md rank 2): is the box moving?

For each run, record the trial at which each new behavior first appears and fit
how the cumulative count grows. A closed search saturates (slope falls toward 0);
an open-ended one keeps a positive power-law rate (Tria/Loreto adjacent-possible
models). Two measures, both evaluated after search on inputs search never sees:

  behaviors     distinct outputs on held-out inputs (encoding tricks filtered by
                the redundancy adversary)
  distinctions  distinct input partitions on held-out inputs; invariant to any
                re-encoding, so it counts genuinely different ways of telling
                inputs apart

Bloat control: new behaviors are also counted only among programs with <=6
operators, so growth from ever-longer compositions is visible separately.

  python examples/heaps.py run OUTDIR [--workers N] [--trials T] [--seeds K]
  python examples/heaps.py freeze OUTDIR | job OUTDIR I | analyze OUTDIR
"""
import hashlib
import json
import math
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
from statistics import mean
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import (new_state, initial_cases, step, replay_program, compose_world, redundant,
                             compact, size, digest, dump, partition, conditions)

CONFIGS = ('portfolio', 'grounded', 'random', 'random6')
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError)


def held_out():
    """Evaluation inputs written for this experiment; disjoint from everything search sees."""
    words = ['amber', 'Basil', 'cedar', 'Dune', 'ember', 'Flint', 'grove', 'Heron', 'iris', 'Juniper']
    rng = random.Random(20261130)
    text = []
    while len(text) < 24:
        t = ' '.join(rng.choice(words) for _ in range(rng.randint(2, 6)))
        if t not in text: text.append(t)
    lists = []
    while len(lists) < 24:
        l = [rng.randint(10, 99) for _ in range(rng.randint(2, 8))]
        if l not in lists: lists.append(l)
    records = []
    for i in range(24):
        records.append([{'a': 500 + rng.randint(0, 9), 'b': rng.randint(0, 2)} for _ in range(1 + i % 4)] + ([{'c': 'k' * (1 + i % 3)}] if i % 2 else []))
    return {'text': text, 'list': lists, 'records': records}


def check_held_out(h):
    s = new_state(0, initial_cases()); seen = set()
    for root, v in initial_cases().items():
        seen |= {dump(x) for x in v['train'] + v['probe']}
        seen |= {dump(x) for x in conditions(s, root)}
    from exnihilo.evaluation import panels, deep_panels
    from confirm_panel import tasks as confirm_tasks
    seen |= {dump(e['input']) for t in panels() + deep_panels() + confirm_tasks() for e in t['cases']}
    for root, xs in h.items():
        if len({dump(x) for x in xs}) != len(xs): raise SystemExit(f'duplicate held-out inputs: {root}')
        if {dump(x) for x in xs} & seen: raise SystemExit(f'held-out overlap: {root}')


def protocol(trials, seeds):
    h = held_out()
    return {'schema': 'exnihilo-heaps-v1', 'configs': CONFIGS, 'seeds': list(range(6000, 6000 + seeds)), 'trials': trials,
            'held_out_sha256': hashlib.sha256(json.dumps(h, sort_keys=True).encode()).hexdigest(), 'held_out': h,
            'engine_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / 'exnihilo').glob('*.py'))},
            'python': sys.version,
            'hypothesis': 'portfolio keeps a higher growth exponent than random6 in the last decade of trials, on both measures, including the <=6-operator bloat control',
            'analysis': 'local exponent per decade = log(count(t2)/count(t1))/log(t2/t1); paired by seed; bootstrap 95% CI'}


def run_job(job):
    name, seed, trials = job; h = held_out()
    s = new_state(seed, initial_cases()); s['mode'] = name; t0 = time.perf_counter()
    for _ in range(trials): step(s, mode=name)
    search_seconds = time.perf_counter() - t0
    seen_programs = set(); behaviors = {}; parts = {}; short = {}
    for t in s['trials']:
        if not t.get('ok') or t['world'] not in s['worlds']: continue
        w = s['worlds'][t['world']]
        try: e = compose_world(w, t['program'])
        except ERR: continue
        key = dump(e)
        if key in seen_programs: continue
        seen_programs.add(key)
        if redundant(e): continue
        try: out = [replay_program(w, t['program'], x, s['lib']) for x in h[w['root']]]
        except ERR: continue
        if len({dump(x) for x in out}) < 2: continue
        b = digest([w['root'], out]); behaviors.setdefault(b, t['trial'])
        p = (w['root'], partition(out)); parts.setdefault(digest(list(p)), t['trial'])
        try: ops = size(compact(e, s['lib'])) - 1
        except ERR: ops = 99
        if ops <= 6: short.setdefault(b, t['trial'])
    return {'config': name, 'seed': seed, 'trials': trials, 'search_seconds': search_seconds,
            'seconds': time.perf_counter() - t0, 'library': len(s['lib']),
            'behaviors': sorted(behaviors.values()), 'distinctions': sorted(parts.values()), 'short_behaviors': sorted(short.values())}


def count_at(times, t):
    lo, hi = 0, len(times)
    while lo < hi:
        mid = (lo + hi) // 2
        if times[mid] <= t: lo = mid + 1
        else: hi = mid
    return lo


def boot(values):
    rng = random.Random(0); b = sorted(mean(rng.choices(values, k=len(values))) for _ in range(4000))
    return {'mean': mean(values), 'ci95': [b[99], b[3899]], 'n': len(values)}


def analyze(out):
    out = Path(out); proto = json.loads((out / 'protocol.json').read_text(encoding='utf-8')); T = proto['trials']
    rows = [json.loads(f.read_text(encoding='utf-8')) for f in sorted(out.glob('run-*.json'))]
    marks = [m for m in (100, 300, 1000, 3000, 10000, 30000, 100000) if m <= T]
    if marks[-1] != T: marks.append(T)
    decades = list(zip(marks, marks[1:]))
    res = {'runs': len(rows), 'expected': len(proto['configs']) * len(proto['seeds']), 'counts': {}, 'exponents': {}, 'paired_last_decade': {}}
    def exponent(times, a, b):
        ca, cb = count_at(times, a), count_at(times, b)
        return math.log(cb / ca) / math.log(b / a) if ca and cb else 0.0
    for metric in ('behaviors', 'distinctions', 'short_behaviors'):
        for c in proto['configs']:
            rs = [r for r in rows if r['config'] == c]
            if not rs: continue
            res['counts'][f'{metric}/{c}'] = {str(m): mean(count_at(r[metric], m) for r in rs) for m in marks}
            res['exponents'][f'{metric}/{c}'] = {f'{a}-{b}': mean(exponent(r[metric], a, b) for r in rs) for a, b in decades}
        a, b = decades[-1]
        for control in ('random6', 'random', 'grounded'):
            vals = []
            for seed in proto['seeds']:
                p = [r for r in rows if r['config'] == 'portfolio' and r['seed'] == seed]
                q = [r for r in rows if r['config'] == control and r['seed'] == seed]
                if p and q: vals.append(exponent(p[0][metric], a, b) - exponent(q[0][metric], a, b))
            if vals: res['paired_last_decade'][f'{metric}/portfolio-minus-{control}/{a}-{b}'] = boot(vals)
    res['mean_seconds'] = {c: mean(r['seconds'] for r in rows if r['config'] == c) for c in proto['configs'] if any(r['config'] == c for r in rows)}
    (out / 'analysis.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    return res


def jobs(proto): return [(c, s, proto['trials']) for c in proto['configs'] for s in proto['seeds']]


def freeze(out, trials, seeds):
    check_held_out(held_out())
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    (out / 'protocol.json').write_text(json.dumps(protocol(trials, seeds), indent=1), encoding='utf-8')


def main(argv):
    cmd, out = argv[0], Path(argv[1])
    opt = lambda k, d: int(argv[argv.index(k) + 1]) if k in argv else d
    if cmd == 'freeze': freeze(out, opt('--trials', 30000), opt('--seeds', 20))
    elif cmd == 'job':
        proto = json.loads((out / 'protocol.json').read_text(encoding='utf-8')); i = int(argv[2])
        (out / f'run-{i:04d}.json').write_text(json.dumps(run_job(jobs(proto)[i])), encoding='utf-8')
    elif cmd == 'analyze': print(json.dumps(analyze(out), indent=1))
    elif cmd == 'run':
        freeze(out, opt('--trials', 30000), opt('--seeds', 20))
        proto = json.loads((out / 'protocol.json').read_text(encoding='utf-8')); todo = jobs(proto); t0 = time.perf_counter()
        order = sorted(range(len(todo)), key=lambda i: todo[i][0] not in ('portfolio', 'grounded'))
        with Pool(opt('--workers', 18)) as pool:
            for done, (i, row) in enumerate(pool.imap_unordered(_indexed, [(i, todo[i]) for i in order]), 1):
                (out / f'run-{i:04d}.json').write_text(json.dumps(row), encoding='utf-8')
                if done % 10 == 0: print(f'{done}/{len(todo)} runs, {time.perf_counter() - t0:.0f}s', flush=True)
        print(json.dumps(analyze(out), indent=1))


def _indexed(arg): return arg[0], run_job(arg[1])


if __name__ == '__main__':
    main(sys.argv[1:])
