"""PEER-METER arm B: conceptgraph-v1's graph reused between solves while the memories are unchanged (reasoning.PEER_SHARE).

The graph is a pure function of the operators it executes, the value limits and REI's memories, never of the task. shared(g)
returns it from a process-level cache keyed by exactly these. As every process-level cache (AGENTS.md, accounting v6) it is
uncharged on EVERY use, the first one included, so a fresh process and a warm one spend the same budget. That is an
accounting change, named by accounting_label(): 'v8+graph0'. The strict diagnostics of a build are dropped for the same reason.
"""
from __future__ import annotations

from rei import engine as _engine  # noqa: F401  (engine/ on sys.path)
from exnihilo import concept_graph as KG, cosmos, reasoning, semantic_memory as SM, strict
from exnihilo.cosmos import IDENT, dump
from rei import work

KEEP = 4                                       # graphs kept (least recently used first out)
_GRAPHS = {}                                   # key -> Graph (never changed after its build: search only reads it)
STATS = {'built': 0, 'reused': 0}


def _key(g):
    voc = g.state['rei']['vocabulary']
    work._fid(abs)                             # initializes the strict wrapper codes that _dep_key looks through
    ops = tuple((op, tuple(sig[0]), sig[1], work._dep_key([op, list(IDENT)])) for op, sig in sorted(cosmos.OPS.items()) if len(sig[0]) == 1)
    mems = tuple((k, (voc[k]['payload'] or {}).get('input_kind', 'list'), dump(p), work._dep_key(p)) for k, p in SM.memories(g)[:256])
    limits = (cosmos.MAX_ITEMS, cosmos.MAX_VALUE_BYTES, cosmos.MAX_TEXT, cosmos.MAX_KEY, cosmos.FUEL, bool(cosmos.PRECHECK), cosmos.ELEM_CHARGE)
    return limits, tuple(strict._ACTIVE), ops, mems


def _get(g):
    counts, detail = dict(strict.COUNTS), dict(strict.DETAIL)
    try:
        key = _key(g); graph = _GRAPHS.pop(key, None)
        STATS['built' if graph is None else 'reused'] += 1
        if graph is None:
            graph = KG.Graph(); graph.add_base_ops(); graph.add_memories(g)
        _GRAPHS[key] = graph
        while len(_GRAPHS) > KEEP: del _GRAPHS[next(iter(_GRAPHS))]
        return graph
    finally:
        for live, was in ((strict.COUNTS, counts), (strict.DETAIL, detail)): live.clear(); live.update(was)


def shared(g):
    m = work.active()
    return _get(g) if m is None else work._excluded(m, 'graph_cache.shared', _get, (g,), {})


def accounting_label(rei=None):
    """The accounting a solve of this REI runs under (None: a default Rei(), i.e. REI_PROFILE or lifelong)."""
    from rei import defaults
    return work.ACCOUNTING_VERSION + ('+graph0' if defaults.peer_share(rei) == 'B' else '')


KG.SHARED[0] = shared
