"""NATIVE-3: exnihilo.concept_graph.search (pinned) with its chain checks native.

`search` below is the engine's function copied verbatim (exnihilo/concept_graph.py), except for one block: the chain
checks run as rei_native.ReachResult.chain_scan over the native reach result (rei.native_reach.Found), the same loop
with the same order, cut-off, candidate rule, error classes and per-execute work charges; every other line is the
reference's. When the chains are not a native result, or exactness is not certain (strict mode, kernel meter, no native
kernel), the reference loop runs. Selected for conceptgraph-v1 by rei.native_factorial.NATIVE_KGSEARCH (with NATIVE_REACH).
Tested by native/harness/kgsearch_equiv.py.
"""
import collections

from exnihilo import cosmos, construction
from exnihilo import semantic_memory as SM
from exnihilo import concept_graph as _KG
from exnihilo.concept_graph import _run, beam_chains
from exnihilo.cosmos import dump, size

FALLBACKS = collections.Counter()
CALLS = collections.Counter()


def _native_chains(chains, cases):
    from rei import native_fitscan as NFS, native_exec as nx, native_reach as NR, work
    if not isinstance(chains, NR.Found):
        return None
    path, reason = NFS._path_for(SM.execute, allow_strict=True)
    K = nx.kernel() if reason is None else None
    if reason is None and K is None: reason = 'no kernel for these operators'
    if reason is None:
        try: outs = [(c['input'], dump(c['output'])) for c in cases]
        except Exception: reason = 'output not serializable'
    if reason is not None:
        FALLBACKS[reason] += 1
        return None
    marg, native = path

    def run(used, limit):
        idx, used, stop = chains._res.chain_scan(K, outs, used, limit, marg, native, SM.execute)
        CALLS['chain scan'] += 1
        if stop is not None: raise work.WorkExhausted(stop)
        return idx, used
    return run


def search(g, graph, task, cands, guard_cands=20000, plain_share=0.5, max_checks=3000, compose=True, top_paths=12,
           rng=None, k_macros=8, chains_by='typed', beam_execs=20000):
    """Concept-graph synthesis. Returns (program or None, info). rng: choose macros and cheap operators at random
    (the irrelevant-knowledge control) instead of from the consistent chains. chains_by: 'typed' (reach), 'noqual'
    (reach without the consistency filter or goal score), 'beam' (beam_chains, no graph; its executions are charged
    and it gets the same chain-check allowance afterwards). Run inside the execution context."""
    cases = task['cases']; cand = None
    if chains_by == 'beam':
        chains, used = beam_chains(graph, task, max_execs=beam_execs); limit = used + max_checks
    else:
        chains = _KG.reach(graph, task, guided=(chains_by == 'typed')); used = 0; limit = max_checks  # _KG.reach: patchable
    info = {'chains': len(chains), 'chains_by': chains_by}
    nat = _native_chains(chains, cases)                                  # NATIVE-3: the same loop natively, or None
    if nat is not None:
        idx, used = nat(used, limit)
        if idx is not None: cand = chains[idx]['program']; info.update(via='path', chain=chains[idx]['chain'])
    else:
        for f in chains:
            if used >= limit: break
            ok = True
            for c in cases:
                r, y = _run(f['program'], c['input']); used += 1
                if not r or dump(y) != dump(c['output']): ok = False; break
            if ok and (cand is None or f['size'] < size(cand)): cand = f['program']; info.update(via='path', chain=f['chain'])
    if cand is not None:
        q, gen = SM._plain(task, guard_cands, False); used += gen
        if q is not None and size(q) <= size(cand): cand = q; info = dict(info, via='guard', replaced='path')
        return cand, dict(info, generated=used)
    budget = cands - used; xs = None
    if compose and chains:
        top = chains[:top_paths]
        ids = [cid for f in top for cid in f['chain']]
        if rng is not None:
            pool = sorted(c['id'] for c in graph.live()); ids = [rng.choice(pool) for _ in ids]
        mems, cheap = [], set()
        for cid in ids:
            c = graph.concepts.get(cid)
            if c is None: continue
            if cid.startswith('mem:') and c['in'] == 'list' and c['body'] not in mems and len(mems) < k_macros: mems.append(c['body'])
            if cid.startswith('op:'): cheap.add(cid.split(':')[1])
            elif cid.startswith('mem:'):
                from exnihilo.probe import operators
                cheap |= operators(c['body'])
        from exnihilo.genesis import _inputs
        xs = _inputs(task); e = construction.FactorialEnumerator({'t': {'train': xs, 'probe': xs}}); okm = []
        for b in mems:
            try: e.set_macros(okm + [('list', b, 1)]); okm.append(('list', b, 1))
            except SM.ERR: pass
        e.set_macros(okm)
        if cheap: e.op_cost = {op: (1 if op in cheap else 2) for op in list(cosmos.OPS) + list(cosmos.HIGHER)}
        e.run(0.0); e.arm(task); share = int(budget * (1 - plain_share))
        try: cand = e.slice(cands=max(0, share))
        except MemoryError: cand = None
        used += e.generated; info.update(macros=len(okm), cheap_ops=len(cheap))
        if cand is not None:
            info['via'] = 'compose'
            q, gen = SM._plain(task, guard_cands, False); used += gen
            if q is not None and size(q) <= size(cand): cand = q; info = dict(info, via='guard', replaced='compose')
            return cand, dict(info, generated=used)
    q, gen = SM._plain(task, max(0, cands - used), False); used += gen
    return q, dict(info, via='plain-reserve' if q is not None else None, generated=used)
