"""SM-0 development machine families (docs/research/sm-0-proposal.md section 4). Development material only.

A machine is a deterministic finite automaton with output, written as plain data so that it can be stored in a family's
source file and checked by a validator that never needs Python reference code:

    {'family': str, 'params': {...}, 'Q': int, 'A': int,
     'delta': [[next state for action a in 0..A-1] for state s in 0..Q-1],   start state is always 0
     'lam': [observation for state s] or None}                                Moore output (hidden-state tasks)

States are integers 0..Q-1, actions integers 0..A-1. Arithmetic families keep their natural labels (a counter's value
is its state); random machines are relabeled canonically (breadth-first order of discovery from state 0, actions in
increasing order), so a label carries no information beyond the machine's own structure.

Families (development; each is a parameterized generator, seeded):
  parity      Q=2, A=2: s' = (s + x) mod 2
  symparity   Q=2, A=3: s' = (s + [x == j]) mod 2                         (parity of one symbol's count)
  modk        Q=k, A:   s' = (s + x) mod k                                 (actions are increments)
  reset       Q=k, A=3: s' = 0 if x == 2 else (s + x) mod k                (0 no-op, 1 increment, 2 reset)
  satreset    Q=k, A=3: s' = 0 if x == 2 else min(s + x, k - 1)            (saturating counter with reset)
  track       Q=k, A=3: s' = clamp(s + x - 1, 0, k - 1)                    (0 left, 1 stay, 2 right; walls)
  lock        Q=L+1:    s' = L if s == L; s + 1 if x == code[s]; else 0    (combination lock; L absorbing)
  random      Q, A:     uniformly random table, strongly connected, minimal under its Moore output
"""
from __future__ import annotations

import random
from collections import deque


def machine(family, params, delta, lam=None):
    return {'family': family, 'params': params, 'Q': len(delta), 'A': len(delta[0]), 'delta': delta, 'lam': lam}


# ---- families ---------------------------------------------------------------------------------------------------------
def parity():
    return machine('parity', {}, [[0, 1], [1, 0]], None)


def symparity(j):
    return machine('symparity', {'j': j}, [[(s + (x == j)) % 2 for x in range(3)] for s in range(2)], None)


def modk(k, A):
    return machine('modk', {'k': k, 'A': A}, [[(s + x) % k for x in range(A)] for s in range(k)],
                   [int(s == 0) for s in range(k)])


def reset(k):
    return machine('reset', {'k': k}, [[0 if x == 2 else (s + x) % k for x in range(3)] for s in range(k)],
                   [int(s == k - 1) for s in range(k)])


def satreset(k):
    return machine('satreset', {'k': k}, [[0 if x == 2 else min(s + x, k - 1) for x in range(3)] for s in range(k)],
                   [int(s == k - 1) for s in range(k)])


def track(k):
    return machine('track', {'k': k}, [[max(0, min(k - 1, s + x - 1)) for x in range(3)] for s in range(k)],
                   [int(s == k - 1) for s in range(k)])


def lock(code, A):
    L = len(code)
    delta = [[L if s == L else (s + 1 if x == code[s] else 0) for x in range(A)] for s in range(L + 1)]
    return machine('lock', {'code': list(code), 'A': A}, delta, [int(s == L) for s in range(L + 1)])


def random_machine(Q, A, seed, tries=10000):
    """A uniformly random table conditioned on: strongly connected (no absorbing sink makes the task trivial), a
    two-valued Moore output, and minimal under that output (no two states with identical future observations). Relabeled canonically."""
    rng = random.Random(seed)
    for _ in range(tries):
        delta = [[rng.randrange(Q) for _ in range(A)] for _ in range(Q)]
        lam = [rng.randrange(2) for _ in range(Q)]
        if len(set(lam)) < 2 or any(len(reachable(delta, s0)) < Q for s0 in range(Q)):
            continue                                  # strongly connected: every state reachable from every state
        m = canonical(machine('random', {'Q': Q, 'A': A, 'seed': seed}, delta, lam))
        if minimal_size(m) == Q:
            return m
    raise RuntimeError('no machine found')


# ---- structure --------------------------------------------------------------------------------------------------------
def step(m, s, a):
    return m['delta'][s][a]


def run(m, actions, s=0):
    out = []
    for a in actions:
        s = m['delta'][s][a]; out.append(s)
    return out


def reachable(delta, s0=0):
    seen, q = {s0}, deque([s0])
    while q:
        s = q.popleft()
        for t in delta[s]:
            if t not in seen:
                seen.add(t); q.append(t)
    return seen


def canonical(m):
    """Relabel states in breadth-first discovery order from state 0 (actions in increasing order)."""
    order, seen, q = [0], {0}, deque([0])
    while q:
        s = q.popleft()
        for t in m['delta'][s]:
            if t not in seen:
                seen.add(t); order.append(t); q.append(t)
    new = {old: i for i, old in enumerate(order)}
    delta = [[new[m['delta'][old][a]] for a in range(m['A'])] for old in order]
    lam = None if m['lam'] is None else [m['lam'][old] for old in order]
    return dict(m, delta=delta, lam=lam, Q=len(order))


def minimal_size(m):
    """Number of states after Moore minimization (partition refinement on the output)."""
    lam = m['lam'] if m['lam'] is not None else list(range(m['Q']))
    block = {s: lam[s] for s in range(m['Q'])}
    while True:
        sig = {s: (block[s],) + tuple(block[m['delta'][s][a]] for a in range(m['A'])) for s in range(m['Q'])}
        ids = {v: i for i, v in enumerate(sorted(set(sig.values())))}
        nb = {s: ids[sig[s]] for s in range(m['Q'])}
        if len(set(nb.values())) == len(set(block.values())):
            return len(set(nb.values()))
        block = nb


def plan(m, s, t, max_len=8):
    """Canonical plan: the shortest action list from s to t, lexicographically smallest among the shortest (breadth-first
    search expanding actions in increasing order). None if t is not reachable within max_len."""
    if s == t:
        return []
    parent, q = {s: None}, deque([s])
    while q:
        u = q.popleft()
        for a in range(m['A']):
            v = m['delta'][u][a]
            if v in parent:
                continue
            parent[v] = (u, a)
            if v == t:
                path = []
                while parent[v] is not None:
                    u2, a2 = parent[v]; path.append(a2); v = u2
                path.reverse()
                return path if len(path) <= max_len else None
            q.append(v)
    return None


def inverse_action(m, s, t):
    """Smallest action taking s to t in one step (None if none)."""
    for a in range(m['A']):
        if m['delta'][s][a] == t:
            return a
    return None


# ---- the development set ----------------------------------------------------------------------------------------------
def dev_machines():
    """The development machines, by family (fixed seeds; SM-0 dev screen). Confirmatory families are authored blind
    elsewhere and never generated by this module."""
    rng = random.Random(20261220)
    code3a = [rng.randrange(2) for _ in range(3)]
    code3b = [rng.randrange(3) for _ in range(3)]
    return [
        ('D1', parity()),
        ('D1', symparity(2)),
        ('D2', modk(3, 2)),
        ('D2', modk(5, 3)),
        ('D3', reset(3)),
        ('D3', reset(5)),
        ('D3', satreset(4)),
        ('D4', track(6)),
        ('D5', lock(code3a, 2)),
        ('D5', lock(code3b, 3)),
        ('D6', random_machine(3, 2, 11)),
        ('D6', random_machine(3, 3, 12)),
        ('D6', random_machine(4, 2, 13)),
    ]
