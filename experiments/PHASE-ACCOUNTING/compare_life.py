"""Row identity of one lifelong stream file from two trees:  python -I compare_life.py MAIN.jsonl BRANCH.jsonl"""
import json
import sys

KEYS = ('kind', 'phase', 'task_id', 'units', 'fit', 'via', 'prog', 'hidden_ok', 'offered', 'library', 'memories', 'library_new', 'store')
a, b = ([{k: r.get(k) for k in KEYS} for r in map(json.loads, filter(str.strip, open(p, encoding='utf-8')))] for p in sys.argv[1:3])
bad = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
for i in bad[:5]: print('DIFF', i, json.dumps(a[i])[:300], '|', json.dumps(b[i])[:300])
print(f'rows {len(a)} vs {len(b)}:', 'ROWS IDENTICAL' if a and len(a) == len(b) and not bad else f'ROWS DIFFER ({len(bad)})')
