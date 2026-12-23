"""Validate a task family (research/tasks/*.json or research/sealed/*.json) WITHOUT printing its contents.

Per task: the reference reproduces every visible and hidden output; >= 3 distinct visible outputs; reference size; and a
minimum-size certificate: exhaustive OE enumeration over the task's OWN visible inputs (exact on those inputs) to the
deepest COMPLETED level within a time cap, reporting whether any program at or below that level matches all visible cases.
Output: one line per task index with booleans and numbers only (ids are shown only with --show-ids).

  python examples/validate_family.py FAMILY.json [--seconds 20] [--show-ids]
"""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import execute, dump, size, digest  # noqa: E402
from libenum import Enumerator  # noqa: E402

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)


def ops_count(p): return size(p) - sum(1 for _ in _leaves(p))


def _leaves(p):
    if len(p) == 1: yield p
    for c in p[1:]: yield from _leaves(c)


def check(task, seconds):
    rep = {'reference_ok': False, 'distinct_visible': len({dump(c['output']) for c in task['cases']}),
           'reference_ops': None, 'hidden_ok': False}
    try:
        rep['reference_ops'] = ops_count(task['reference'])
        rep['reference_ok'] = all(dump(execute(task['reference'], c['input'], {})) == dump(c['output']) for c in task['cases'])
        rep['hidden_ok'] = all(dump(execute(task['reference'], c['input'], {})) == dump(c['output']) for c in task['hidden'])
    except ERR: pass
    xs = [c['input'] for c in task['cases']]; want = dump([c['output'] for c in task['cases']])
    e = Enumerator({'t': {'train': xs, 'probe': xs}}); levels = e.run(seconds)
    hit = None
    for t in e.trials:
        try:
            if dump([execute(t['program'], x, {}) for x in xs]) == want: hit = ops_count(t['program']); break
        except ERR: pass
    rep['certified_levels'] = levels; rep['shortest_found_ops'] = hit
    # Fixed after Codex review: a task passes only if a program of >= 7 operators is the shortest found, or the search
    # COMPLETED every level up to 6 without finding one (exact on the visible inputs).
    rep['min_size_ok'] = (hit is not None and hit >= 7) or (hit is None and levels >= 6)
    return rep


def main(argv):
    path = Path(argv[0]); seconds = float(argv[argv.index('--seconds') + 1]) if '--seconds' in argv else 20.0
    tasks = json.loads(path.read_text(encoding='utf-8')); show = '--show-ids' in argv
    print(f'family sha256 {digest(tasks)[:16]}, {len(tasks)} tasks, roots {sorted({t["root"] for t in tasks})}')
    ok = 0
    for i, t in enumerate(tasks):
        r = check(t, seconds); good = r['reference_ok'] and r['hidden_ok'] and r['distinct_visible'] >= 3 and r['min_size_ok']
        ok += good
        print(f'#{i}{" " + t["id"] if show else ""} root={t["root"]} valid={good} ' + ' '.join(f'{k}={v}' for k, v in r.items()))
    print(f'valid {ok}/{len(tasks)}')


if __name__ == '__main__':
    main(sys.argv[1:])
