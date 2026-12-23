"""META-1 Stage C: the online MH2 policy (experiments/META-1/PREREG.md; model from Stage B, RESULT-AB.md).

At MH2's decision point (REI's ordinary solve returned an incumbent), predict the incremental correctness and cost of
generating and selecting alternatives, and run MH2 only if P(gain) - P(loss) >= lambda * max(0, E[cost]). The work a
skipped MH2 does not spend is reinvested through the larger per-task allowance the policy runs at (the matched budget
B_L of Stage B), not inside the task.

Features are decision-time information only and are computed exactly as experiments/META-1/analyze.py computed them
from the rows the model was trained on (tests/test_meta1.py checks parity): the task's visible cases; the solve so far
(work used as a fraction of the allowance; under a wall budget the elapsed fraction instead), the router's decision,
native searches, the incumbent's size and route. Pure arithmetic: nothing here is charged or executes a program.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parent / 'meta1_mh2_policy.json'
MODEL_V2_PATH = Path(__file__).resolve().parent / 'meta1_mh2_policy_v2.json'   # PREREG2: P(replace) >= tau
SCALE = 1e11
VIAS = ('deduce', 'bidir', 'compose1', 'const1', 'decompose', 'conceptgraph', 'macfac', 'cover', 'multihyp', 'neuro_c2')
STATS = {'decisions': 0, 'skipped': 0, 'ran': 0}
LAST = None
# ---- the per-Rei work bank (META1V2 in the default, PREREG3.md): no external ledger at runtime ----
BANK_DEPOSIT = 0.25        # a skipped MH2 banks this fraction of the allowance it left (MH2 used ~0.40 of it on generated tasks)
BANK_CAP = 1.0             # largest bonus per solve, seconds (the budget step 10 -> 10.5 s, RESULT-AB)
BANK_HORIZON = 10          # bonus = min(cap, bank / horizon): spread over the next solves
LAST_TASK = None           # per solve: bonus, bank before / after, deposited, withdrawn (benchmark rows read it)
BANK_ATTRS = ('_meta1_bank', '_meta1_bank_target')   # where a Rei keeps its bank(s); Rei.exam() sets them aside
BANK_ON = [False]          # the bank wrapper is installed (only then do skipped MH2 decisions deposit)
TARGET_PATH = Path(__file__).resolve().parent / 'meta1_budget_target.json'   # EFFORT-1 (TEST-PLAN.md): who gets the bonus
_TARGET = [None]


def target_flag(task, path=None):
    """EFFORT-1: does the budget predictor flag this task (visible cases only, before the solve)? Records P."""
    if _TARGET[0] is None:
        _TARGET[0] = json.loads(Path(path or TARGET_PATH).read_text(encoding='utf-8'))
    m = _TARGET[0]
    p = _apply(m['model'], [float(v) for v in task_features({'cases': task['cases']})])
    return p >= m['threshold'], p


BANK_KEY = ['_meta1_bank']  # the bank in use: one per Rei and mode (BANKT keeps its own, so two arms sharing a Rei never mix)


def _bank(rei):
    b = getattr(rei, BANK_KEY[0], None)
    if b is None:
        b = {'bank': 0.0, 'unit': None}; setattr(rei, BANK_KEY[0], b)
    return b


def deposit(rei, left, seconds, unit):
    """a skipped MH2: bank a conservative fraction of the allowance it left (work units or wall seconds)"""
    b = _bank(rei)
    amount = BANK_DEPOSIT * max(0.0, left - 0.05 * seconds * (SCALE if unit == 'units' else 1.0))
    b['bank'] += amount; b['unit'] = unit
    if LAST_TASK is not None:
        LAST_TASK['deposited'] = round(LAST_TASK.get('deposited', 0.0) + amount, 3)
    return amount


def bank_installed(target=False):
    """patch Rei._solve (outermost): before a solve, pay bonus = min(cap, bank / horizon) from a positive bank by extending
    its allowance; after it, withdraw only the work spent beyond the base allowance (a solve that finished within it
    costs the bank nothing). Deposits come from skipped MH2 decisions (multihyp._solve_mh2)."""
    import contextlib
    from rei import solver, work

    @contextlib.contextmanager
    def cm():
        real = solver.Rei._solve

        def _solve(self, task, seconds, offer=None):
            global LAST_TASK
            from rei.multihyp import _now
            BANK_KEY[0] = '_meta1_bank_target' if target else '_meta1_bank'
            b = _bank(self); m = work.active()
            unit = 'units' if (m is not None and m.limit is not None) else 'seconds'
            bank_s = b['bank'] / SCALE if unit == 'units' else b['bank']
            bonus = min(BANK_CAP, max(0.0, bank_s) / BANK_HORIZON)
            LAST_TASK = {'bonus': round(bonus, 6), 'bank_before': round(bank_s, 6), 'unit': unit}
            if target:                             # EFFORT-1 BANKT: only flagged tasks receive the bonus; the bank keeps the rest
                flag, p = target_flag(task)
                LAST_TASK.update(flagged=flag, p_target=round(p, 6))
                if not flag:
                    bonus = 0.0; LAST_TASK['bonus'] = 0.0
            if unit == 'units':
                limit0 = m.limit; m.limit = limit0 + round(bonus * SCALE)
            t0 = _now()
            try:
                return real(self, task, seconds + bonus, offer)
            finally:
                if unit == 'units':
                    over = max(0, m.units() - limit0); m.limit = limit0 + round(bonus * SCALE)
                    b['bank'] -= over
                else:
                    over = max(0.0, (_now() - t0) - seconds); b['bank'] -= over
                LAST_TASK['withdrawn'] = round(over / SCALE if unit == 'units' else over, 6)
                LAST_TASK['bank_after'] = round(b['bank'] / SCALE if unit == 'units' else b['bank'], 6)
        solver.Rei._solve = _solve; BANK_ON[0] = True
        try:
            yield
        finally:
            solver.Rei._solve = real; BANK_ON[0] = False
    return cm()
_MODEL = [None, None]


def nodes(p):
    return 1 + sum(nodes(c) for c in p[1:]) if isinstance(p, list) and p and isinstance(p[0], str) else 1


def _kind(v):
    return 'bool' if type(v) is bool else 'int' if type(v) is int else 'list' if isinstance(v, list) else 'str' if isinstance(v, str) else 'other'


def task_features(t):
    """visible cases only (identical to experiments/META-1/analyze.py task_features)"""
    cs = t['cases']; xs = [c['input'] for c in cs]; ys = [c['output'] for c in cs]
    ik = {_kind(x) for x in xs}; ok = {_kind(y) for y in ys}
    L = lambda v: len(v) if isinstance(v, (list, str)) else 1
    lx = sum(L(x) for x in xs) / len(xs); ly = sum(L(y) for y in ys) / len(ys)
    nums = [abs(v) for v in sum([x if isinstance(x, list) else [x] for x in xs + ys], []) if type(v) is int]
    sub = sum(1 for x, y in zip(xs, ys) if isinstance(x, list) and isinstance(y, list) and all(e in x for e in y)) / len(cs)
    return [len(cs) / 24.0, ik == {'list'}, ok == {'list'}, ok == {'int'}, ok == {'bool'}, math.log1p(lx) / 3, math.log1p(ly) / 3,
            (ly / lx) if lx else 0.0, len({json.dumps(y) for y in ys}) / len(ys), len({L(y) for y in ys}) == 1, sub,
            math.log1p(max(nums + [0])) / 5]


def mh2_features(used_fraction, routed, par_searches, program, via):
    """the solve without MH2 up to the incumbent (identical to analyze.py row_features('mh2', ...))"""
    via = str(via or '').split(':')[-1]
    f = [min(1.5, used_fraction), routed, math.log1p(sum(par_searches or [0])) / 3]
    f += [math.log1p(nodes(program)) / 3 if program is not None else 0.0] + [via.startswith(v) for v in VIAS]
    return f


def load(path=None):
    path = str(path or MODEL_PATH)
    if _MODEL[0] != path:
        _MODEL[0], _MODEL[1] = path, json.loads(Path(path).read_text(encoding='utf-8'))
    return _MODEL[1]


def _apply(m, x, logistic=True):
    z = sum(w * ((v - mu) / sd) for w, v, mu, sd in zip(m['w'], x, m['mu'], m['sd'])) + m['w'][-1]
    return 1 / (1 + math.exp(-max(-60, min(60, z)))) if logistic else z


def decide(task, used_fraction, routed, par_searches, program, via, model_path=None):
    """True: run MH2. Records the decision in LAST / STATS."""
    global LAST
    m = load(model_path)
    x = [float(v) for v in task_features(task) + mh2_features(used_fraction, routed, par_searches, program, via)]
    if m.get('kind') == 'v2':                       # PREREG2: keep MH2 wherever it may replace the incumbent
        pr = _apply(m['replace'], x)
        run = pr >= m['tau']
        STATS['decisions'] += 1; STATS['ran' if run else 'skipped'] += 1
        LAST = {'run': run, 'p_replace': round(pr, 6), 'model': m.get('version')}
        return run
    pg, pl = _apply(m['gain'], x), _apply(m['loss'], x)
    cost = _apply(m['cost'], x, logistic=False)
    run = pg - pl >= m['lambda'] * max(0.0, cost)
    STATS['decisions'] += 1; STATS['ran' if run else 'skipped'] += 1
    LAST = {'run': run, 'p_gain': round(pg, 6), 'p_loss': round(pl, 6), 'cost_units': round(cost), 'model': m.get('version')}
    return run
