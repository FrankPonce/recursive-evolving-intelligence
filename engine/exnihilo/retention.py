"""Replaceable retention rules: which constructed candidates to promote to moves (docs/INVENTION_ENGINE.md 22.15 to 23.4).

Taught mechanisms, not acquired ones. Offered to EDEN as an option on Astra's recommendation of 2026-12-05 after the
64-world replication (22.23); the first fresh-world test (22.21) failed its margin. Nothing in the engine calls this
module; callers choose a version explicitly and should record it with every decision.

A candidate is a dict with
  'program': a list of steps (any JSON-serialisable items; a stone is a contiguous run of steps),
  'gain':    {target_name: description-length gain the program achieved on that target, as constructed}.
`kept` is the list of programs already promoted; they are never returned again (the ladder's `diverse` does the same).
Every rule returns the programs to promote, at most `capacity`.

Versions
  shortest-v0     shortest programs first, then larger summed positive gain (the hand rule; the rollback).
  set-greedy-v1   take the first 30 under shortest-v0; add, `capacity` times, the one that most raises V, where V(S)
                  sums over targets the largest gain among candidates whose program is a concatenation of members of
                  S and of kept programs (what the set has been seen to achieve together).
"""
import json

VERSIONS = ('shortest-v0', 'set-greedy-v1')
SHORT_LIST = 30


def _key(p): return json.dumps(p, sort_keys=True)


def _total(c): return sum(max(0, g) for g in c['gain'].values())


def _shortest(cands):
    pool = {}
    for c in cands:
        if len(c['program']) < 2: continue
        k = _key(c['program']); p = pool.setdefault(k, {'program': c['program'], 'gain': 0})
        p['gain'] += _total(c)
    return sorted(pool.values(), key=lambda p: (len(p['program']), -p['gain'], _key(p['program'])))


def _entries(cands, piece, lens, cap):
    """Per target: {frozenset of short-list indices: best gain} over candidates that are concatenations of pieces."""
    out = {}
    for c in cands:
        s = c['program']
        ways = {0: {frozenset()}}
        for pos in range(len(s)):
            for ln in lens:
                if pos not in ways or pos + ln > len(s): continue
                i = piece.get(_key(s[pos:pos + ln]))
                if i is None: continue
                for fs in ways[pos]:
                    nf = fs if i < 0 else fs | {i}
                    if len(nf) <= cap: ways.setdefault(pos + ln, set()).add(nf)
        for t, g in c['gain'].items():
            if g <= 0: continue
            e = out.setdefault(t, {})
            for fs in ways.get(len(s), ()):
                if g > e.get(fs, 0): e[fs] = g
    return list(out.values())


def select(cands, kept=(), capacity=3, version='set-greedy-v1'):
    if version not in VERSIONS: raise ValueError(f'unknown retention version {version}; known: {VERSIONS}')
    have = {_key(k) for k in kept}
    order = [p['program'] for p in _shortest(cands) if _key(p['program']) not in have]       # never re-promote a kept program
    if version == 'shortest-v0': return order[:capacity]
    SL = order[:SHORT_LIST]; piece = {_key(s): i for i, s in enumerate(SL)}
    for st in kept: piece.setdefault(_key(st), -1)
    lens = sorted({len(json.loads(k)) for k in piece}); ent = _entries(cands, piece, lens, capacity)
    V = lambda S: sum(max([g for fs, g in e.items() if fs <= S] + [0]) for e in ent)
    S = frozenset()
    for _ in range(capacity):
        rest = [i for i in range(len(SL)) if i not in S]
        if not rest: break
        S = S | {max(rest, key=lambda i: (V(S | {i}), -i))}
    return [SL[i] for i in sorted(S)]
