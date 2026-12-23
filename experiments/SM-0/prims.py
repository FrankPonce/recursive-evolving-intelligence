"""SM-0 PROTOTYPE of the one primitive the proposal argues planning needs (docs/research/sm-0-proposal.md section 3.3).
Used ONLY by the expressibility check (refs.py) to measure reference-program sizes for multi-step planning tasks. It is
NOT installed in REI's solver, not in the headroom screen, and not a language change; adopting it would be a separate,
preregistered decision with its own native port and gates.

  e_bfs  [op, body, list]   list = [start, target, n_actions]; body([s, a]) -> next state (a number)
                            returns the shortest action list from start to target, lexicographically smallest among the
                            shortest (breadth-first, actions 0..n_actions-1 in increasing order); [] if start == target.
                            Refused (ValueError) if the target is not reached within MAX_LEN actions or MAX_STATES
                            distinct states. Every body call runs through the kernel's evaluator, so it is charged to the
                            enclosing execution's fuel (256 node visits) like any higher-order body.
"""
import contextlib
from collections import deque

from exnihilo import cosmos

MAX_LEN, MAX_STATES, MAX_ACTIONS = 8, 64, 9


def _num(v):
    if type(v) is not int or abs(v) > 1e12:
        raise ValueError('bfs: integer state required')
    return v


def _bfs(f, x):
    if not (isinstance(x, list) and len(x) == 3 and all(type(v) is int for v in x)):
        raise ValueError('bfs: [start, target, n_actions] required')
    s, t, n = x
    if not 1 <= n <= MAX_ACTIONS:
        raise ValueError('bfs: action count')
    if s == t:
        return []
    parent, q = {s: None}, deque([(s, 0)])
    while q:
        u, d = q.popleft()
        if d >= MAX_LEN:
            continue
        for a in range(n):
            v = _num(f([u, a]))
            if v in parent:
                continue
            parent[v] = (u, a)
            if len(parent) > MAX_STATES:
                raise ValueError('bfs: state bound')
            if v == t:
                path = []
                while parent[v] is not None:
                    u2, a2 = parent[v]; path.append(a2); v = u2
                return path[::-1]
            q.append((v, d + 1))
    raise ValueError('bfs: target not reached')


HIGHER = {'e_bfs': ('list', 'number', ('list',), 'list', _bfs)}


@contextlib.contextmanager
def installed():
    added = []
    for name, spec in HIGHER.items():
        if name in cosmos.OPS or name in cosmos.HIGHER:
            raise ValueError('name taken')
        cosmos.HIGHER[name] = spec; added.append(name)
    try:
        yield
    finally:
        for n in added:
            cosmos.HIGHER.pop(n, None)
