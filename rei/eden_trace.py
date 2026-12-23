"""EDEN-0 decision trace (OBSERVATORY-1 x COGNITION-1): what REI expected before each action, what happened, what she
learned from it, and whether the revision mattered. Hook-based: rei/worldmodel.py is not edited; its functions are
wrapped only while a trace is recording, and every wrapper passes arguments and results through unchanged.

    from rei import eden_trace
    with eden_trace.tracing('DETAILED', 'eden_trace.jsonl'):
        res = demo.run(...)                     # experiments/EDEN-0/demo.py unchanged

Per exploration decision (WM.choose_action), recorded from the selector's OWN calls (nothing recomputed):
  CANDIDATE_SELECTED    every candidate action with its disagreement and novelty values (the score it used), the
                        chosen action, the reason ('score': highest disagreement + novelty; 'navigation': nothing
                        informative here, first step toward the nearest informative state; 'none'), ties and the
                        tie-break (smallest id), and the factor values of the chosen action (per-component entropy of
                        the competing hypotheses' predictions, unseen-context bonuses, novelty)
  HYPOTHESES_DISAGREE   (DETAILED) for the chosen action: each component whose surviving hypotheses predict different
                        values, with the values, how many programs predict each, and the hypothesis ids
Per real transition (WorldModel.observe), linked to the decision (deps):
  KNOWLEDGE_ACQUIRED    the step summary: action, what the model expected (its prediction from the state before the
                        step; None = no grounded prediction yet), what was observed, surprise
  PREDICTION_FAILED     the full prediction differed, and per component which hypotheses predicted the wrong value
  HYPOTHESIS_REJECTED   hypotheses eliminated by the observation (ids, programs)
  HYPOTHESIS_CREATED    hypotheses synthesized (after a revision or a refresh), with their executable programs
  MODEL_REVISED         a component had no survivor and was resynthesized (or rebuilt after a displacement change),
                        plus the IMPACT: from the same post-observation state, the selector's next choice and its
                        prediction, and the plan, under the old and the revised model (both recorded, also when the
                        choice stays the same)
Per plan (WorldModel.plan): STRATEGY_STARTED / FINISHED with the plan; KNOWLEDGE_REUSED when a plan is made in a
layout other than the one the model was learned in (the harness's env reset marks the layout change; REI never sees
the layout seed).

Guarantees (tests/test_eden_trace.py): the same action sequence, learned programs and charged work with tracing on
and off. The impact comparison runs on the pristine (uncharged) kernel execute and restores every swapped field
(hypothesis lists, the cell cache), so it never charges work or changes the model. Only information available to REI is
recorded (observations, actions, outcomes, her own hypotheses); the demo's evaluator-side identification check is
outside every hook.
"""
from __future__ import annotations

import contextlib
import hashlib
import math

from rei import observe as OB

ST = {'cap': None, 'nav': 0, 'decision': None, 'step': 0, 'layouts': [], 'adds': None, 'off': 0, 'compare': True,
      'expected': None, 'in_observe': False}


def hid(component, program):
    from exnihilo.cosmos import dump
    return f'{component}:' + hashlib.sha1(dump(program).encode()).hexdigest()[:8]


def _prog(p):
    from exnihilo.cosmos import dump
    return dump(p)


def _ent(vals):
    vals = [repr(v) for v in vals]
    if len(vals) <= 1:
        return 0.0
    n = len(vals); cnt = {}
    for v in vals:
        cnt[v] = cnt.get(v, 0) + 1
    return -sum(c / n * math.log2(c / n) for c in cnt.values())


def _obs_view(o):
    return {'agent': list(o['agent']), 'scalars': list(o['scalars'])} if o is not None else None


@contextlib.contextmanager
def _uncharged():
    """The pristine kernel execute (no work charge) and no capture, for counterfactual comparisons only."""
    from rei import work
    from exnihilo import cosmos
    real = cosmos.execute
    cosmos.execute = work.pristine()['execute']
    ST['off'] += 1
    try:
        yield
    finally:
        cosmos.execute = real
        ST['off'] -= 1


def _wrappers():
    from rei import worldmodel as WM
    from eden import world as EW
    out = []

    def w_predict_all(real):
        def predict_all(self, row):
            vals = real(self, row)
            cap = ST['cap']
            if cap is not None and not ST['nav'] and not ST['off'] and cap.get('cur') is not None:
                cap['by_action'].setdefault(cap['cur'], []).append(
                    {'component': self.name, 'row': dict(row), 'predictions': list(vals),
                     'ids': [hid(self.name, h) for h in self.hyps], 'unseen': self.unseen(row)})
            if ST['adds'] is not None and not ST['off']:
                ST['adds'].setdefault('_last_preds', {})[self.name] = (dict(row), list(vals), [hid(self.name, h) for h in self.hyps])
            return vals
        return predict_all
    out.append((WM.Component, 'predict_all', w_predict_all))

    def w_score(name):
        def factory(real):
            def score(self, obs, a):
                cap = ST['cap']
                if cap is not None and not ST['nav'] and not ST['off']:
                    prev = cap.get('cur'); cap['cur'] = a
                    try:
                        v = real(self, obs, a)
                    finally:
                        cap['cur'] = prev
                    cap.setdefault(name, {})[a] = v
                    return v
                return real(self, obs, a)
            return score
        return factory
    out.append((WM.WorldModel, 'disagreement', w_score('disagreement')))
    out.append((WM.WorldModel, 'novelty', w_score('novelty')))

    def w_nav(real):
        def path_to_informative(self, obs, max_states=4000):
            ST['nav'] += 1
            try:
                a = real(self, obs, max_states)
            finally:
                ST['nav'] -= 1
            if ST['cap'] is not None and not ST['off']:
                ST['cap']['navigation'] = a
            return a
        return path_to_informative
    out.append((WM.WorldModel, 'path_to_informative', w_nav))

    def w_choose(real):
        def choose_action(model, obs, rng=None, mode='active'):
            if ST['off'] or mode != 'active':
                return real(model, obs, rng, mode)
            ST['cap'] = cap = {'by_action': {}, 'cur': None}
            try:
                act = real(model, obs, rng, mode)
            finally:
                ST['cap'] = None
            try:
                _decision_events(model, obs, act, cap)
            except Exception:  # noqa: BLE001  (a trace failure never changes the run)
                pass
            return act
        return choose_action
    out.append((WM, 'choose_action', w_choose))

    def w_predict(real):
        def predict(self, obs, a):
            p = real(self, obs, a)
            if ST['in_observe'] and ST['expected'] is None and not ST['off']:
                ST['expected'] = ('set', p)
            return p
        return predict
    out.append((WM.WorldModel, 'predict', w_predict))

    def w_add(real):
        def add(self, row, target):
            if ST['adds'] is None or ST['off']:
                return real(self, row, target)
            before = [(hid(self.name, h), h) for h in self.hyps]
            nlog = len(self.log)
            real(self, row, target)
            preds = ST['adds'].get('_last_preds', {}).get(self.name)
            ST['adds'].setdefault('changes', []).append(
                {'component': self.name, 'row': dict(row), 'target': target, 'before': before,
                 'after': [(hid(self.name, h), h) for h in self.hyps], 'log': self.log[nlog:],
                 'predictions': preds[1] if preds and preds[0] == dict(row) else None})
        return add
    out.append((WM.Component, 'add', w_add))

    def w_learn(real):
        def learn(self, revision=False, keep_first=False):
            if ST['adds'] is None or ST['off']:
                return real(self, revision, keep_first)
            before = [(hid(self.name, h), h) for h in self.hyps]
            nlog = len(self.log)
            r = real(self, revision, keep_first)
            ST['adds'].setdefault('learns', []).append(
                {'component': self.name, 'before': before, 'after': [(hid(self.name, h), h) for h in self.hyps],
                 'log': self.log[nlog:], 'revision': revision})
            return r
        return learn
    out.append((WM.Component, 'learn', w_learn))

    def w_observe(real):
        def observe(self, tr):
            if ST['off']:
                return real(self, tr)
            snap = {c.name: list(c.hyps) for c in self.components()}
            n_err = len(self.errors)
            ST['adds'] = {}; ST['in_observe'] = True; ST['expected'] = None
            try:
                r = real(self, tr)
            finally:
                ST['in_observe'] = False
                adds, ST['adds'] = ST['adds'], None
                exp = ST['expected']; ST['expected'] = None
            try:
                _outcome_events(self, tr, snap, adds, exp[1] if exp else None, len(self.errors) > n_err)
            except Exception:  # noqa: BLE001
                pass
            return r
        return observe
    out.append((WM.WorldModel, 'observe', w_observe))

    def w_plan(real):
        def plan(self, obs, max_states=4000):
            if ST['off']:
                return real(self, obs, max_states)
            reuse = len(ST['layouts']) > 1
            with OB.scope('STRATEGY_STARTED', 'STRATEGY_FINISHED', 'rei.worldmodel.plan', 'plan',
                          {'from': _obs_view(obs), 'layout_index': len(ST['layouts'])}) as o:
                acts, traj = real(self, obs, max_states)
                o['actions'] = acts; o['found'] = acts is not None
            if reuse:
                OB.emit('KNOWLEDGE_REUSED', 'rei.worldmodel.plan',
                        outputs={'components': {c.name: [hid(c.name, h) for h in c.hyps[:1]] for c in self.components()},
                                 'plan': acts, 'layout_index': len(ST['layouts'])},
                        rule='the model learned in an earlier layout plans in this one without new exploration')
            return acts, traj
        return plan
    out.append((WM.WorldModel, 'plan', w_plan))

    def w_reset(real):
        def reset(self, layout_seed=0):
            o = real(self, layout_seed)
            ST['layouts'].append(len(ST['layouts']))         # a new layout began (the seed itself is not recorded)
            return o
        return reset
    out.append((EW.World, 'reset', w_reset))
    return out


# ---- events -----------------------------------------------------------------------------------------------------------
def _decision_events(model, obs, act, cap):
    dis, nov = cap.get('disagreement', {}), cap.get('novelty', {})
    cands = []
    for a in range(model.A):
        d, n = dis.get(a), nov.get(a)
        cands.append({'action': a, 'disagreement': None if d is None else round(d, 6),
                      'novelty': None if n is None else round(n, 6),
                      'score': None if d is None or n is None else round(d + n, 6)})
    scores = [c['score'] for c in cands if c['score'] is not None]
    best = max(scores) if scores else None
    ties = [c['action'] for c in cands if c['score'] is not None and best is not None and abs(c['score'] - best) < 1e-12]
    if best is not None and best > 0:
        reason = 'score'
    elif act is not None and cap.get('navigation') == act:
        reason = 'navigation'
    else:
        reason = 'none'
    factors, seen_f = [], set()
    for f in cap['by_action'].get(act, []):
        k = (f['component'], repr(sorted(f['row'].items())))
        if k in seen_f:                              # the selector evaluates a component more than once per action
            continue
        seen_f.add(k)
        vals = f['predictions']
        cnt = {}
        for v, i in zip(vals, f['ids'] or [None] * len(vals)):
            cnt.setdefault(repr(v), {'value': v, 'programs': 0, 'ids': []})
            cnt[repr(v)]['programs'] += 1
            if i:
                cnt[repr(v)]['ids'].append(i)
        factors.append({'component': f['component'], 'row': f['row'], 'entropy': round(_ent(vals), 6), 'unseen': f['unseen'],
                        'predictions': list(cnt.values())})
    rule = ('ACTIVE-1: maximize disagreement + novelty over the candidate actions, ties to the smallest id; when every '
            'action scores 0, take the first step toward the nearest informative state (navigation)')
    eid = OB.emit('CANDIDATE_SELECTED', 'rei.worldmodel.choose_action', source=reason,
                  inputs={'state': _obs_view(obs), 'grid': obs['grid'] if OB.level() >= 2 else None,
                          'candidates': cands, 'step': ST['step']},
                  outputs={'action': act, 'reason': reason, 'best_score': best, 'tied': ties if len(ties) > 1 else [],
                           'tie_break': 'smallest action id' if len(ties) > 1 else None,
                           'chosen_factors': factors if OB.level() >= 2 else None},
                  rule=rule)
    ST['decision'] = eid
    if OB.level() >= 2:
        split = [f for f in factors if len(f['predictions']) > 1]
        if split:
            OB.emit('HYPOTHESES_DISAGREE', 'rei.worldmodel.disagreement', source='hypotheses',
                    outputs={'action': act, 'components': split}, deps=[eid] if eid else [],
                    rule='surviving hypotheses of a component predict different values for this action')


def _outcome_events(model, tr, snap, adds, expected, surprise):
    dec = ST['decision']; ST['decision'] = None
    deps = [dec] if dec else []
    exp_view = None if expected is None else {'agent': expected[0]['agent'], 'scalars': expected[0]['scalars'],
                                              'goal': expected[1].get('goal')}
    step = OB.emit('KNOWLEDGE_ACQUIRED', 'rei.worldmodel.observe', source='experience',
                   inputs={'step': ST['step'], 'action': tr.action, 'before': _obs_view(tr.before),
                           'grid_before': tr.before['grid'] if OB.level() >= 2 else None},
                   outputs={'expected': exp_view, 'observed': {'agent': tr.after['agent'], 'scalars': tr.after['scalars'],
                                                             'goal': tr.outcome.get('goal')},
                            'grid_after': tr.after['grid'] if OB.level() >= 2 else None,
                            'surprise': bool(surprise), 'grounded_prediction': expected is not None},
                   deps=deps, rule='one real transition: observation, action, outcome')
    ST['step'] += 1
    deps2 = [x for x in (dec, step) if x]
    failed, revised = [], []
    for ch in adds.get('changes', []):
        if ch['predictions'] is not None:
            wrong = [(i, p) for (i, _), p in zip(ch['before'], ch['predictions']) if p != ch['target']]
            if wrong:
                failed.append({'component': ch['component'], 'row': ch['row'], 'observed': ch['target'],
                               'wrong': [{'id': i, 'predicted': p} for i, p in wrong]})
    # net change over the whole step (one observation updates a component several times: cell rows, gate rebuilds)
    rejected, created = [], []
    for c in model.components():
        b = {hid(c.name, h): h for h in snap.get(c.name, [])}; a = {hid(c.name, h): h for h in c.hyps}
        rejected += [{'id': i, 'component': c.name, 'program': _prog(h)} for i, h in b.items() if i not in a]
        created += [{'id': i, 'component': c.name, 'program': _prog(h)} for i, h in a.items() if i not in b]
        logs = [d for ch in adds.get('changes', []) + adds.get('learns', []) if ch['component'] == c.name
                for kind, d in ch['log'] if kind == 'revision']
        if logs:
            revised.append({'component': c.name, 'old': sorted(b), 'new': sorted(a), 'log': logs[-2:]})
    # EDEN-1 (claude/eden1): schema priors instantiated in Component.learn are logged ('reused', ...) or
    # ('schema_rejected', ...); with no schema these log kinds never occur (a no-op on main)
    for ch in adds.get('changes', []) + adds.get('learns', []):
        for kind, d in ch['log']:
            if kind == 'reused':
                OB.emit('KNOWLEDGE_REUSED', 'rei.worldmodel.Component.learn', source='schema',
                        outputs={'component': ch['component'], 'detail': d,
                                 'hypotheses': [i for i, _ in ch.get('after', [])]}, deps=deps2,
                        rule='a schema prior from an earlier world, instantiated and consistent with every row')
            elif kind == 'schema_rejected':
                OB.emit('HYPOTHESIS_REJECTED', 'rei.worldmodel.Component.learn', source='schema',
                        outputs={'component': ch['component'], 'detail': d, 'hypotheses': []}, deps=deps2,
                        rule='no instantiation of the schema prior fits the rows; synthesis from scratch follows')
    if surprise or failed:
        OB.emit('PREDICTION_FAILED', 'rei.worldmodel.observe', source='experience',
                outputs={'expected': exp_view, 'observed': {'agent': tr.after['agent'], 'scalars': tr.after['scalars']},
                         'components': failed}, deps=deps2,
                rule='a deterministic world: a hypothesis that predicted another value is contradicted')
    if rejected:
        OB.emit('HYPOTHESIS_REJECTED', 'rei.worldmodel.Component.add', outputs={'hypotheses': rejected}, deps=deps2,
                rule='eliminated at its first contradiction')
    if created:
        OB.emit('HYPOTHESIS_CREATED', 'rei.worldmodel.Component.learn', outputs={'hypotheses': created}, deps=deps2,
                rule='synthesized from all rows of this component (LANG-2b, COND-1, COVER/COVER-4); only programs '
                     'consistent with every row are kept')
    if revised:
        impact = _impact(model, tr, snap) if ST['compare'] else None
        OB.emit('MODEL_REVISED', 'rei.worldmodel', outputs={'components': revised, 'impact': impact}, deps=deps2,
                rule='no surviving hypothesis (or a rebuilt input encoding): the component was resynthesized')


def _impact(model, tr, snap):
    """From the post-observation state: the selector's next choice and its prediction, and the plan, under the OLD
    hypothesis lists and under the revised model. Uncharged and side-effect free."""
    from rei import worldmodel as WM
    obs = tr.after
    cur = {c.name: c.hyps for c in model.components()}
    cache = model._cell_cache

    def view():
        try:
            a = WM.choose_action(model, obs, None, 'active')
        except Exception:  # noqa: BLE001
            a = None
        try:
            p = model.predict(obs, a) if a is not None else None
        except Exception:  # noqa: BLE001
            p = None
        try:
            plan, _ = model.plan(obs, 1500)
        except Exception:  # noqa: BLE001
            plan = None
        return {'next_action': a, 'predicted_after_it': _obs_view(p[0]) if p else None, 'plan': plan}
    with _uncharged():
        try:
            model._cell_cache = {}
            new = view()
            for c in model.components():
                c.hyps = snap.get(c.name, c.hyps)
            model._cell_cache = {}
            old = view()
        finally:
            for c in model.components():
                c.hyps = cur[c.name]
            model._cell_cache = cache
    return {'old_model': old, 'revised_model': new, 'same_next_action': old['next_action'] == new['next_action'],
            'same_plan': old['plan'] == new['plan']}


@contextlib.contextmanager
def tracing(level='DETAILED', path=None, compare=True, tag='eden'):
    """Record an EDEN-0 run (decisions, outcomes, revisions, plans) through rei/observe.py."""
    ST.update(cap=None, nav=0, decision=None, step=0, layouts=[], adds=None, off=0, compare=compare, expected=None,
              in_observe=False)
    saved = []
    with OB.recording(level, path) as evs:
        if OB.level() == 0:
            yield evs
            return
        for obj, attr, factory in _wrappers():
            real = getattr(obj, attr)
            saved.append((obj, attr, real)); setattr(obj, attr, factory(real))
        try:
            with OB.episode(tag, inputs={'world': 'EDEN-0 (observations, actions and outcomes only)'}, mechanism='rei.worldmodel'):
                yield evs
        finally:
            for obj, attr, real in reversed(saved):
                setattr(obj, attr, real)
