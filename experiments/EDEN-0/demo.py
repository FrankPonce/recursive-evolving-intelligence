"""EDEN-0 / ACTIVE-1 / WORLD-1 demonstration (COGNITION-1 directive, 2026-12-21). Development.

REI enters an unfamiliar deterministic world (EDEN-0, level E2: unknown action meanings, unknown blocking cells, a
persistent switch that opens gates), discovers its transition rules through its OWN selected actions (ACTIVE-1:
hypothesis disagreement + novelty), builds a plan over the learned executable model (WORLD-1), reaches the goal with
replanning when outcomes differ, then reuses the acquired model in a different layout of the same world family.
Everything REI uses comes from observations; the evaluator-side identification check (env snapshots) is never shown to
REI.

    py -3.12 -I experiments/EDEN-0/demo.py OUT_JSON [--family 1] [--layout 1] [--transfer 2] [--level E2]
                                          [--budget 80] [--mode active|random] [--seed 0]
"""
import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from eden import World  # noqa: E402
from rei import worldmodel as WM  # noqa: E402


def identification(model, env):
    """Evaluator side (never shown to REI): fraction of reachable (state, action) pairs whose full next observation and
    outcome the model predicts exactly, from env snapshots of every reachable state."""
    from collections import deque
    snap0 = env.snapshot(); start = env.observe()
    seen = {json.dumps(start, sort_keys=True)}; q = deque([env.snapshot()]); ok = n = 0
    while q:
        s = q.popleft()
        for a in env.available_actions():
            env.restore(s); o = env.observe()
            o2, out = env.step(a)
            p = model.predict(o, a)
            n += 1; ok += p is not None and p[0] == o2 and p[1].get('goal') == out['goal']
            k = json.dumps(o2, sort_keys=True)
            if k not in seen:
                seen.add(k); q.append(env.snapshot())
    env.restore(snap0)
    return ok / n if n else 0.0, n


def run_goal(model, env, log, max_steps=40, label='goal'):
    """Plan over the learned model; execute; on a prediction error learn and replan."""
    steps = 0
    obs = env.observe()
    while steps < max_steps:
        acts, _ = model.plan(obs)
        log.append({'phase': label, 'event': 'plan', 'actions': acts})
        if acts is None:
            return False, steps
        for a in acts:
            pred = model.predict(obs, a)
            obs2, out = env.step(a); steps += 1
            tr = WM.Transition(obs, a, obs2, out)
            surprise = pred is None or pred[0] != obs2 or pred[1].get('goal') != out['goal']
            model.observe(tr)
            log.append({'phase': label, 'event': 'step', 'action': a, 'agent': obs2['agent'], 'scalars': obs2['scalars'],
                        'goal': out['goal'], 'surprise': surprise})
            obs = obs2
            if out['goal']:
                return True, steps
            if surprise:
                log.append({'phase': label, 'event': 'replan', 'reason': 'outcome differed from the model'})
                break
    return False, steps


def run(family=1, layout=1, transfer=2, level='E2', budget=80, mode='active', seed=0, schema=None, keep_model=False):
    rng = random.Random(seed)
    log = []
    with WM.learning_context() as meter:
        env = World(level, family)
        obs = env.reset(layout)
        model = WM.WorldModel(len(env.available_actions()), len(obs['scalars']), schema=schema)
        ident_at = None
        for t in range(budget):                                   # ---- phase 1: exploration (REI's own actions)
            act = WM.choose_action(model, obs, rng, mode)
            if act is None:
                log.append({'phase': 'explore', 'event': 'done', 'reason': 'no informative action reachable', 'step': t})
                break
            score = model.disagreement(obs, act) + model.novelty(obs, act) if mode == 'active' else None
            obs2, out = env.step(act)
            n_err = len(model.errors)
            model.observe(WM.Transition(obs, act, obs2, out))
            log.append({'phase': 'explore', 'event': 'step', 'step': t, 'action': act, 'score': score,
                        'agent': obs2['agent'], 'scalars': obs2['scalars'], 'goal': out['goal'],
                        'surprise': len(model.errors) > n_err})
            obs = obs2
            if ident_at is None and identification(model, env)[0] == 1.0:
                ident_at = t + 1
        explore_steps = len([e for e in log if e['phase'] == 'explore' and e['event'] == 'step'])
        ident_frac, n_pairs = identification(model, env)
        rules_after_explore = model.rules()
        ok_a, steps_a = run_goal(model, env, log, label='goal_A')  # ---- phase 2: plan to the goal, same layout
        env_b = World(level, family); env_b.reset(transfer)         # ---- phase 3: transfer, a different layout
        frac_b, _ = identification(model, env_b)
        ok_b, steps_b = run_goal(model, env_b, log, label='transfer_B')
        return {'config': {'family': family, 'layout': layout, 'transfer': transfer, 'level': level, 'budget': budget,
                           'mode': mode, 'seed': seed},
                'explore_steps': explore_steps, 'identified_at_step': ident_at, 'identification_after_explore': ident_frac,
                'pairs': n_pairs, 'goal_A': ok_a, 'goal_A_steps': steps_a, 'transfer_identification_B': frac_b,
                'transfer_goal_B': ok_b, 'transfer_B_steps': steps_b, 'prediction_errors': len(model.errors),
                'errors': model.errors[:20], 'rules_after_explore': rules_after_explore, 'rules_final': model.rules(),
                'work_units': meter.units(), 'log': log, **({'model': model} if keep_model else {})}


def transcript(res):
    """A short human-readable transcript of a run (experiences, hypotheses, revisions, rules, plans)."""
    L = [f"EDEN-0 {res['config']['level']} family {res['config']['family']}: explore layout {res['config']['layout']}, "
         f"transfer to layout {res['config']['transfer']} ({res['config']['mode']} exploration)"]
    for e in res['log']:
        if e['phase'] == 'explore' and e['event'] == 'step':
            L.append(f"  explore {e['step']:3d}: action {e['action']} (score {e['score'] if e['score'] is None else round(e['score'], 2)})"
                     f" -> agent {e['agent']} scalars {e['scalars']}{'  SURPRISE (prediction error, model revised)' if e['surprise'] else ''}")
        elif e['event'] == 'done':
            L.append(f"  explore stops at step {e['step']}: {e['reason']}")
        elif e['event'] == 'plan':
            L.append(f"  [{e['phase']}] plan over the learned model: {e['actions']}")
        elif e['event'] == 'replan':
            L.append(f"  [{e['phase']}] replan: {e['reason']}")
        elif e['phase'] != 'explore' and e['event'] == 'step':
            L.append(f"  [{e['phase']}] action {e['action']} -> agent {e['agent']} scalars {e['scalars']} goal {e['goal']}"
                     f"{'  SURPRISE' if e['surprise'] else ''}")
    L.append(f"  identified (every reachable state-action predicted exactly) after {res['identified_at_step']} interactions; "
             f"fraction at end of exploration {res['identification_after_explore']:.3f}")
    L.append(f"  goal in layout A: {res['goal_A']} ({res['goal_A_steps']} steps); transfer layout B: identification "
             f"{res['transfer_identification_B']:.3f}, goal {res['transfer_goal_B']} ({res['transfer_B_steps']} steps, no exploration)")
    L.append("  acquired rules (executable REI programs; competitors = surviving consistent hypotheses):")
    for name, r in res['rules_final'].items():
        L.append(f"    {name:9s} competitors={r['competitors']} rows={r['rows']} log={r['log'][-2:]}")
        L.append(f"              {r['program']}")
    return '\n'.join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--family', type=int, default=1); ap.add_argument('--layout', type=int, default=1)
    ap.add_argument('--transfer', type=int, default=2); ap.add_argument('--level', default='E2')
    ap.add_argument('--budget', type=int, default=80); ap.add_argument('--mode', default='active')
    ap.add_argument('--seed', type=int, default=0)
    a = ap.parse_args()
    res = run(a.family, a.layout, a.transfer, a.level, a.budget, a.mode, a.seed)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1, default=str), encoding='utf-8')
    Path(a.out).with_suffix('.txt').write_text(transcript(res), encoding='utf-8')
    print(transcript(res))


if __name__ == '__main__':
    main()
