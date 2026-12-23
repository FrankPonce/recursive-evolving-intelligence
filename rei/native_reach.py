"""NATIVE-3 port 3: exnihilo.concept_graph.reach natively (rei_native.concept_reach).

reach is a pure function of the graph's concepts and the task's start and goal types (no execution, no work charges,
no clock reads), so the native version must return the identical list: the same chains, programs, sizes and scores in
the same order. start_of / goal_of (which read the task's values) stay in Python. Selected for the conceptgraph-v1
peer by rei.native_factorial.NATIVE_REACH (default off); tested by native/harness/reach_equiv.py.
"""
from __future__ import annotations

import collections.abc

from rei import native_enum  # noqa: F401  (puts rei_native on sys.path)
from exnihilo import concept_graph as KG, cosmos
import rei_native

PY_REACH = KG.reach


def reach(graph, task, depth=3, per_state=3, guided=True):
    s, gl = KG.start_of(task), KG.goal_of(task)
    if s is None or gl is None:
        return []
    concepts = sorted(graph.live(), key=lambda c: (c['size'], c['id']))
    cs = [(c['id'], c['body'], c['in'], c['out'], sorted(c['requires']), sorted(c['ensures']), sorted(c['preserves']),
           sorted(c['relations']), c['size']) for c in concepts]
    out = rei_native.concept_reach(cs, (s[0], sorted(s[1]), sorted(s[2])), (gl[0], sorted(gl[1]), sorted(gl[2])),
                                   sorted(cosmos.HIGHER), depth=depth, per_state=per_state, guided=guided)
    return Found(out)


class Found(collections.abc.Sequence):
    """reach's list, read from the native result in chunks of 256 on demand (same items, same order)."""
    CHUNK = 256

    def __init__(self, res):
        self._res, self._n, self._got = res, len(res), []

    def __len__(self):
        return self._n

    def _fill(self, upto):
        while len(self._got) < min(upto, self._n):
            self._got.extend({'program': q, 'chain': ch, 'size': sz, 'score': sc}
                             for q, ch, sz, sc in self._res.items(len(self._got), self.CHUNK))

    def __getitem__(self, i):
        if isinstance(i, slice):
            return [self[j] for j in range(*i.indices(self._n))]
        if i < 0: i += self._n
        if not 0 <= i < self._n: raise IndexError(i)
        self._fill(i + 1)
        return self._got[i]

    def __iter__(self):
        for i in range(self._n):
            self._fill(i + 1)
            yield self._got[i]
