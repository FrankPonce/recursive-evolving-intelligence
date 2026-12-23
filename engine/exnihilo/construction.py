"""Construction with learned knowledge (docs/INVENTION_ENGINE.md section 59). Default off.

FactorialEnumerator = guidance.ContextualEnumerator plus Stitch-style multi-hole abstractions used in construction:
an abstraction is a base-program body with holes ['#0'] .. ['#k-1'] (k <= 2) costing one level; holes are filled from
the levels and the result is substituted into a BASE program, so the kernel never sees an abstraction (ill-typed results
are dropped by the enumerator's own infer, as one-hole macros are). Recognition (adj) and OOPS macros (set_macros) are
the parent's mechanisms. With no adj, no abstractions and no macros it is exactly the base enumerator (test).

fit_stitch(corpus) runs stitch_core (optional dependency, imported here only) and returns abstractions as JSON bodies.
"""
from . import cosmos, guidance
from .cosmos import IDENT

HOLE = '#'


def to_sexpr(p):
    if p == IDENT: return 'input'
    return p[0] if len(p) == 1 else '(' + ' '.join([p[0]] + [to_sexpr(a) for a in p[1:]]) + ')'


def _tokens(s): return s.replace('(', ' ( ').replace(')', ' ) ').split()


def from_sexpr(s, defs=None):
    """Parse Stitch output back to a JSON program; `#i` becomes ['#i']; calls to earlier abstractions are expanded."""
    toks = _tokens(s); pos = [0]; defs = defs or {}

    def parse():
        t = toks[pos[0]]; pos[0] += 1
        if t == '(':
            head = toks[pos[0]]; pos[0] += 1; args = []
            while toks[pos[0]] != ')': args.append(parse())
            pos[0] += 1
            if head in defs: return fill(defs[head], args)
            return [head] + args
        if t.startswith(HOLE): return [t]
        if t == 'input': return list(IDENT)
        if t in defs: return fill(defs[t], [])
        return [t]
    out = parse()
    return out


def holes(body):
    if not isinstance(body, list) or not body: return set()
    if isinstance(body[0], str) and body[0].startswith(HOLE) and len(body) == 1: return {int(body[0][1:])}
    return set().union(*[holes(c) for c in body[1:] if isinstance(c, list)]) if len(body) > 1 else set()


def fill(body, args):
    if isinstance(body, list) and len(body) == 1 and isinstance(body[0], str) and body[0].startswith(HOLE): return args[int(body[0][1:])]
    if not isinstance(body, list): return body
    return [body[0]] + [fill(c, args) if isinstance(c, list) else c for c in body[1:]]


def fit_stitch(corpus, iterations=10, max_arity=2, cap=24):
    import stitch_core
    progs = [to_sexpr(p) for p in corpus]
    if len(progs) < 2: return []
    res = stitch_core.compress(progs, iterations=iterations, max_arity=max_arity, no_curried_metavars=True, no_curried_bodies=True)
    defs, out = {}, []
    for a in res.abstractions:
        body = from_sexpr(a.body, defs); defs[a.name] = body
        if a.arity == 0 and cosmos.size(body) <= 2: continue                # already a level-1 program: adds branching, no reach
        out.append({'name': a.name, 'arity': a.arity, 'body': body, 'utility': getattr(a, 'utility', None)})
    return out[:cap]


class FactorialEnumerator(guidance.ContextualEnumerator):
    abstractions = ()        # [{'body', 'arity'}] ; cost one level each

    def _gen(self, r, lvl):
        yield from super()._gen(r, lvl)
        lv = self.levels[r]
        for ab in self.abstractions:
            body, k = ab['body'], ab['arity']; rest = lvl - 1
            if k == 0:
                if rest == 0: yield body
            elif k == 1:
                for p, _ in lv.get(rest, []): yield fill(body, [p])
            elif k == 2:
                for a in range(rest + 1):
                    for p, _ in lv.get(a, []):
                        for q, _ in lv.get(rest - a, []): yield fill(body, [p, q])


class CompleteEnumerator(FactorialEnumerator):
    """Section 61: search.Enumerator._gen (pinned) never builds a binary or ternary call whose LAST argument is the bare
    input (its loops start the last argument at level 1). This subclass yields the original's candidates, then exactly
    the missing ones, so concat(sort x, x) or d_ifl(c, f x, x) become reachable at their natural level. With adj, the
    missing calls are priced the same way as the parent's."""

    def _gen(self, r, lvl):
        yield from super()._gen(r, lvl)
        lv = self.levels[r]
        for op, (ins, o, _) in sorted(cosmos.OPS.items()):
            if len(ins) == 2:
                if ins[1] not in ('*', 'list'): continue
                rest = lvl - self.op_cost.get(op, 1); a2 = self._a(op, 1, IDENT)
                for a in range(rest + 1):
                    for p, k in lv.get(a, []):
                        if ins[0] in ('*', k) and a + self._a(op, 0, p) + a2 == rest: yield [op, p, list(IDENT)]
            elif len(ins) == 3:
                if ins[2] not in ('*', 'list'): continue
                rest = lvl - self.op_cost.get(op, 1); a3 = self._a(op, 2, IDENT)
                for a in range(rest + 1):
                    for b in range(rest + 1 - a):
                        for p, k in lv.get(a, []):
                            if ins[0] not in ('*', k): continue
                            a1 = self._a(op, 0, p)
                            for q, k2 in lv.get(b, []):
                                if ins[1] in ('*', k2) and a + b + a1 + self._a(op, 1, q) + a3 == rest: yield [op, p, q, list(IDENT)]
