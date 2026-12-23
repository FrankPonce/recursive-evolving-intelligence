"""Complete argument partitions for REI's typed enumerator (docs/INVENTION_ENGINE.md 71.1; Astra's source audit, P0-1).

The pinned generator (search.Enumerator._gen) builds an n-ary call at level L from arguments whose levels sum to
L - cost(op), but its loops never give the LAST argument level 0 (the bare input):
  binary   `for a in range(rest)` -> b = rest - a >= 1: the partition (rest, 0) is missing, so [op, p, x] and, at the
           smallest level, [op, x, x] (x*x, concat(x, x)) are never built
  ternary  c = rest - a - b >= 1: every partition with c = 0 is missing (d_ifn(c, a, x), d_ifl(c, f x, x))
construction.CompleteEnumerator (section 61) repairs this for plain search when the last argument is list-typed only.
This module yields exactly the missing calls, for any argument type, with the typed enumerator's own pruning, so the
union equals the full set of well-typed calls at each level (checked against an exhaustive reference enumerator in
tests/test_complete.py). Default off: a new enumerator class; search.py and typed.py (pinned) are unchanged.
"""
from . import cosmos, typed
from .cosmos import OPS


def missing_calls(lv, lvl, op_cost):
    """The calls search.Enumerator._gen omits at level lvl (kinds checked exactly as there: '*' or equal)."""
    for op, (ins, o, _) in sorted(OPS.items()):
        rest = lvl - op_cost.get(op, 1)
        if rest < 0: continue
        if len(ins) == 2:
            for p, k in lv.get(rest, []):
                if ins[0] not in ('*', k): continue
                for q, k2 in lv.get(0, []):
                    if ins[1] in ('*', k2): yield [op, p, q]
        elif len(ins) == 3:
            for a in range(rest + 1):
                b = rest - a
                for p, k in lv.get(a, []):
                    if ins[0] not in ('*', k): continue
                    for q, k2 in lv.get(b, []):
                        if ins[1] not in ('*', k2): continue
                        for u, k3 in lv.get(0, []):
                            if ins[2] in ('*', k3): yield [op, p, q, u]


class CompleteTypedEnumerator(typed.TypedEnumerator):
    """typed.TypedEnumerator plus the missing partitions (same fine-kind pruning on them)."""

    def _gen(self, r, lvl):
        yield from super()._gen(r, lvl)
        for q in missing_calls(self.levels[r], lvl, self.op_cost):
            if self.prune:
                args = q[1:]
                if not all(typed._fits(q[0], i, self.fk.get(id(a))) for i, a in enumerate(args)):
                    typed.COUNTS['skipped_constructions'] += 1; continue
            yield q
