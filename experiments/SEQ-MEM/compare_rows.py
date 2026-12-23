"""Per-task identity of two bench_mode runs (SEQ-MEM): same tasks and arm; outcomes AND charged units must be equal.

    python -I experiments/SEQ-MEM/compare_rows.py RUN_A RUN_B

Compared per task id: units, exhausted, found, via, fit, hidden_kernel, program. Both runs must use the same worker
count (a worker's first solve also pays the lazy memory load, Rei._load_memory, so units depend on the schedule).
Prints 'ROWS IDENTICAL' or the differences.
"""
import glob, json, sys

KEYS = ('units', 'exhausted', 'found', 'via', 'fit', 'hidden_kernel', 'program')


def rows(d):
    return {r['id']: r for f in sorted(glob.glob(d + '/rows-w*.jsonl')) for r in map(json.loads, filter(str.strip, open(f, encoding='utf-8')))}


def main():
    a, b = rows(sys.argv[1]), rows(sys.argv[2])
    bad = [(k, f, a[k].get(f), b.get(k, {}).get(f)) for k in sorted(a) for f in KEYS if a[k].get(f) != b.get(k, {}).get(f)]
    bad += [(k, 'missing', None, None) for k in sorted(set(b) - set(a))]
    for x in bad[:12]: print('DIFF', json.dumps(x, default=str)[:300])
    print(f'tasks {len(a)} vs {len(b)}:', 'ROWS IDENTICAL' if not bad else f'ROWS DIFFER ({len(bad)})')


if __name__ == '__main__':
    main()
