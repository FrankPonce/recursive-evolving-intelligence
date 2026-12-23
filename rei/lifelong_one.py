"""The lifelong default as ONE REI's loop (PREPARED for ONE-REI-2; merged only if its frozen rule passes and one identity
check holds). Switch: rei/defaults.py LIFELONG_ONE (REI_LIFELONG=one | ll; REI_LEGACY_DEFAULTS=1 runs neither).

When it applies (defaults.lifelong_one(rei)): REI in lifelong mode, built with every constructor argument at its default,
not driven by a caller's own Learner, without a CTX configuration (rei.context.configure:
the CTX runners keep the earlier lifelong machinery, contexts, store and LIB-BOUND, which this replaces), and not under
the legacy switch. Then, exactly as experiments/ONE-REI-2/run.py runs the arm ONE:
  solve        today's single-shot profile through rei.onerei.Learner's bounded offer, the whole allowance in one phase,
               inside its own Rei.exam(), so engine statistics never carry between tasks; only the Learner's knowledge does
  learn        Learner.learn (her own visible fits; translated as STORE-1); no semantic memory is written
  consolidate  Learner.consolidate(level) with the level of the latest learned task: AB-2's recursive library rule plus
               whole level-0 / level-1 solutions as named entries
The Learner lives on the Rei (rei._one), so it is pickled with checkpoints.
"""
from __future__ import annotations


def learner(rei):
    L = rei.__dict__.get('_one')
    if L is None:
        from rei import onerei
        from rei import defaults
        L = rei._one = onerei.Learner(rei, on=True)
        L.memory = defaults.lifelong_memory()   # ONE+MEMORY in the lifelong default (on; REI_ONE_MEMORY=0 turns it off)
        rei._onerei_driven = False             # this Learner IS the lifelong default's own
    return L


def solve(rei, task, seconds):
    L = learner(rei)
    saved = rei.mode
    rei._one_inside = True
    try:
        rei.mode = 'single-shot'
        with rei.exam():
            r, rec = L.solve(task, seconds)
        rei._one_last = rec
        if isinstance(r, dict) and callable(r.get('ok')):
            ok = r['ok']                     # the answer's check runs in the mode the solve ran in (GATE2 diagnosis: a
            r = dict(r, ok=lambda cases, _ok=ok: _as_single_shot(rei, lambda: _ok(cases)))   # deduce program needs the profile)
        return r
    finally:
        rei.mode = saved
        rei._one_inside = False


def _as_single_shot(rei, fn):
    """run fn() with the REI in the single-shot mode, as experiments/ONE-REI-2/run.py holds it throughout"""
    saved = rei.mode; rei.mode = 'single-shot'
    try:
        return fn()
    finally:
        rei.mode = saved


def learn(rei, task, program):
    rei._one_level = task.get('level', rei.__dict__.get('_one_level'))
    L = learner(rei)
    _as_single_shot(rei, lambda: L.learn(task, program))


def consolidate(rei):
    L = learner(rei); rei._one_cons = True
    try:
        return _as_single_shot(rei, lambda: L.consolidate(rei.__dict__.get('_one_level')))
    finally:
        rei._one_cons = False
