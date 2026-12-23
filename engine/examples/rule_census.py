"""Trace census on Rule et al.'s list functions, DEVELOPMENT subset only (docs/INVENTION_ENGINE.md 36, 35.4).
Reads only the examples (never the `description`, which states the answer). Visible = examples 1-8, hidden = 9-32.
Plain forward search at 10 s, traced: solved / partial / nothing; covers of every visible case by two and by three
kept programs (coverage, not solvability); hidden-case validity of solved tasks.

Usage: python examples/rule_census.py OUT [--secs 10] [--workers 12]
"""
import argparse
import json
import sys
from itertools import combinations
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar, traces  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402
import eh2a_lib as L  # noqa: E402

DATA = ROOT / 'data' / 'rule-list-functions'; SPLIT = ROOT / 'results' / 'rule-list-functions-manifest-2026-12-05' / 'split.json'
ORG = ROOT / 'lineage' / 'rei' / 'checkpoints' / '0000-e2a835446dc5fecb.json'


def _parse(s): return json.loads(s) if isinstance(s, str) else s


def load(cid):
    ex = json.loads((DATA / cid / 'task.json').read_text(encoding='utf-8'))['examples']        # examples only
    cases = [{'input': _parse(e['input']), 'output': _parse(e['target'])} for e in ex]
    return {'id': cid, 'cases': cases[:8], 'hidden': cases[8:]}


def _init(): pulsar.profile('accelerated'); L.install_null(); L.warm()


def job(a):
    cid, secs = a
    try:
        task = load(cid); g = Genesis.load(str(ORG)); p, e = traces.search(g, task, seconds=secs); at = traces.attempt(p, e)
        full = (1 << e.trace['n_cases']) - 1; ms = list(e.trace['masks'])
        triple = p is None and not at['complementary_pair'] and any(a_ | b | c == full for a_, b, c in combinations(ms, 3))
        hidden = p is not None and L.fits(L.raw_fn(p), task['hidden'])
        return {'task': cid, **{k: v for k, v in at.items() if k not in ('pair', 'best_partial')}, 'triple_cover_only': triple, 'hidden_valid': hidden}
    except Exception as ex:
        return {'task': cid, 'error': type(ex).__name__}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=12)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    dev = json.loads(SPLIT.read_text())['development']; _init()
    with Pool(a.workers, initializer=_init) as p: rows = p.map(job, [(c, a.secs) for c in dev], chunksize=1)
    ok = [r for r in rows if 'error' not in r]; uns = [r for r in ok if r['outcome'] != 'solved']
    summ = {'status': 'trace census, Rule et al. list functions, development subset (36)', 'tasks': len(rows), 'errors': len(rows) - len(ok),
            'solved_visible': sum(r['outcome'] == 'solved' for r in ok), 'hidden_valid': sum(r['hidden_valid'] for r in ok),
            'partial_fits_only': sum(r['outcome'] == 'partial fits only' for r in ok), 'nothing_fitted': sum(r['outcome'] == 'nothing fitted any case' for r in ok),
            'unsolved': len(uns), 'unsolved_with_pair_cover': sum(r['complementary_pair'] for r in uns), 'unsolved_with_triple_cover_only': sum(r['triple_cover_only'] for r in uns),
            'mean_best_share_unsolved': round(sum(r['best_cases_fitted'] / r['n_cases'] for r in uns) / len(uns), 3) if uns else None,
            'mask_cap_reached': sum(r['cap_reached_at'] is not None for r in ok), 'stamp': pulsar.stamp(36, {'wall_seconds': a.secs})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
