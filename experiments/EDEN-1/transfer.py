"""EDEN-1 concept transfer (frozen rule: experiments/EDEN-1/RULE-TRANSFER.md). Development.

Mechanism A (EDEN-0 level E2: entering a switch toggles a state that opens distant gates) is lived once by REI (family
101, layout 1, 60 interactions, active). REI abstracts its own learned model into a typed relational schema
(worldmodel.extract_schema; codes erased). Mechanism B (level EB: a plate latches a state that raises a distant bridge
over a water channel; different roles, codes, action ids, geometry and update rule) is then explored by a KNOWING REI
(the schema's templates offered to its hypothesis generator) and by a FRESH REI (no schema), same learner, same budget.

Measures per B family (evaluator side; REI never sees them):
  M  interactions until REI's state and cell programs equal the true B mechanism on every reachable input (censored
     at budget + 1)
  I  interactions until the whole model predicts every reachable transition exactly (as EDEN-0; censored budget + 1)
  G  goal reached on the exploration layout; T goal reached on an unseen layout of the same family without exploring

    py -3.12 -I experiments/EDEN-1/transfer.py OUT_DIR [--families 61-72] [--budget 60]
"""
import json
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location('eden0_demo', ROOT / 'experiments' / 'EDEN-0' / 'demo.py')
demo = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(demo)   # EDEN-0's runner (EDEN-1 has its own demo.py)
from eden import World  # noqa: E402
from rei import worldmodel as WM  # noqa: E402

A_FAMILY, A_BUDGET = 101, 60


def learn_schema():
    r = demo.run(family=A_FAMILY, layout=1, transfer=2, level='E2', budget=A_BUDGET, mode='active', seed=A_FAMILY,
                 keep_model=True)
    m = r['model']; codes = {v for t in m.experience for row in t.before['grid'] for v in row}
    with WM.learning_context():
        return WM.extract_schema(m, codes), r['identified_at_step']


def mechanism_ok(model, env):
    """Evaluator side: REI's current state and cell programs equal B's true mechanism on every input the world can
    produce (the agent stands only on free, target, plate or a raised bridge; the plate is entered only with state 0
    -> it moved; a raised bridge exists only in state 1)."""
    c = env._code; codes = sorted(set(c.values()))
    free, target, plate, up, down = c['free'], c['target'], c['plate'], c['bridge_up'], c['bridge_down']
    sc = model.scal[0]
    inputs = [(0, cp, mv) for cp in (free, target) for mv in (0, 1)] + [(0, plate, 1)] + \
             [(1, cp, mv) for cp in (free, target, plate, up) for mv in (0, 1)]
    for s, cp, mv in inputs:
        truth = 1 if (cp == plate and mv) else s
        if sc.predict({'s0': s, 'cp': cp, 'mv': mv}) != truth:
            return False
    for n0 in (0, 1):
        for v in codes:
            if n0 == 0 and v == up:
                continue                                   # a raised bridge exists only in state 1
            truth = up if (v == down and n0 == 1) else v
            if model.cell.predict({'v': v, 'n0': n0}) != truth:
                return False
    return True


def run_b(family, budget, schema):
    rng = random.Random(family)
    with WM.learning_context() as meter:
        env = World('EB', family); obs = env.reset(1)
        model = WM.WorldModel(4, 1, schema=schema)
        ident = mech = None; steps = 0
        for t in range(budget):
            act = WM.choose_action(model, obs, rng, 'active')
            if act is None:
                break
            obs2, out = env.step(act); model.observe(WM.Transition(obs, act, obs2, out)); obs = obs2; steps += 1
            if mech is None and mechanism_ok(model, env):
                mech = t + 1
            if ident is None and demo.identification(model, env)[0] == 1.0:
                ident = t + 1
        frac = demo.identification(model, env)[0]
        g, _ = demo.run_goal(model, env, [], label='goal')
        env_b = World('EB', family); env_b.reset(2)
        tg, _ = demo.run_goal(model, env_b, [], label='transfer')
        return {'steps': steps, 'M': mech, 'I': ident, 'F': frac, 'G': g, 'T': tg, 'errors': len(model.errors),
                'schema_log': [x for c in model.components() for x in c.log if x[0] in ('reused', 'schema_rejected')][:6],
                'work_units': meter.units()}


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    fams = sys.argv[sys.argv.index('--families') + 1] if '--families' in sys.argv else '61-72'
    budget = int(sys.argv[sys.argv.index('--budget') + 1]) if '--budget' in sys.argv else 60
    lo, hi = (int(v) for v in fams.split('-'))
    schema, a_ident = learn_schema()
    print(json.dumps({'schema': schema, 'A_identified_at': a_ident}), flush=True)
    rows = []
    for f in range(lo, hi + 1):
        for arm, sc in (('fresh', None), ('knowing', schema)):
            t0 = time.time()
            try:
                r = run_b(f, budget, sc); err = None
            except Exception as e:  # noqa: BLE001
                r, err = {}, repr(e)
            rows.append({'family': f, 'arm': arm, 'error': err, 'wall_s': round(time.time() - t0, 1), **r})
            print(json.dumps(rows[-1], default=str), flush=True)
    det = []
    for f in (lo, lo + 1):
        for arm, sc in (('fresh', None), ('knowing', schema)):
            r = run_b(f, budget, sc); a = next(x for x in rows if x['family'] == f and x['arm'] == arm)
            det.append(all(r[k] == a[k] for k in ('steps', 'M', 'I', 'G', 'T', 'work_units')))
    cen = budget + 1
    M = {a: {x['family']: x['M'] or cen for x in rows if x['arm'] == a} for a in ('fresh', 'knowing')}
    I = {a: {x['family']: x['I'] or cen for x in rows if x['arm'] == a} for a in ('fresh', 'knowing')}
    n = hi - lo + 1
    cnt = lambda arm, k: sum(bool(x[k]) for x in rows if x['arm'] == arm)  # noqa: E731
    rule = {'1_median_M_lower': statistics.median(M['knowing'].values()) < statistics.median(M['fresh'].values()),
            '2_M_not_higher_in_8_of_12': sum(M['knowing'][f] <= M['fresh'][f] for f in M['fresh']) >= round(8 * n / 12),
            '3_G_T_not_lower': cnt('knowing', 'G') >= cnt('fresh', 'G') and cnt('knowing', 'T') >= cnt('fresh', 'T'),
            '4_integrity': all(x['error'] is None for x in rows) and all(det)}
    rule['knowing_better'] = all(rule.values())
    summary = {'schema': schema, 'A_identified_at': a_ident,
               'median_M': {a: statistics.median(M[a].values()) for a in M}, 'M': M,
               'median_I': {a: statistics.median(I[a].values()) for a in I}, 'I': I,
               'G': {a: cnt(a, 'G') for a in M}, 'T': {a: cnt(a, 'T') for a in M},
               'determinism': det, 'rule': rule, 'rows': rows}
    (out / 'transfer.json').write_text(json.dumps(summary, indent=1, default=str), encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'rows'}, indent=1, default=str))


if __name__ == '__main__':
    main()
