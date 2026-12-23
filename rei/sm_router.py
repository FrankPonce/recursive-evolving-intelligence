"""Specialist router for the conditional / state-machine synthesizer (COVER-4, owner decision 2026-12-21: COVER is a
specialist, not a universal default). Design: experiments/COVER-4/RULE.md.

    route(task, declared=None) -> {'route': bool, 'reason': str, 'features': {...}}

LEGITIMATE information only:
  1. an explicit task / environment type when one is supplied: `declared`, or the task's own 'type' / 'env' / 'types'
     fields (e.g. lang-str typed tasks). It routes if it names a state machine or a State / Act sequence type;
  2. otherwise STRUCTURAL features of the VISIBLE cases (inputs and outputs), never the hidden cases.
NEVER the benchmark name, family, file, task id or any evaluation metadata: `route` reads only task['cases'] and the
declared type fields, and `features()` only the visible inputs and outputs (tests/test_sm_router.py checks that changing
the id or adding hidden cases does not change the decision).

Structural decision (all values flat integer lists; small finite alphabets: at most MAX_IN distinct input values and at
most MAX_OUT distinct output values across the visible cases), routed if any of:
  trace        outputs as long as inputs; the output is NOT a function of the current input alone, but IS a function
               of (previous output or 0, current input)       -> an observed-state transition
  inverse      outputs as long as inputs; not a function of the current input, but a function of (previous input or 0,
               current input)                                  -> a horizon-1 control / inverse model
  observation  outputs as long as inputs, output alphabet <= MAX_OBS, and the output is a function of neither the current
               input nor (previous output, input)              -> a latent state seen through observations
  final        every output has length 1 and every input length >= 2, small alphabets -> a final-state prediction
  plan         every input is a pair, outputs are action lists over a small alphabet     -> a plan
Environment-independent: typed observations in (sequences of small symbols), a decision out. The same router can serve
other environments (Automata, EDEN) that supply traces in this shape.
Charging: when a work meter is active, `visits_logical` per element read (the router runs inside the solve).
"""
from __future__ import annotations

MAX_IN, MAX_OUT, MAX_OBS = 6, 8, 3
SM_TYPE_TOKENS = {'state', 'states', 'automaton', 'automata', 'mealy', 'moore', 'fsm', 'transition', 'transitions',
                  'act', 'action', 'actions', 'state_machine', 'statemachine'}      # whole tokens only ('exact' is not 'act')
LAST = None              # the decision of the most recent route() call (recorded per row by harnesses)
STATS = {'calls': 0, 'routed': 0}


def _charge(n):
    from rei import work
    m = work._ACTIVE[-1] if work._ACTIVE else None
    if m is not None and n:
        m.charge('visits_logical', n)


def _functional(pairs):
    seen = {}
    for k, v in pairs:
        if seen.setdefault(k, v) != v:
            return False
    return True


def _declared(task, declared):
    vals = [declared] if declared is not None else []
    for k in ('type', 'env', 'types', 'env_type'):
        if isinstance(task, dict) and task.get(k) is not None:
            vals.append(task[k])
    import re
    text = ' '.join(str(v) for v in vals).lower()
    toks = set(re.findall(r'[a-z_]+', text))
    return text, bool(toks & SM_TYPE_TOKENS)


def features(cases):
    """Structural features of the visible cases (inputs and outputs only)."""
    ins = [c.get('input') for c in cases]; outs = [c.get('output') for c in cases]
    flat = lambda xs: all(isinstance(x, list) and all(type(v) is int for v in x) for x in xs)  # noqa: E731
    f = {'flat_ints': bool(cases) and flat(ins) and flat(outs)}
    if not f['flat_ints']:
        return f
    a_in = {v for x in ins for v in x}; a_out = {v for y in outs for v in y}
    f.update(n_in=len(a_in), n_out=len(a_out), small=len(a_in) <= MAX_IN and len(a_out) <= MAX_OUT)
    same = all(len(x) == len(y) for x, y in zip(ins, outs))
    f['same_length'] = same
    if same:
        cur = [(a, b) for x, y in zip(ins, outs) for a, b in zip(x, y)]
        prev_out = [((p, a), b) for x, y in zip(ins, outs) for p, a, b in zip([0] + y[:-1], x, y)]
        prev_in = [((p, a), b) for x, y in zip(ins, outs) for p, a, b in zip([0] + x[:-1], x, y)]
        f['f_cur'] = _functional(cur); f['f_prev_out'] = _functional(prev_out); f['f_prev_in'] = _functional(prev_in)
    f['final'] = all(len(y) == 1 for y in outs) and all(len(x) >= 2 for x in ins)
    f['pairs'] = all(len(x) == 2 for x in ins) and not same
    return f


def route(task, declared=None):
    global LAST
    STATS['calls'] += 1
    cases = task.get('cases', []) if isinstance(task, dict) else []
    _charge(sum(len(c.get('input') or []) + len(c.get('output') or []) for c in cases
                if isinstance(c.get('input'), list) and isinstance(c.get('output'), list)))
    text, sm_declared = _declared(task, declared)
    f = features(cases)
    reason = None
    if sm_declared:
        reason = 'declared type: ' + text[:60]
    elif f.get('flat_ints') and f.get('small'):
        if f.get('same_length') and not f['f_cur'] and f['f_prev_out']:
            reason = 'trace'
        elif f.get('same_length') and not f['f_cur'] and f['f_prev_in']:
            reason = 'inverse'
        elif f.get('same_length') and not f['f_cur'] and not f['f_prev_out'] and f['n_out'] <= MAX_OBS:
            reason = 'observation'
        elif f.get('final'):
            reason = 'final'
        elif f.get('pairs'):
            reason = 'plan'
    LAST = {'route': reason is not None, 'reason': reason or 'not routed', 'features': f}
    STATS['routed'] += LAST['route']
    return LAST
