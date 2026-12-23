"""EH2-A1: CONSTRUCTING representations by composing elementary structural primitives (design: docs/EVENT_HORIZON.md
"EH2-A", A1 construction space and amendment D). Construction, bounded: the primitives and their inverses are supplied;
complete encoders and decoders are not.

  values        L = list of integers, P = list of [a, b] integer pairs
  step          (primitive, direction, parameters); direction 'f' uses the primitive as an encoding step, 'i' uses its
                inverse as an encoding step (where that is declared)
  candidate     a sequence of 1..4 steps. E applies them; D applies the step inverses in reverse order. No decoder is
                written per candidate. The domain is the conjunction of the steps' explicit predicates.
  parameters    fitted from ACQUISITION values only (inputs and outputs of acquisition tasks) and recorded
  spec          a candidate is plain data [[name, direction, params], ...] and is rebuilt from it (persistence)

Enumeration is breadth-first by depth, primitives in the committed order, forward before inverse, capped by COUNT.
A candidate is dropped (and counted) if it cancels structurally or if its encoding equals a shallower candidate's (or
the identity's) on every acquisition value and every independent draw, including which draws are out of domain.
"""
import time

from exnihilo.cosmos import dump
import eh2_envs as V
import eh2a_lib as L

MAX_DEPTH, CAP = 4, 5000


def is_L(v): return V._ints(v)
def is_P(v): return type(v) is list and all(type(p) is list and len(p) == 2 and type(p[0]) is int and type(p[1]) is int for p in v)   # = old check on plain values (27.1)
def _pos(v, j): return all(p[j] == i for i, p in enumerate(v))


# Each primitive: src/dst types; opts(values) -> parameter options fitted from acquisition values; dom/fwd for the
# forward direction; cod/inv for the inverse; iopts(values) -> options when the INVERSE is used as an encoding step
# (absent = not available in that direction).
def _nz_opts(vals):
    n = {len(v) for v in vals}
    return [{'L': n.pop()}] if len(n) == 1 and all(_pos(v, 0) for v in vals) else []


def _nz_cod(z, p):
    f = [a for a, _ in z]; return is_P(z) and all(b != 0 for _, b in z) and f == sorted(set(f)) and all(0 <= a < p['L'] for a in f)


def _nz_inv(z, p):
    d = dict(map(tuple, z)); return [[i, d.get(i, 0)] for i in range(p['L'])]


def _nz_iopts(vals):
    idx = [a for v in vals for a, _ in v]
    return [{'L': 1 + max(idx)}] if idx and min(idx) >= 0 else []


def _keep(c):
    d = 1 - c

    def opts(vals):
        pairs = [p for v in vals for p in v]
        if not pairs: return []
        if all(_pos(v, d) for v in vals): return [{'mode': 'pos'}]
        k = {p[d] for p in pairs}
        return [{'mode': 'const', 'c': k.pop()}] if len(k) == 1 else []

    def dom(v, p): return is_P(v) and (_pos(v, d) if p['mode'] == 'pos' else all(q[d] == p['c'] for q in v))
    def fwd(v, p): return [q[c] for q in v]

    def inv(z, p):
        out = []
        for i, a in enumerate(z):
            q = [0, 0]; q[c] = a; q[d] = i if p['mode'] == 'pos' else p['c']; out.append(q)
        return out
    # as an encoding step: attach the unit marker 1 (attaching the position is `enum` or swap-of-enum already)
    return {'src': 'P', 'dst': 'L', 'opts': opts, 'dom': dom, 'fwd': fwd, 'cod': lambda z, p: is_L(z), 'inv': inv,
            'iopts': lambda vals: [{'mode': 'const', 'c': 1}]}


def _sort_opts(vals):
    for j in (0, 1):
        if any(vals) and all(_pos(v, j) for v in vals): return [{'idx': j}]
    return []


def _sort_cod(z, p): return is_P(z) and z == sorted(z) and sorted(q[p['idx']] for q in z) == list(range(len(z)))


def _group_cod(z, p):
    return is_P(z) and all(c >= 1 for _, c in z) and all(a[0] != b[0] for a, b in zip(z, z[1:])) and sum(c for _, c in z) <= 400


def _prefix(z, p):
    out, s = [], 0
    for v in z: s += v; out.append(s)
    return out


PRIMS = {
    'enum': {'src': 'L', 'dst': 'P', 'opts': lambda vals: [{}], 'dom': lambda v, p: is_L(v), 'fwd': lambda v, p: [[i, a] for i, a in enumerate(v)],
             'cod': lambda z, p: is_P(z) and _pos(z, 0), 'inv': lambda z, p: [b for _, b in z], 'iopts': lambda vals: [{}]},
    'nz': {'src': 'P', 'dst': 'P', 'opts': _nz_opts, 'dom': lambda v, p: is_P(v) and len(v) == p['L'] and _pos(v, 0),
           'fwd': lambda v, p: [q for q in v if q[1] != 0], 'cod': _nz_cod, 'inv': _nz_inv, 'iopts': _nz_iopts},
    'fst': _keep(0), 'snd': _keep(1),
    'swap': {'src': 'P', 'dst': 'P', 'opts': lambda vals: [{}], 'dom': lambda v, p: is_P(v), 'fwd': lambda v, p: [[b, a] for a, b in v],
             'cod': lambda z, p: is_P(z), 'inv': lambda z, p: [[b, a] for a, b in z]},
    'sortp': {'src': 'P', 'dst': 'P', 'opts': _sort_opts, 'dom': lambda v, p: is_P(v) and _pos(v, p['idx']), 'fwd': lambda v, p: sorted(v),
              'cod': _sort_cod, 'inv': lambda z, p: sorted(z, key=lambda q: q[p['idx']])},
    'divmod': {'src': 'L', 'dst': 'P', 'opts': lambda vals: [{'k': k} for k in range(2, 9)], 'dom': lambda v, p: is_L(v),
               'fwd': lambda v, p: [[a // p['k'], a % p['k']] for a in v], 'cod': lambda z, p: is_P(z) and all(0 <= b < p['k'] for _, b in z),
               'inv': lambda z, p: [a * p['k'] + b for a, b in z],
               'iopts': lambda vals: [{'k': k} for k in range(2, 9) if all(0 <= b < k for v in vals for _, b in v)]},
    'group': {'src': 'L', 'dst': 'P', 'opts': lambda vals: [{}], 'dom': lambda v, p: is_L(v) and len(v) <= 400, 'fwd': lambda v, p: V.runs_E(v),
              'cod': _group_cod, 'inv': lambda z, p: [a for a, c in z for _ in range(c)], 'iopts': lambda vals: [{}]},
    'diff': {'src': 'L', 'dst': 'L', 'opts': lambda vals: [{}], 'dom': lambda v, p: is_L(v) and len(v) >= 1,
             'fwd': lambda v, p: [v[0]] + [b - a for a, b in zip(v, v[1:])], 'cod': lambda z, p: is_L(z) and len(z) >= 1, 'inv': _prefix,
             'iopts': lambda vals: [{}]},
}
ORDER = ('enum', 'nz', 'fst', 'snd', 'swap', 'sortp', 'divmod', 'group', 'diff')


def _ops(step):
    """(src, dst, dom, fwd, cod, inv) of a step as an ENCODING step, whatever its direction."""
    name, d, p = step; P = PRIMS[name]
    if d == 'f': return P['src'], P['dst'], P['dom'], P['fwd'], P['cod'], P['inv']
    return P['dst'], P['src'], P['cod'], P['inv'], P['dom'], P['fwd']


def _typed(v, t): return is_L(v) if t == 'L' else is_P(v)


def encode(spec, x):
    """E(x), or Undecodable if x leaves the explicit domain at any step."""
    for step in spec:
        src, _, dom, fwd, _, _ = _ops(step)
        if not _typed(x, src) or not dom(x, step[2]): raise V.Undecodable
        x = fwd(x, step[2])
    return x


def decode(spec, z):
    for step in reversed(spec):
        _, dst, _, _, cod, inv = _ops(step)
        if not _typed(z, dst) or not cod(z, step[2]): raise V.Undecodable
        z = inv(z, step[2])
    return z


def in_domain(spec, x):
    try: encode(spec, x); return True
    except V.Undecodable: return False


def text(spec):
    return ' then '.join(f"{n}{'^-1' if d == 'i' else ''}{'' if not p else '(' + ','.join(f'{k}={v}' for k, v in sorted(p.items())) + ')'}" for n, d, p in spec)


def rebuild(spec, cid=None):
    """A candidate from its data (the persistence format)."""
    spec = [[n, d, dict(p)] for n, d, p in spec]
    r = L.Rep('built:' + text(spec), lambda x: encode(spec, x), lambda z: decode(spec, z), lambda x: in_domain(spec, x),
              'inputs on which every step condition holds: ' + text(spec), 'constructed', provenance='constructed', ancestry=spec)
    r.cid = cid; return r


def _cancels(prev, step):
    if prev is None: return False
    if prev[0] == step[0] == 'swap': return True
    return prev[0] == step[0] and prev[1] != step[1] and prev[2] == step[2]


def _sig(spec, values, extra):
    out = [dump(v) for v in values]
    for x in extra:
        try: out.append(dump(encode(spec, x)))
        except V.Undecodable: out.append('#')
    return '|'.join(out)


def construct(values, extra=(), max_depth=MAX_DEPTH, cap=CAP):
    """All distinct candidates up to max_depth whose every step accepts every acquisition value.
    values: acquisition values (inputs and outputs). extra: independent draws used only to tell candidates apart.
    Returns (candidates [{spec, depth}], report). `depth` is the EFFECTIVE depth: the first (shallowest) member of an
    equivalence class is kept, later equivalents are dropped."""
    t0 = time.process_time(); rep = {'attempted': 0, 'cancelled': 0, 'no_parameters': 0, 'domain_failures': 0, 'duplicates': 0,
                                     'identity_equivalents': 0, 'cap_hit': False, 'by_depth': {}}
    ident = _sig([], values, extra); seen = {ident}; frontier = [([], list(values))]; out = []
    for depth in range(1, max_depth + 1):
        nxt = []
        for spec, vals in frontier:
            t = 'L' if all(is_L(v) for v in vals) else ('P' if all(is_P(v) for v in vals) else None)
            for name in ORDER:
                for d in ('f', 'i'):
                    P = PRIMS[name]
                    if d == 'i' and 'iopts' not in P: continue
                    if (P['src'] if d == 'f' else P['dst']) != t: continue
                    options = (P['opts'] if d == 'f' else P['iopts'])(vals)
                    if not options: rep['no_parameters'] += 1; continue
                    for p in options:
                        step = [name, d, p]
                        if _cancels(spec[-1] if spec else None, step): rep['cancelled'] += 1; continue
                        if rep['attempted'] >= cap: rep['cap_hit'] = True; break
                        rep['attempted'] += 1; _, _, dom, fwd, _, _ = _ops(step)
                        if not all(dom(v, p) for v in vals): rep['domain_failures'] += 1; continue
                        new = [fwd(v, p) for v in vals]; cand = spec + [step]; s = _sig(cand, new, extra)
                        if s in seen:
                            rep['identity_equivalents' if s == ident else 'duplicates'] += 1; continue
                        seen.add(s); out.append({'spec': cand, 'depth': depth}); nxt.append((cand, new))
        rep['by_depth'][str(depth)] = len(nxt); frontier = nxt
        if rep['cap_hit']: break
    rep['distinct'] = len(out); rep['construction_cpu_seconds'] = round(time.process_time() - t0, 3)
    rep['equivalence'] = 'structural cancellation, then equal encodings on all acquisition values and all independent draws (domain pattern included)'
    return out, rep
