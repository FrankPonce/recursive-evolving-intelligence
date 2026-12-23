"""Anti-unification over rewrite pairs (docs/INVENTION_ENGINE.md section 44; a taught acquisition peer).

A law (longer program, shorter program) becomes its skeleton: operator names are replaced by variables V0, V1, ...
consistently within the law (first occurrence order over the longer side, then the shorter side), the program input
stays X, and operators that occur only on the shorter side stay as constants. Laws with the same skeleton share that
skeleton as their least general generalisation (Plotkin). `learn` keeps skeletons covering at least `min_share` of the
laws; `rewrite` applies one pattern to a program by matching (consistent variable bindings; X matches any subprogram).
Patterns are data (JSON); applying them never runs Python on organism-built code.
"""
import json
from collections import Counter

from .cosmos import IDENT

X = 'X'


def _is_var(s): return isinstance(s, str) and s.startswith('V') and s[1:].isdigit()


def skeleton(lhs, rhs):
    names = {}

    def sk(p, allow_new):
        if p == IDENT: return X
        op = p[0]
        if op not in names:
            if not allow_new: return [op, *(sk(c, allow_new) for c in p[1:])]       # constant: only on the shorter side
            names[op] = f'V{len(names)}'
        return [names[op], *(sk(c, allow_new) for c in p[1:])]
    a = sk(lhs, True); b = sk(rhs, False)
    return a, b


def learn(laws, min_share=0.05):
    c = Counter(json.dumps(skeleton(l, r)) for l, r in laws); n = len(laws)
    return [(json.loads(k)[0], json.loads(k)[1], v) for k, v in c.most_common() if v >= min_share * n]


def _match(pat, p, env):
    if pat == X: env[X] = p; return True
    if p == IDENT or not isinstance(p, list) or len(pat) != len(p): return False
    head = pat[0]
    if _is_var(head):
        if head in env and env[head] != p[0]: return False
        if head not in env and p[0] in env.values(): return False                  # distinct variables, distinct operators
        env[head] = p[0]
    elif head != p[0]: return False
    return all(_match(a, b, env) for a, b in zip(pat[1:], p[1:]))


def _inst(pat, env):
    if pat == X: return env[X]
    head = env[pat[0]] if _is_var(pat[0]) else pat[0]
    return [head, *(_inst(c, env) for c in pat[1:])]


def rewrite(pattern, p):
    lhs, rhs = pattern[0], pattern[1]; env = {}
    return _inst(rhs, env) if _match(lhs, p, env) else None
