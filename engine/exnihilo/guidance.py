"""Learned search guidance (docs/INVENTION_ENGINE.md section 52). Default off.

G1 (existing, adopted): knowledge.fit_grammar's unigram tiers set Enumerator.op_cost.
G2 (here): a contextual grammar, after DreamCoder's: the cost of a node depends on its parent operator, its argument
slot and the child's root operator. In level terms, op(c1..ck) sits at op_cost(op) + sum(level(ci) + adj(op, i, root(ci))),
with adj in ADJ_TIERS fitted from counts in a corpus of solutions (top 30 % of used triples 0, other used 1, unused 2:
the same three tiers as fit_grammar, so nothing becomes unreachable). With every adj 0 the enumeration order is exactly
the base enumerator's (test). search.py is pinned, so this is a subclass of schedule.ResumableEnumerator.
"""
from collections import Counter

from . import cosmos, schedule
from .cosmos import OPS, IDENT, substitute

ADJ_TIERS = (0, 1, 2)


def root(p): return p[0]


def triples(p):
    """(parent, slot, child root) for every edge of a program; a higher-order body (slot 0) is skipped."""
    out = []
    if p == IDENT or not isinstance(p, list): return out
    kids = list(enumerate(p[1:]))
    if p[0] in cosmos.HIGHER: kids = kids[1:]
    for i, c in kids:
        if isinstance(c, list) and c and isinstance(c[0], str):
            out.append((p[0], i, root(c))); out += triples(c)
    return out


def fit_context(solutions):
    """Returns {(op, slot, child_root): adj}; triples absent from the result cost the unused tier."""
    cnt = Counter(t for p in solutions for t in triples(p))
    if not cnt: return {}
    used = sorted(cnt.values(), reverse=True); hi = used[max(0, int(len(used) * 0.3) - 1)]
    return {t: (ADJ_TIERS[0] if c >= hi else ADJ_TIERS[1]) for t, c in cnt.items()}


class ContextualEnumerator(schedule.ResumableEnumerator):
    """adj: {(op, slot, child_root): extra levels}; unused triples cost `unused` (ADJ_TIERS[2] once fitted, 0 when
    adj is empty, which reproduces the base enumerator)."""
    adj = {}
    unused = 0

    def _a(self, op, slot, p): return self.adj.get((op, slot, root(p)), self.unused)

    def _gen(self, r, lvl):
        lv = self.levels[r]; A = sorted(set(ADJ_TIERS) | {self.unused})
        for op, (ins, o, _) in sorted(OPS.items()):
            if len(ins) != 1: continue
            for a in A:
                for p, k in lv.get(lvl - self.op_cost.get(op, 1) - a, []):
                    if ins[0] in ('*', k) and self._a(op, 0, p) == a: yield [op, p]
        for mk, body, mo, mc in self.macros:
            for p, k in lv.get(lvl - mc, []):
                if mk == k: yield substitute(body, p)
        for op, (ins, o, _) in sorted(OPS.items()):
            if len(ins) != 2: continue
            rest = lvl - self.op_cost.get(op, 1)
            for a in range(rest):
                for p, k in lv.get(a, []):
                    if ins[0] not in ('*', k): continue
                    a1 = self._a(op, 0, p)
                    for a2 in A:
                        b = rest - a - a1 - a2
                        if b < 1: continue
                        for q, k2 in lv.get(b, []):
                            if ins[1] in ('*', k2) and self._a(op, 1, q) == a2: yield [op, p, q]
        for op, (ins, o, _) in sorted(OPS.items()):
            if len(ins) != 3: continue
            rest = lvl - self.op_cost.get(op, 1)
            for a in range(rest):
                for b in range(rest - a):
                    for p, k in lv.get(a, []):
                        if ins[0] not in ('*', k): continue
                        a1 = self._a(op, 0, p)
                        for q, k2 in lv.get(b, []):
                            if ins[1] not in ('*', k2): continue
                            a2 = self._a(op, 1, q)
                            for a3 in A:
                                c = rest - a - b - a1 - a2 - a3
                                if c < 1: continue
                                for u, k3 in lv.get(c, []):
                                    if ins[2] in ('*', k3) and self._a(op, 2, u) == a3: yield [op, p, q, u]
        if not self.no_higher:
            for op, (fin, fout, args, out, _) in sorted(cosmos.HIGHER.items()):
                for F, fo in self.pools.get((fin, fout), []):
                    rest = lvl - self.op_cost.get(op, 1) - fo
                    for a in A:
                        if rest - a < 0: continue
                        for p, k in lv.get(rest - a, []):
                            if args[0] in ('*', k) and self._a(op, 1, p) == a: yield [op, F, p]
