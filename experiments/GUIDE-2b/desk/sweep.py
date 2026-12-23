"""Post hoc desk study on GUIDE-2b val rows (gd4): factor against today's order as a function of the guide's cost per scored
choice and per target, with flag_share applied correctly. Variant chosen post hoc on the same val rows (optimistic)."""
import sys, json, collections, math
sys.path[:0] = [r'D:/Repos/REI/.claude/worktrees/neuro-a-957a0b/experiments/SMALL-GUIDE', r'D:/Repos/REI/.claude/worktrees/neuro-a-957a0b']
from rei import engine
import replay as RP
C = json.load(open('D:/Repos/rei-build/gd4/out/results/guide-2b/constants.json'))
rows = [json.loads(l) for l in open('D:/Repos/rei-build/gd4/out/results/guide-2b/work/replay-val.jsonl')]
REL = {'SOFT','SOFT+TASK','TREE1','TREE2','MB-random','MB-learned','MB-none','MB-dense','LOGREG','MLP'}
U = C['t_native_us']
by = collections.defaultdict(list)
for r in rows:
    by[(r['arm'], r['form'], r['mult'], r['extra'])].append(r)

def factor(rs, arm, c, per_target, flagged='python'):
    kv = C['us_per_value_all'] if arm in REL else C['us_per_value_bits']
    pv = C['python_us_per_value_all'] if arm in REL else C['python_us_per_value_bits']
    def work(r):
        f = r['flag_share'] if flagged == 'python' else 0.0
        return r['taken'] + (r['scored'] * c + r['values'] * ((1 - f) * kv + f * pv) + per_target + r['fixed_s'] * 1e6) / U
    return RP.summary([{'work': max(1.0, work(r)), 'built': r['built']} for r in rs], [{'work': max(1.0, r['today'])} for r in rs], [r['world'] for r in rs])

def best(arm, c, pt, flagged):
    out = None
    for k, rs in by.items():
        if k[0] != arm:
            continue
        s = factor(rs, arm, c, pt, flagged)
        if out is None or s['factor'] > out[0]['factor']:
            out = (s, k)
    return out

res = {}
for arm in ('TREE1', 'SOFT', 'PRE'):
    meas_c = C['us_per_choice'][arm]; meas_pt = C['fixed_us_per_target'][arm]
    res[arm] = {'measured_us_per_choice': meas_c, 'measured_us_per_target': meas_pt, 'grid': {}}
    for flagged in ('python', 'native'):
        for pt_name, pt in (('measured', meas_pt), ('100us', 100.0), ('0', 0.0)):
            for c in (meas_c, 6.0, 1.0, 0.3, 0.1, 0.03, 0.0):
                s, k = best(arm, c, pt, flagged)
                res[arm]['grid'][f'flagged={flagged} per_target={pt_name} c={c:g}'] = {'factor': round(s['factor'], 2), 'low': round(s['low'], 2), 'high': round(s['high'], 2), 'variant': '|'.join(map(str, k))}
    # break-even per-choice cost for 5x and 16.6x (flagged at Python cost, as frozen; per-target 0 and measured)
    for flagged in ('python', 'native'):
        for pt_name, pt in (('measured', meas_pt), ('0', 0.0)):
            for bar in (5.0, 16.6):
                for which in ('factor', 'low', 'high'):
                    lo, hi = 0.0, 50.0
                    if best(arm, 0.0, pt, flagged)[0][which] < bar:
                        res[arm][f'break_even flagged={flagged} pt={pt_name} bar={bar} {which}'] = 'not reached even at 0 us per choice'
                        continue
                    for _ in range(30):
                        mid = (lo + hi) / 2
                        if best(arm, mid, pt, flagged)[0][which] >= bar: lo = mid
                        else: hi = mid
                    res[arm][f'break_even flagged={flagged} pt={pt_name} bar={bar} {which}'] = round(lo, 4)
json.dump(res, open('D:/Repos/fp-smoke/desk/sweep.json', 'w'), indent=1)
for arm, v in res.items():
    print('==', arm, 'measured', round(v['measured_us_per_choice'], 3), 'us/choice', round(v['measured_us_per_target']), 'us/target')
    for k, x in v.items():
        if k.startswith('break_even'): print(' ', k, x)
