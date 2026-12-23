"""COMPONENT-1: the readings in RESULT.md from the committed rows (ids, flags, counts). py -3.12 experiments/COMPONENT-1/gap.py"""
import json, collections, sys
D = sys.argv[1] if len(sys.argv) > 1 else 'experiments/COMPONENT-1/results/run1'   # run from the repository root
rows = [json.loads(l) for l in open(D + '/stage2/rows.jsonl')]
tg = {(t['id'], t['step']) for t in json.load(open(D + '/stage1/targets.json'))}
by = collections.defaultdict(dict)
for r in rows: by[r['id']][r['arm']] = r
A, B = 'SEEDED+H', 'SEEDED+H+PIECES'
print('example step', by[rows[0]['id']][B]['steps'][0])
won = [i for i, v in by.items() if v[B]['acquired'] and not v[A]['acquired']]
print('won', len(won), 'targets in won concepts', sum(1 for (i, s) in tg if i in won), 'target concepts', len({i for i, _ in tg}))
def fails(r): return [s['i'] for s in r['steps'] if not s['kept']]
cat = collections.Counter()
for i in sorted(won):
    a, b = by[i][A], by[i][B]
    sa = {s['i']: s for s in a['steps']}; sb = {s['i']: s for s in b['steps']}
    fa = fails(a); fb = fails(b)
    first = fa[0] if fa else None
    # what b did at a's first failure
    x = sb.get(first)
    early = [j for j in sa if first is not None and j < first and sa[j]['kept'] and j in sb and sb[j]['via'] == 'pieces']
    diffprog = [j for j in early if sa[j]['exact'] != sb[j]['exact']]
    print(i, 'a steps', len(a['steps']), 'a fails at', fa, 'b fails', fb, '| b at a-first:', x and (x['via'], x['kept'], x['exact'], x['pre']),
          '| target' if (i, first) in tg else '', '| a first-fail found/gate', sa.get(first) and (sa[first]['found'], sa[first]['gate']),
          '| earlier steps via pieces', len(early), 'exactness differs', len(diffprog), '| a final_found', a.get('final_found'), 'work a/b', round(a['work']), round(b['work']))
    cat['target' if (i, first) in tg else 'nontarget'] += 1
print(cat)
# all concepts: where pieces were kept, what did a keep at that step
c = collections.Counter(); tot = collections.Counter()
for i, v in by.items():
    sa = {s['i']: s for s in v[A]['steps']}
    for s in v[B]['steps']:
        if s['pre'] == 'pieces':
            o = sa.get(s['i'])
            key = ('b kept' if s['kept'] else 'b not kept', 'a absent' if o is None else ('a kept via ' + str(o['via']) if o['kept'] else 'a not kept'))
            c[key] += 1
for k, n in sorted(c.items(), key=lambda kv: -kv[1]): print(n, k)
# chain length reached
for arm in (A, B):
    print(arm, 'steps attempted', sum(len(v[arm]['steps']) for v in by.values()), 'kept', sum(s['kept'] for v in by.values() for s in v[arm]['steps']),
          'cap_binds', sum(v[arm].get('cap_binds', 0) for v in by.values()))
print('---- part 2')
d6 = {(r['id'], r['step']): r for r in map(json.loads, open('experiments/LESSONS-3/results/diag6/diag6.jsonl'))}
print('diag6 keys', sorted(next(iter(d6.values())).keys()))
for i in sorted(won):
    a, b = by[i][A], by[i][B]
    fa = fails(a); sb = {s['i']: s for s in b['steps']}
    r6 = d6.get((i, fa[0]))
    print(i, 'first', fa[0], 'in diag6' if r6 else 'not in diag6', r6 and {k: r6[k] for k in ('group', 'kept_children', 'const_ge10', 'ops_const_one')},
          'b via at a later fails', [sb[j]['via'] for j in fa[1:] if j in sb])
# concepts not won: did b get past a's first failure?
past = collections.Counter()
for i, v in by.items():
    if i in won: continue
    fa, fb = fails(v[A]), fails(v[B])
    if not fa: past['a no failure'] += 1; continue
    sb = {s['i']: s for s in v[B]['steps']}
    x = sb.get(fa[0])
    if x is None: past['step absent in b'] += 1
    elif x['kept']: past['b fixed first, failed later' if fb else 'b clean?'] += 1
    else: past['b also failed at a-first'] += 1
print(past)
# kept wrong steps
for arm in (A, B):
    kw = [(i, s['i'], s['via']) for i, v in by.items() for s in v[arm]['steps'] if s['kept'] and not s['exact']]
    print(arm, 'kept not exact', len(kw), kw)
