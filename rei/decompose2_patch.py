"""A completeness fix for decompose-v2's conditional search, applied REI-side (the engine stays verbatim).

`exnihilo.decompose2._try` checks each predicate once, against the branch bodies generated so far, and never
reconsiders it. A conditional d_ifn(P, F1, F2) whose predicate P appears before F1 or F2 is therefore never found
(tests/test_decompose2.py; found in the advisor's review of 2026-12-18). `complete_try` re-checks every predicate
whenever new numeric bodies have appeared since the last check, and otherwise only the new predicates, exactly as
before. Everything else is the engine's code path. `patched()` installs it for the duration of a block.
"""
import contextlib
import time

from rei import engine as _engine  # noqa: F401
from exnihilo import decompose2 as D2


def complete_try(goal, ev, ys, xs, deadline):
    if not goal.cond:
        return _ENGINE_TRY(goal, ev, ys, xs, deadline)
    st = goal.stream; idx = {D2.dump(d): i for i, d in enumerate(st.domain)}; keys = goal.spec.keys
    nums = [(b, o) for b, o in st.bodies if all(D2._num(v) for v in o)]
    preds = [(b, o) for b, o in st.bodies if all(type(v) is bool for v in o)]
    seen_nums = getattr(goal, 'nums_seen', 0)
    todo = preds if len(nums) > seen_nums else preds[goal.preds:]      # new branch bodies: every predicate again
    for pb, po in todo:
        if time.perf_counter() > deadline: raise D2._Deadline()
        T = [kk for kk in keys if po[idx[kk]] is True]; F = [kk for kk in keys if po[idx[kk]] is False]
        if len(T) < D2.MIN_SUPPORT or len(F) < D2.MIN_SUPPORT: continue
        f1 = next((b for b, o in nums if D2._agrees(o, idx, goal.spec, T)), None)
        if f1 is None: continue
        f2 = next((b for b, o in nums if D2._agrees(o, idx, goal.spec, F)), None)
        if f2 is not None:
            goal.preds, goal.nums_seen = len(preds), len(nums); return ['d_ifn', pb, f1, f2]
    goal.preds, goal.nums_seen = len(preds), len(nums)
    return None


_ENGINE_TRY = D2._try


@contextlib.contextmanager
def patched():
    D2._try = complete_try
    try:
        yield
    finally:
        D2._try = _ENGINE_TRY
