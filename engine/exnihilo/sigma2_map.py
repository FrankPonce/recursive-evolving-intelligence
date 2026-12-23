"""Persistent keyed maps for Σ2 (docs/INVENTION_ENGINE.md 72.8): an AVL tree with path copying.

An update copies only the O(log n) nodes on one root-to-leaf path and shares the rest, so a map is immutable to the
program while updates stay logarithmic (Astra: copying a whole dictionary per insertion would bring back quadratic
cost). Keys are numbers or tuples/lists of numbers (lexicographic order). Each node caches its count and its logical
size (keys + values, expanded), so Σ2's bounds apply without traversals. Operations return the number of nodes they
visited, which the interpreter charges as fuel.
"""


class Node:
    __slots__ = ('k', 'v', 'l', 'r', 'h', 'n', 'lsize')

    def __init__(self, k, v, l, r, lsize_kv):
        self.k, self.v, self.l, self.r = k, v, l, r
        self.h = 1 + max(_h(l), _h(r)); self.n = 1 + _n(l) + _n(r)
        self.lsize = lsize_kv + _ls(l) + _ls(r)


def _h(t): return t.h if t else 0
def _n(t): return t.n if t else 0
def _ls(t): return t.lsize if t else 0


class PMap:
    """Immutable map value. `root` is shared structurally between versions."""
    __slots__ = ('root',)
    def __init__(self, root=None): self.root = root
    def __len__(self): return _n(self.root)
    def logical_size(self): return 1 + _ls(self.root)


def key_of(k):
    """Total order on keys: numbers, and tuples/lists of numbers compared lexicographically (numbers before tuples)."""
    if type(k) in (int, float): return (0, k)
    if isinstance(k, (list, tuple)) and all(type(u) in (int, float) for u in k): return (1, tuple(k))
    raise TypeError('map keys must be numbers or tuples of numbers')


def _rot_r(t, size):
    l = t.l; nt = Node(t.k, t.v, l.r, t.r, size(t.k, t.v)); return Node(l.k, l.v, l.l, nt, size(l.k, l.v))


def _rot_l(t, size):
    r = t.r; nt = Node(t.k, t.v, t.l, r.l, size(t.k, t.v)); return Node(r.k, r.v, nt, r.r, size(r.k, r.v))


def _balance(t, size):
    b = _h(t.l) - _h(t.r)
    if b > 1:
        if _h(t.l.l) < _h(t.l.r): t = Node(t.k, t.v, _rot_l(t.l, size), t.r, size(t.k, t.v))
        return _rot_r(t, size)
    if b < -1:
        if _h(t.r.r) < _h(t.r.l): t = Node(t.k, t.v, t.l, _rot_r(t.r, size), size(t.k, t.v))
        return _rot_l(t, size)
    return t


def put(m, k, v, size):
    """(new map, nodes visited). `size(k, v)` gives the logical size of one entry."""
    kk = key_of(k); steps = [0]

    def go(t):
        steps[0] += 1
        if t is None: return Node(k, v, None, None, size(k, v))
        c = key_of(t.k)
        if kk == c: return Node(k, v, t.l, t.r, size(k, v))
        if kk < c: return _balance(Node(t.k, t.v, go(t.l), t.r, size(t.k, t.v)), size)
        return _balance(Node(t.k, t.v, t.l, go(t.r), size(t.k, t.v)), size)
    return PMap(go(m.root)), steps[0]


def get(m, k):
    """(found, value, nodes visited)."""
    kk = key_of(k); t = m.root; steps = 0
    while t is not None:
        steps += 1; c = key_of(t.k)
        if kk == c: return True, t.v, steps
        t = t.l if kk < c else t.r
    return False, None, steps


def items(m):
    out, stack, t = [], [], m.root
    while stack or t is not None:
        while t is not None: stack.append(t); t = t.l
        t = stack.pop(); out.append((t.k, t.v)); t = t.r
    return out
