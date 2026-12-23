"""Computational discovery profiler: where along the pipeline do potential discoveries get lost?

Post-hoc analysis of a finished state (no engine change, no effect on search). Stages and measures (Astra, 2026-12-01):

  proposal      valid proposals per second; error share and top error kinds
  relation      share of proposals whose expanded program relates two DERIVED values (a binary node whose two
                arguments both contain an operator), the construction H18-L found missing
  novelty       new behaviours (trial novelty) per second; semantic redundancy = valid but not new
  semantics     distinct non-trivial partitions of each root's base conditions (memory.measure), per second
  depth         novel discoveries and novelty rate by expanded program size (operators)
  retention     probability that a novel discovery later becomes part of a library abstraction (contains its body)
  productivity  probability that an abstraction is used by a later novel discovery, and how often

`profile(s, seconds)` works for engine states and for pseudo-states built by baselines (examples/enumerate_baseline.py).
"""
from __future__ import annotations
from collections import Counter
from . import cosmos
from .cosmos import IDENT, compact, compose_world, size, refs, contains_sub

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)
BINARY = {op for op, (ins, _, _) in cosmos.OPS.items() if len(ins) >= 2}


def _derived(q): return q != IDENT and not (isinstance(q, list) and q[0].startswith('hole'))


def relates_derived(e):
    """Some node with >= 2 arguments has at least two arguments that contain an operator (not bare input)."""
    stack = [e]
    while stack:
        q = stack.pop()
        if len(q) >= 3 and sum(_derived(a) for a in q[1:]) >= 2: return True
        stack.extend(c for c in q[1:] if isinstance(c, list))
    return False


def _ops(e): return sum(1 for _ in _walk(e)) - _leaves(e)


def _walk(e):
    yield e
    for c in e[1:]: yield from _walk(c)


def _leaves(e): return sum(1 for q in _walk(e) if len(q) == 1)


def profile(s, seconds=None):
    trials = s['trials']; lib = s.get('lib', {}); n = len(trials)
    ok = [t for t in trials if t.get('ok')]; novel = [t for t in ok if t.get('novel')]
    errors = Counter((t.get('error') or '?').split(':')[0][:40] for t in trials if not t.get('ok'))
    rel = 0; rel_novel = 0; depth_ok = Counter(); depth_novel = Counter(); expanded = {}
    for t in ok:
        w = s['worlds'].get(t['world'])
        if not w: continue
        try: e = compact(compose_world(w, t['program']), lib)
        except ERR: continue
        expanded[t['trial']] = e; d = min(_ops(e), 20); depth_ok[d] += 1
        r = relates_derived(e); rel += r
        if t.get('novel'): depth_novel[d] += 1; rel_novel += r
    # retention: a novel discovery born before an abstraction whose (expanded) body it contains
    absn = [(v['born'], compact(v['program'], lib)) for k, v in lib.items() if 'abstraction' in v and not v.get('memory')]
    entered = 0
    for t in novel:
        e = expanded.get(t['trial'])
        if e is not None and any(born >= t['trial'] and contains_sub(e, body) for born, body in absn): entered += 1
    # productivity: later novel discoveries that use the abstraction
    uses = {}
    for k, v in lib.items():
        if 'abstraction' not in v: continue
        uses[k] = sum(1 for t in novel if t['trial'] > v['born'] and k in refs(t['program']))
    per = lambda x: x / seconds if seconds else None
    from .memory import measure
    try: sem = measure(s)['distinctions']
    except ERR: sem = None
    return {'trials': n, 'seconds': seconds, 'valid_share': len(ok) / max(1, n), 'valid_per_s': per(len(ok)),
            'novel_per_s': per(len(novel)), 'semantic_redundancy': 1 - len(novel) / max(1, len(ok)),
            'distinctions': sem, 'distinctions_per_s': per(sem) if sem is not None else None,
            'relates_derived_share': rel / max(1, len(ok)), 'relates_derived_novel': rel_novel,
            'top_errors': errors.most_common(4),
            'depth_novel': {str(d): depth_novel[d] for d in sorted(depth_novel)},
            'depth_novelty_rate': {str(d): round(depth_novel[d] / depth_ok[d], 3) for d in sorted(depth_ok)},
            'abstractions': len(absn), 'retention': entered / max(1, len(novel)),
            'productive_abstractions': sum(u > 0 for u in uses.values()) / max(1, len(uses)) if uses else None,
            'uses_per_abstraction': sum(uses.values()) / max(1, len(uses)) if uses else None}
