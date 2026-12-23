"""Planning over LEARNED transition programs (SM planning track; docs/research/sm-plan-design.md). Default OFF.

Astra's development order (2026-12-20): learn observable transition functions (SM1); predict states after action
sequences; infer missing intermediate states (SM2); then, here:
  4. build the state-transition graph of a learned transition program, where feasible (bounded);
  5. find action sequences that reach a target: bounded breadth-first search over the learned program (`e_bfs`);
  6. verify every plan by forward execution of the learned program.
There is no standalone puzzle solver. The transition programs come only from what REI has acquired (`Rei.solutions`, its
library), so planning is tied to persistent acquisition. A plan is an ordinary REI program, e_bfs(body, d_snoc(input,
A)), verified on the visible cases like any other program, and learned like any other.

Representation: state ids, actions and traces are flat integer lists (the shared sequence representation). The one
adapter point is `_as_state`/`_as_action`; when LANG-STR's rei/seqtypes.py lands, they become its state and action
types, with no separate type system here.

`e_bfs` [op, body, list]: list = [start, target, n_actions]; body([s, a]) -> next state. It returns the shortest action
list from start to target, lexicographically smallest among the shortest (breadth-first, actions in increasing
order), or [] if start == target. It refuses (ValueError) beyond MAX_LEN actions or MAX_STATES states. Body calls run
through the kernel's evaluator, so every call is charged as visits (work mode) and to the enclosing execution's fuel.
Installed only inside `installed()` (an `installed()` layer like language v2; Python only; the native kernel falls back
to Python on unknown operators).

Body addressing: a scan body from e_scan2(pair(body, 0), input) reads [s0, s1, x] with d_head = s0 (the state) and
d_last = x (the action). e_bfs calls its body on [s, a], so d_head = s and d_last = a. A learned scan body that reads only
d_head and d_last is therefore a transition program for e_bfs VERBATIM.
"""
from __future__ import annotations

import contextlib
from collections import deque

from exnihilo import cosmos
from exnihilo.cosmos import dump

MAX_LEN, MAX_STATES, MAX_ACTIONS = 8, 64, 9
X = ['input']


def _as_state(v):
    if type(v) is not int or abs(v) > 1e12:
        raise ValueError('state: integer required')
    return v


def _as_action(v):
    if type(v) is not int or not 0 <= v < MAX_ACTIONS:
        raise ValueError('action: small non-negative integer required')
    return v


# ---- the operator ----------------------------------------------------------------------------------------------------
def _bfs(f, x):
    if not (isinstance(x, list) and len(x) == 3 and all(type(v) is int for v in x)):
        raise ValueError('bfs: [start, target, n_actions] required')
    s, t, n = _as_state(x[0]), _as_state(x[1]), x[2]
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
            v = _as_state(f([u, a]))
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


# ---- learned transition programs ---------------------------------------------------------------------------------------
_READS = {dump(['d_head', X]), dump(['d_last', X])}


def _reads_ok(t):
    """Only d_head / d_last of the body input (state, action), digit constants (d_kN(input)) and number operators."""
    if t == X:
        return False                                  # a bare body input (the whole [s0, s1, x]) has no e_bfs meaning
    if not isinstance(t, list) or not t or not isinstance(t[0], str):
        return False
    if dump(t) in _READS:
        return True
    if t[0].startswith('d_k') and t[0][3:].isdigit() and len(t) == 2 and t[1] == X:
        return True
    if t[0] in cosmos.HIGHER or t[0] in ('d_nth', 'd_tail', 'd_init', 'reverse', 'sum', 'length'):
        return False
    return all(_reads_ok(c) for c in t[1:]) and len(t) > 1


def _translated(p):
    """EXACT translations of running-state programs REI commonly finds into transition bodies (state = the output):
         d_scan(input)                          = e_scan2(pair(add(s, x), 0), input)          running sum
         h_map(d_mod(input, k), d_scan(input))  = e_scan2(pair(d_mod(add(s, x), k), 0), input) running sum mod k,
       since (a + b) mod k = ((a mod k) + b) mod k for integers and k > 0 (no other rule; nothing heuristic)."""
    S, A = ['d_head', X], ['d_last', X]
    if p == ['d_scan', X]:
        return ['add', S, A]
    if (isinstance(p, list) and len(p) == 3 and p[0] == 'h_map' and p[2] == ['d_scan', X] and isinstance(p[1], list)
            and len(p[1]) == 3 and p[1][0] == 'd_mod' and p[1][1] == X and _reads_ok(p[1][2]) and _const(p[1][2])):
        return ['d_mod', ['add', S, A], p[1][2]]
    return None


def _const(t):
    """A digit-built constant (no state or action read)."""
    if t[0].startswith('d_k') and t[0][3:].isdigit():
        return True
    return t[0] in ('add', 'subtract', 'd_mul') and all(isinstance(c, list) and _const(c) for c in t[1:])


def transition_bodies(programs, limit=16):
    """Transition bodies found in acquired programs (most recent first, deduplicated): every subtree
    e_scan2(pair(body, d_k0(input)), ...) whose body reads only the state and the action, and the exact translations of
    `_translated`."""
    out, seen = [], set()

    def walk(p):
        if not isinstance(p, list) or not p or not isinstance(p[0], str):
            return
        tb = _translated(p)
        if tb is not None:                            # a translated running-state program is one machine: do not also
            if dump(tb) not in seen:                  # offer its inner parts (e.g. the d_scan inside a mod-k counter)
                seen.add(dump(tb)); out.append(tb)
            return
        if (p[0] == 'e_scan2' and len(p) == 3 and isinstance(p[1], list) and len(p[1]) == 3 and p[1][0] == 'pair'
                and p[1][2] == ['d_k0', X] and _reads_ok(p[1][1])):
            k = dump(p[1][1])
            if k not in seen:
                seen.add(k); out.append(p[1][1])
        for c in p[1:]:
            walk(c)
    for p in reversed(list(programs)):
        walk(p)
        if len(out) >= limit:
            break
    return out[:limit]


def transition_graph(body, n_actions, starts=(0,), max_states=MAX_STATES):
    """Step 4: the state-transition graph {s: [next state for a in 0..n-1]} reachable from `starts` under a learned body,
    by executing it (rei.deduce.execute: charged in work mode), or None if it is not a finite integer machine within the
    bounds."""
    from rei import deduce
    graph, q = {}, deque(starts)
    while q:
        s = q.popleft()
        if s in graph:
            continue
        row = []
        for a in range(n_actions):
            try:
                v = deduce.execute(body, [s, a], {})
            except deduce.ERR:
                return None
            if type(v) is not int:
                return None
            row.append(v)
            if v not in graph:
                q.append(v)
        graph[s] = row
        if len(graph) > max_states:
            return None
    return graph


def plan_on_graph(graph, s, t):
    """Step 5 on a built graph: the canonical plan (the same order as e_bfs), or None."""
    if s == t:
        return []
    if s not in graph:
        return None
    parent, q = {s: None}, deque([(s, 0)])
    while q:
        u, d = q.popleft()
        if d >= MAX_LEN or u not in graph:
            continue
        for a, v in enumerate(graph[u]):
            if v in parent:
                continue
            parent[v] = (u, a)
            if v == t:
                path = []
                while parent[v] is not None:
                    u2, a2 = parent[v]; path.append(a2); v = u2
                return path[::-1]
            q.append((v, d + 1))
    return None


def verify_plan(body, start, target, plan):
    """Step 6: forward execution of the learned program along the plan (charged); True iff it ends in the target."""
    from rei import deduce
    s = start
    try:
        for a in plan:
            s = deduce.execute(body, [s, _as_action(a)], {})
    except (deduce.ERR + (ValueError,)):
        return False
    return s == target


def plan_program(body, n_actions):
    from rei.deduce import K
    return ['e_bfs', body, ['d_snoc', X, K(n_actions)]]
