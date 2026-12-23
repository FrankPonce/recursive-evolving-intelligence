"""Acquisition of executable and compositional knowledge from solved problems (docs/INVENTION_ENGINE.md 73.2; CUMULUS).

Two memory strategies (Astra):
  executable     the whole solution, stored as a one-argument procedure (its input)
  compositional  typed, parameterized fragments LIFTED out of solutions: a subterm that reads enclosing variables becomes
                 a procedure whose parameters are exactly those free variables (capture-safe: de Bruijn indices are
                 rewritten relative to the subterm's own binders), kept only when the same fragment recurs in
                 solutions of DIFFERENT problems (a compression criterion, Stitch/DreamCoder-style, much simplified)
Every stored procedure must pass Σ2's static type check (sigma2.procedure enforces it) and carries provenance
('acquired', with the problems it came from) in the append-only ledger. Costs of acquisition are recorded even when a
procedure is never reused. Uses of a procedure are later classified as RECALL (the call is the whole program) or
COMPOSITION (the call is part of a larger program).
"""
import json
import time

from . import sigma2 as S


def free_vars(t, depth=0):
    """Free de Bruijn indices of term t (relative to the term's top), as a set."""
    if not isinstance(t, list) or not t or not isinstance(t[0], str): return set()
    tag = t[0]
    if tag == 'var': return {t[1] - depth} if t[1] >= depth else set()
    if tag == 'lit': return set()
    if tag == 'lam': return free_vars(t[2], depth + t[1])
    if tag == 'let': return free_vars(t[1], depth) | free_vars(t[2], depth + 1)
    out = set()
    for c in t[1:]: out |= free_vars(c, depth)
    return out


def rename(t, mapping, depth=0):
    """Rewrite free variables of t: free index i (relative to t's top) becomes mapping[i]."""
    if not isinstance(t, list) or not t or not isinstance(t[0], str): return t
    tag = t[0]
    if tag == 'var': return ['var', mapping[t[1] - depth] + depth] if t[1] >= depth else t
    if tag == 'lit': return t
    if tag == 'lam': return ['lam', t[1], rename(t[2], mapping, depth + t[1])]
    if tag == 'let': return ['let', rename(t[1], mapping, depth), rename(t[2], mapping, depth + 1)]
    if tag in ('prim', 'call'): return [tag, t[1]] + [rename(c, mapping, depth) for c in t[2:]]
    return [tag] + [rename(c, mapping, depth) for c in t[1:]]


def lift(t):
    """Lambda-lift a subterm: (params, body, free) where the body's free variables are the procedure's parameters
    0..n-1 in order of their outer indices. Returns None for closed constants (nothing to parameterize)."""
    fv = sorted(free_vars(t))
    if not fv: return None
    return len(fv), rename(t, {v: i for i, v in enumerate(fv)}), fv


def subterms(t, depth=0):
    """(subterm, binder depth) for every tagged node, with the context depth needed to lift it."""
    if not isinstance(t, list) or not t or not isinstance(t[0], str): return
    yield t, depth
    tag = t[0]
    if tag == 'lam': yield from subterms(t[2], depth + t[1]); return
    if tag == 'let': yield from subterms(t[1], depth); yield from subterms(t[2], depth + 1); return
    if tag in ('lit', 'var'): return
    for c in (t[2:] if tag in ('prim', 'call') else t[1:]): yield from subterms(c, depth)


def fragments(solution, min_size=3, max_size=10):
    """Liftable fragments of one solution: canonical (params, body) keys."""
    out = {}
    for sub, _ in subterms(solution):
        if sub[0] in ('lam', 'lit', 'var') or not min_size <= S.nodes(sub) <= max_size: continue
        lifted = lift(sub)
        if lifted is None: continue
        n, body, _ = lifted
        out[json.dumps([n, body])] = (n, body)
    return out


class Library:
    """REI's acquired procedures for one CUMULUS arm, with lifecycle accounting."""

    def __init__(self, strategy):
        assert strategy in ('none', 'executable', 'compositional', 'taught', 'irrelevant')
        self.strategy = strategy; self.names = []; self.origin = {}; self.solutions = {}; self.cost_s = 0.0; self.refused = 0

    def add(self, params, body, provenance, note):
        try: name = S.procedure(params, body, provenance, note)
        except (S.Invalid, S.Exhausted): self.refused += 1; return None
        if name not in self.names: self.names.append(name); self.origin[name] = note
        return name

    def acquire(self, task_id, solution):
        """After solving a problem: retain according to the strategy. Returns the names added."""
        if self.strategy in ('none', 'taught', 'irrelevant') or solution is None: return []
        t0 = time.perf_counter(); added = []
        self.solutions[task_id] = solution
        if self.strategy in ('executable', 'compositional'):
            n = self.add(1, solution, 'acquired', f'solution of {task_id}')
            if n: added.append(n)
        if self.strategy == 'compositional':                           # fragments recurring across different problems
            counts = {}
            for tid, sol in self.solutions.items():
                for k, (n, body) in fragments(sol).items(): counts.setdefault(k, (n, body, set()))[2].add(tid)
            for k, (n, body, tids) in counts.items():
                if len(tids) >= 2:
                    name = self.add(n, body, 'acquired', f'fragment shared by {sorted(tids)}')
                    if name: added.append(name)
        self.cost_s += time.perf_counter() - t0
        return added


def uses(program, names):
    """How a program uses library procedures: 'recall' (the program is one call on the input), 'composition' (a call
    inside a larger program), or None."""
    calls = [t for t, _ in subterms(program) if t[0] == 'call' and t[1] in names]
    if not calls: return None
    if program[0] == 'call' and program[2:] == [['var', 0]]: return 'recall'
    return 'composition'
