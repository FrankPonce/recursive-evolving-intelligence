"""Pool CA2 diagnostic results across seeds (each seed = independent concept set, families, machine run).
  python examples/ca2_pool.py FILE.json [FILE.json ...]"""
import json
import random
import sys

files = sys.argv[1:]; arms = ['oracle:free', 'oracle:portfolio', 'learned:free', 'learned:portfolio']
per = []
for f in files:
    r = json.load(open(f, encoding='utf-8')); s = r['summary']; per.append((f, r.get('seed'), s, r.get('train_solved')))
    print(f"seed {r.get('seed')}: train {r.get('train_solved')}/{r.get('train_tasks')} | " + ' '.join(f"{k}={v}" for k, v in s.items()))
for fam in ('rel', 'unr'):
    for a in arms:
        d = [s[f'{fam}:{a}'] - s[f'{fam}:empty'] for _, _, s, _ in per]
        rng = random.Random(0); n = len(d)
        bs = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(4000))
        print(f"{fam} {a:18s} mean diff vs empty {sum(d)/n:+.1f} per 40 tasks  [seed-bootstrap {bs[100]:+.1f}, {bs[3900]:+.1f}]  per seed {d}")
