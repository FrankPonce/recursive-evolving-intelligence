"""HIDE-1, checks added after the run (2026-12-23, main session's request; hide1.py stays as frozen). From the saved rows
only, plus make_task to recover each item's hidden function (tasks are regenerated from their seed; no solve is run).
  1. dependence: M4 against M3 with the task pair as the unit, and with the hidden function as the cluster
  2. the ceiling: pairs right on both sides (a task-only model cannot)
  3. leak hunt: M4 refit without each group of search features
    py -3.12 checks.py ROWS.jsonl OUT.json"""
import collections, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hide1 as H

def sign_p(w, l):
    n = w + l
    return round(sum(math.comb(n, k) for k in range(w, n + 1)) / 2 ** n, 6) if n else 1.0

rows = [json.loads(x) for x in Path(sys.argv[1]).read_text(encoding='utf-8').splitlines() if x.strip()]
tr, se, un, tt = H.split_items(rows)
keys = sorted({k for it in tr for k in it['x']})
kt = [k for k in keys if k.startswith('t:')]; ki = [k for k in keys if k.startswith('i:')]; ks = [k for k in keys if k.startswith('s:')]
classes = sorted({it['label'] for it in tr})
def predict(cols, items):
    f = H.fit_logreg(H._matrix(tr, cols), [it['label'] for it in tr], classes)
    return f(H._matrix(items, cols))
def right(cols, items):
    return [p == it['label'] for p, it in zip(predict(cols, items), items)]
D = [it for it in un if it['disc']]
r2, r3, r4 = right(kt, D), right(kt + ki, D), right(kt + ki + ks, D)
out = {'disc_unseen_items': len(D), 'acc': {'M2': round(sum(r2) / len(D), 4), 'M3': round(sum(r3) / len(D), 4), 'M4': round(sum(r4) / len(D), 4)}}
# hidden function per item
task_of = {}
for r in rows:
    if r['split'] == 'unseen' and 'items' in r:
        t = H.make_task('unseen', r['seed']); task_of[r['seed']] = t
hid = [task_of[it['task'][1]]['f' if it['cond'] == 'F' else 'g'][0] for it in D]
assert all(task_of[it['task'][1]]['kf'] == it['label'] if it['cond'] == 'F' else task_of[it['task'][1]]['kg'] == it['label'] for it in D), 'task regeneration mismatch'
# 1a pairs
pairs = collections.defaultdict(dict)
for it, a, b, c in zip(D, r2, r3, r4):
    pairs[it['task']][it['cond']] = (a, b, c)
full = {k: v for k, v in pairs.items() if len(v) == 2}
sc = lambda v, j: v['F'][j] + v['G'][j]  # noqa: E731
w = sum(sc(v, 2) > sc(v, 1) for v in full.values()); l = sum(sc(v, 2) < sc(v, 1) for v in full.values())
out['pairs'] = {'pairs': len(full), 'M4_better': w, 'M3_better': l, 'tie': len(full) - w - l, 'p_one_sided': sign_p(w, l),
                'both_right': {'M2': sum(sc(v, 0) == 2 for v in full.values()), 'M3': sum(sc(v, 1) == 2 for v in full.values()),
                               'M4': sum(sc(v, 2) == 2 for v in full.values())},
                'one_right': {m: sum(sc(v, j) == 1 for v in full.values()) for j, m in enumerate(('M2', 'M3', 'M4'))},
                'none_right': {m: sum(sc(v, j) == 0 for v in full.values()) for j, m in enumerate(('M2', 'M3', 'M4'))}}
# 1b functions as clusters
per = collections.defaultdict(lambda: [0, 0, 0])
for h, b, c in zip(hid, r3, r4):
    per[h][0] += 1; per[h][1] += b; per[h][2] += c
fw = sum(v[2] > v[1] for v in per.values()); fl = sum(v[2] < v[1] for v in per.values())
out['functions'] = {'hidden_functions': len(per), 'favor_M4': fw, 'favor_M3': fl, 'tie': len(per) - fw - fl, 'p_one_sided': sign_p(fw, fl),
                    'items_per_function': sorted(v[0] for v in per.values()),
                    'largest_function_share': round(max(v[0] for v in per.values()) / len(D), 4),
                    'without_largest_3': None}
big = [h for h, _ in sorted(per.items(), key=lambda kv: -kv[1][0])[:3]]
keep = [i for i, h in enumerate(hid) if h not in big]
out['functions']['without_largest_3'] = {'items': len(keep), 'M3': round(sum(r3[i] for i in keep) / len(keep), 4), 'M4': round(sum(r4[i] for i in keep) / len(keep), 4),
                                         'M4_only': sum(r4[i] and not r3[i] for i in keep), 'M3_only': sum(r3[i] and not r4[i] for i in keep)}
# 3 leak hunt
groups = {'pool size': ['s:pool'], 'near misses': ['s:near_exact', 's:near_sim'],
          'specgap counts': [k for k in ks if k.split(':')[1].split('_')[0] in ('specs', 'counted', 'owned', 'best')],
          'kinds used by near misses': [k for k in ks if k.startswith('s:used_')],
          'generic specs': [k for k in ks if k == 's:generic' or k.startswith('s:g_')],
          'solve outcome': [k for k in ks if k == 's:fit_found' or k.startswith('s:via_')]}
assert sorted(sum(groups.values(), [])) == sorted(ks), sorted(set(ks) - set(sum(groups.values(), [])))
leak = {}
for name, g in groups.items():
    cols = kt + ki + [k for k in ks if k not in g]
    rr = right(cols, D)
    a = sum(x and not y for x, y in zip(rr, r3)); b = sum(y and not x for x, y in zip(rr, r3))
    only = right(kt + ki + g, D)
    leak[name] = {'features': len(g), 'M4_without': round(sum(rr) / len(D), 4), 'vs_M3_without': [a, b, sign_p(a, b)],
                  'M3_plus_only_this': round(sum(only) / len(D), 4)}
out['leak_hunt'] = leak
Path(sys.argv[2]).write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))
