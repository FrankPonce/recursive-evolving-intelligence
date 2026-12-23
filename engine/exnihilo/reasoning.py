"""One reasoning interface for experiments and for REI (docs/INVENTION_ENGINE.md section 40, on explore/invention-engine).

A peer is a taught, versioned reasoning mechanism with one call, run(genesis, task, seconds) -> Attempt. The interface
itself checks every returned program against the visible cases in the peer's own execution context (a peer's claim
is not trusted), records costs (wall, CPU, optional peak memory) and the peer's partial-progress record when it has one.
`solve` runs peers in a plan's order and time shares, passes unused time on, and stops at the first program that fits.

Peers wrap existing mechanisms without changing them:
  scheduled-v1  Genesis's scheduled forward and backward search (what REI and the EH2 runners use)
  typed-v1      row operators (S1) + corrected contracts (S2-v2) + strict-v1, forward search with traces (34.4)
  scheduled-typed-v1  the scheduled plan with the typed forward enumerator feeding the witnesses' backward search (41)
  scheduled-lib-v1  scheduled-v1 that also uses what REI knows (section 60): her library entries as one-hole macros, her
                 learned operator costs, and the folds she was taught; scheduled-v1 itself never loads them
  semantic-v1    active semantic memory v0 (section 61): recall REI's remembered executables by behaviour on the
                 task's examples, apply directly, else compose them as building blocks
  contextual-v1  forward search ordered by REI's newest non-archived recognition prior (contextual grammar, 52, 56) under
                 strict-v1; uniform forward search when REI holds no prior
  probe-v1       just-in-time learning from partial solutions within the task (docs/SEMANTIC_COGNITION.md 4.1), half the
                 budget kept for ordinary forward search
  macfac-v1      semantic-v1 with MAC/FAC two-stage retrieval (4.2) and M3's guard and preserved plain budget
  conceptgraph-v1  typed computational knowledge graph over REI's operators and memories (4.3): reachability, chain
                 checks, guided composition, then ordinary forward search
  decompose-v1   goal-directed decomposition with dynamic body synthesis (69.9, exnihilo/decompose.py): scheduled-best's
                 typed forward enumerator for a share of the budget, then map/filter/aggregate goals split into element
                 specifications solved by bottom-up body search over the task's own element values
"""
import contextlib
import os
import time
import tracemalloc

from . import cosmos, folds, guidance, strict, traces, typed
from .cosmos import dump, execute
from .genesis import _ctx

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)


def _context(peer, g):
    stack = contextlib.ExitStack(); stack.enter_context(_ctx(g.state['substrate']))
    if peer in ('typed-v1', 'scheduled-typed-v1'): stack.enter_context(typed.installed()); stack.enter_context(strict.installed('strict-v1'))
    if peer == 'contextual-v1': stack.enter_context(strict.installed('strict-v1'))
    if peer in ('scheduled-lib-v1', 'semantic-v1') and 'e_scan0' not in cosmos.HIGHER: stack.enter_context(folds.installed())
    if peer == 'semantic-v1': stack.enter_context(strict.installed('strict-v1'))
    if peer in ('scheduled-best-v1', 'decompose-v1', 'decompose-v1c', 'decompose-v2', 'decompose-v2-nd'):
        from . import numeric
        if 'e_scan0' not in cosmos.HIGHER: stack.enter_context(folds.installed())
        stack.enter_context(numeric.installed()); stack.enter_context(typed.installed()); stack.enter_context(strict.installed('strict-v1'))
    if peer in SEMANTIC_COGNITION:
        from . import numeric
        if 'e_scan0' not in cosmos.HIGHER: stack.enter_context(folds.installed())
        stack.enter_context(numeric.installed()); stack.enter_context(typed.installed()); stack.enter_context(strict.installed('strict-v1'))
    return stack


def executor(peer, g, program):
    """A callable that runs `program` with the operators the peer found it with."""
    def fn(x):
        with _context(peer, g): return execute(program, x, {})
    return fn


def fits(peer, g, program, cases):
    if program is None: return False
    with _context(peer, g):
        try: return all(dump(execute(program, c['input'], {})) == dump(c['output']) for c in cases)
        except ERR: return False


def _scheduled(g, task, seconds):
    p = g.reason({'cases': task['cases']}, seconds=seconds, policy='scheduled', plan='P20-50-30', selector='sel1gi')
    lr = getattr(g, 'last_reasoning', {}) or {}
    return p, None, {'generated': lr.get('generated'), 'levels_done': lr.get('levels_done'), 'how': lr.get('how')}


def _typed(g, task, seconds):
    p, e = typed.search_typed(g, task, seconds=seconds, prune=True, s2='v2')
    a = traces.attempt(p, e)
    return p, {k: v for k, v in a.items() if k not in ('pair',)}, {'generated': e.generated, 'levels_done': e.done}


def _scheduled_typed(g, task, seconds):
    """Genesis's scheduled plan (forward, backward with the active witnesses, protected forward continuation) with the
    TypedEnumerator as the forward search (section 41). A copy of Genesis._reason_scheduled's loop; Genesis unchanged."""
    from . import schedule
    from .genesis import _inputs
    with _ctx(g.state['substrate']), typed.installed(), strict.installed('strict-v1'):
        typed.S2_VERSION[0] = 'v2'
        xs = _inputs(task); e = typed.TypedEnumerator({'t': {'train': xs, 'probe': xs}}); e.prune = True
        e.run(0.0); e.pools = {**e.pools, **typed.row_pools()}; e.run(0.0); e.arm(task); info = {}

        def fwd(sec): return e.slice(seconds=sec)

        def bwd(sec):
            if not g.witness_ids('active'): return None
            p, i = g._backward(task, e, time.perf_counter() + sec, None, 'sel1gi'); info.update(i); return p
        p, mode, log = schedule.run_schedule(schedule.SCHEDULES['P20-50-30'], seconds, fwd, bwd)
    how = None if p is None else ('backward' if mode == 'B' else ('forward' if log[-1]['phase'] == 0 else 'forward-resumed'))
    a = traces.attempt(p, e)
    return p, {k: v for k, v in a.items() if k not in ('pair',)}, {'generated': e.generated, 'levels_done': e.done, 'how': how}



def _scheduled_best(g, task, seconds):
    """scheduled-best-v1 (section 68): scheduled-typed-v1's loop (typed forward enumerator with row pools, backward search
    with REI's active witnesses, protected forward continuation, strict-v1) with folds and numeric installed and REI's
    library as one-hole macros. A copy; scheduled-typed-v1 and Genesis are unchanged."""
    from . import numeric, schedule
    from .genesis import _inputs
    with contextlib.ExitStack() as st:
        if 'e_scan0' not in cosmos.HIGHER: st.enter_context(folds.installed())
        if 'd_div' not in cosmos.OPS: st.enter_context(numeric.installed())
        st.enter_context(_ctx(g.state['substrate'])); st.enter_context(typed.installed()); st.enter_context(strict.installed('strict-v1'))
        typed.S2_VERSION[0] = 'v2'
        xs = _inputs(task); e = typed.TypedEnumerator({'t': {'train': xs, 'probe': xs}}); e.prune = True
        ok = []
        for m in g._macros():
            try: e.set_macros(ok + [m]); ok.append(m)
            except Exception: pass
        e.set_macros(ok)
        e.run(0.0); e.pools = {**e.pools, **typed.row_pools()}; e.run(0.0); e.arm(task); info = {'macros': len(ok)}

        def fwd(sec): return e.slice(seconds=sec)

        def bwd(sec):
            if not g.witness_ids('active'): return None
            p, i = g._backward(task, e, time.perf_counter() + sec, None, 'sel1gi'); info.update(i); return p
        p, mode, log = schedule.run_schedule(schedule.SCHEDULES['P20-50-30'], seconds, fwd, bwd)
    how = None if p is None else ('backward' if mode == 'B' else ('forward' if log[-1]['phase'] == 0 else 'forward-resumed'))
    a = traces.attempt(p, e)
    return p, {k: v for k, v in a.items() if k not in ('pair',)}, dict(info, generated=e.generated, levels_done=e.done, how=how)


FORWARD_SHARE = 0.3


def _decompose(g, task, seconds, complete_partitions=False):
    """complete_partitions (decompose-v1c, 71.1): the forward enumerator also builds the argument partitions the pinned
    generator omits (exnihilo/complete.py); nothing else changes."""
    from . import complete, decompose, numeric
    from .genesis import _inputs
    t0 = time.perf_counter()
    with contextlib.ExitStack() as st:
        if 'e_scan0' not in cosmos.HIGHER: st.enter_context(folds.installed())
        if 'd_div' not in cosmos.OPS: st.enter_context(numeric.installed())
        st.enter_context(_ctx(g.state['substrate'])); st.enter_context(typed.installed()); st.enter_context(strict.installed('strict-v1'))
        typed.S2_VERSION[0] = 'v2'
        xs = _inputs(task); e = (complete.CompleteTypedEnumerator if complete_partitions else typed.TypedEnumerator)({'t': {'train': xs, 'probe': xs}}); e.prune = True
        e.run(0.0); e.pools = {**e.pools, **typed.row_pools()}; e.run(0.0); e.arm(task)
        p = e.slice(seconds=seconds * FORWARD_SHARE); info = {'generated': e.generated, 'levels_done': e.done}
        if p is not None: return p, None, dict(info, how='forward')
        p, stats = decompose.synthesize(task, e, t0 + seconds)
        return p, None, dict(info, how='decompose' if p is not None else None, **stats)


def _decompose2(g, task, seconds, deliberate=True):
    """decompose-v2 (70.2): v1's typed forward share, then exnihilo/decompose2.synthesize (conditional bodies, stateful
    goals, recursive subgoals, competition; COGITO v0 ordering when deliberate)."""
    from . import decompose2, numeric
    from .genesis import _inputs
    t0 = time.perf_counter()
    with contextlib.ExitStack() as st:
        if 'e_scan0' not in cosmos.HIGHER: st.enter_context(folds.installed())
        if 'd_div' not in cosmos.OPS: st.enter_context(numeric.installed())
        st.enter_context(_ctx(g.state['substrate'])); st.enter_context(typed.installed()); st.enter_context(strict.installed('strict-v1'))
        typed.S2_VERSION[0] = 'v2'
        xs = _inputs(task); e = typed.TypedEnumerator({'t': {'train': xs, 'probe': xs}}); e.prune = True
        e.run(0.0); e.pools = {**e.pools, **typed.row_pools()}; e.run(0.0); e.arm(task)
        p = e.slice(seconds=seconds * FORWARD_SHARE); info = {'generated': e.generated, 'levels_done': e.done}
        if p is not None: return p, None, dict(info, how='forward')
        p, stats = decompose2.synthesize(task, e, t0 + seconds, deliberate=deliberate, probes=probes(task))
        return p, None, dict(info, how='decompose2' if p is not None else None, **stats)


def recognition_prior(g):
    """REI's newest non-archived vocabulary entry of kind recognition-prior, or None (section 56)."""
    voc = (g.state.get('rei') or {}).get('vocabulary') or {}
    live = [(v.get('created', 0), k) for k, v in voc.items() if v.get('kind') == 'recognition-prior' and v.get('status') != 'archived']
    return (max(live)[1], voc[max(live)[1]]) if live else (None, None)


def _contextual(g, task, seconds):
    from .genesis import _inputs
    name, entry = recognition_prior(g)
    adj = {(op, slot, root): a for op, slot, root, a in (entry['payload']['adj'] if entry else [])}
    with _ctx(g.state['substrate']), strict.installed('strict-v1'):
        xs = _inputs(task); e = guidance.ContextualEnumerator({'t': {'train': xs, 'probe': xs}})
        e.adj = adj; e.unused = guidance.ADJ_TIERS[2] if adj else 0
        e.run(0.0); e.arm(task); p = e.slice(seconds=seconds)
    return p, None, {'generated': e.generated, 'levels_done': e.done, 'prior': name}


def _scheduled_lib(g, task, seconds):
    """Genesis._reason_scheduled's loop (a copy; Genesis unchanged) with REI's library macros, operator costs and folds."""
    from . import schedule
    from .genesis import _inputs
    with contextlib.ExitStack() as st:
        if 'e_scan0' not in cosmos.HIGHER: st.enter_context(folds.installed())
        st.enter_context(_ctx(g.state['substrate']))
        xs = _inputs(task); e = schedule.ResumableEnumerator({'t': {'train': xs, 'probe': xs}})
        ok = []
        for m in g._macros():
            try: e.set_macros(ok + [m]); ok.append(m)
            except Exception: pass                                              # a macro ill-typed on a list input is skipped
        e.set_macros(ok); e.op_cost = dict(g.state.get('op_cost') or {})
        e.run(0.0); e.arm(task); info = {}

        def fwd(sec): return e.slice(seconds=sec)

        def bwd(sec):
            if not g.witness_ids('active'): return None
            p, i = g._backward(task, e, time.perf_counter() + sec, None, 'sel1gi'); info.update(i); return p
        p, mode, log = schedule.run_schedule(schedule.SCHEDULES['P20-50-30'], seconds, fwd, bwd)
    how = None if p is None else ('backward' if mode == 'B' else ('forward' if log[-1]['phase'] == 0 else 'forward-resumed'))
    return p, None, {'generated': e.generated, 'levels_done': e.done, 'how': how, 'macros': len(ok)}


def _semantic(g, task, seconds):
    """Active semantic memory v0 (section 61): behavioural recall of REI's remembered executables, then synthesis with
    them as building blocks. The budget is converted to candidates at 12,000 per second (49)."""
    from . import semantic_memory as SM
    with _context('semantic-v1', g):
        act = SM.activate(g, task)
        p, info = SM.search(g, task, int(max(0.0, seconds) * 12000), act)
    info['activated'] = [(d['id'], d['score'], d['how']) for d in act]
    return p, None, info


SEMANTIC_COGNITION = ('probe-v1', 'macfac-v1', 'conceptgraph-v1')
CANDS_PER_SECOND = 12000          # the conversion semantic-v1 uses (49)
# PEER-METER (experiments/PEER-METER/PLAN.md), off in the engine; REI's default arm is set per solve by rei/defaults.py. 'A': macfac-v1 and conceptgraph-v1 stop at their share on the
# solve's own clock (metered work under a work budget), and macfac-v1's guard takes at most half of its share instead of a
# fixed 20,000 candidates. 'B': A, and the concept graph is reused between solves while the memories are unchanged, uncharged.
# 'C': A, and the plan drops conceptgraph-v1 (rei/defaults.py, read when a schedule is installed: set it before importing REI).
PEER_SHARE = [{'0': ''}.get(os.environ.get('REI_PEER_SHARE', ''), os.environ.get('REI_PEER_SHARE', ''))]      # '0' = off, also over REI's default


def _peer_share():
    if PEER_SHARE[0] not in ('', 'A', 'B', 'C'): raise ValueError(f'REI_PEER_SHARE={PEER_SHARE[0]!r} (expected A, B, C or empty)')
    return PEER_SHARE[0]


def _probe(g, task, seconds):
    """probe-v1 (docs/SEMANTIC_COGNITION.md 4.1): Probe's First Cheapest learning inside the task; plain reserve kept."""
    from . import probe
    with _context('probe-v1', g):
        p, info = probe.search(task, int(max(0.0, seconds) * CANDS_PER_SECOND))
    return p, None, info


def _macfac(g, task, seconds):
    """macfac-v1 (4.2): MAC/FAC retrieval over REI's executable memories, then semantic memory's guarded search."""
    from . import macfac, semantic_memory as SM
    share = _peer_share(); t0 = SM.clock()
    with _context('macfac-v1', g):
        enc = macfac.encode(g); act = macfac.activate(g, task)
        if share: p, info = SM.search_share(task, max(0.0, seconds), t0 + max(0.0, seconds), act)
        else: p, info = SM.search(g, task, int(max(0.0, seconds) * CANDS_PER_SECOND), act, guard_cands=20000, plain_share=0.5)
    info['activated'] = [(d['id'], d['score'], d['how']) for d in act]; info['storage_execs'] = enc
    return p, None, info


def _conceptgraph(g, task, seconds):
    """conceptgraph-v1 (4.3): the typed concept graph built from REI's operators and memories, consumed by composition."""
    from . import concept_graph as KG
    if _peer_share(): return _conceptgraph_share(g, task, seconds)
    with _context('conceptgraph-v1', g):
        graph = KG.Graph(); graph.add_base_ops(); graph.add_memories(g)
        p, info = KG.search(g, graph, task, int(max(0.0, seconds) * CANDS_PER_SECOND))
    info['storage_execs'] = graph.spent
    return p, None, info


def _conceptgraph_share(g, task, seconds):
    from . import concept_graph as KG, semantic_memory as SM
    until = SM.clock() + max(0.0, seconds)
    with _context('conceptgraph-v1', g):
        if _peer_share() == 'B': graph = KG.SHARED[0](g)
        else:
            graph = KG.Graph(until=until)
            try: graph.add_base_ops(); graph.add_memories(g)
            except KG.ShareSpent: return None, None, {'via': None, 'share_spent': 'graph', 'generated': 0, 'storage_execs': graph.spent}
        p, info = KG.search_share(graph, task, until)
    info['storage_execs'] = graph.spent
    return p, None, info


PEERS = {'scheduled-v1': _scheduled, 'scheduled-lib-v1': _scheduled_lib, 'semantic-v1': _semantic, 'typed-v1': _typed, 'scheduled-typed-v1': _scheduled_typed, 'contextual-v1': _contextual,
         'probe-v1': _probe, 'macfac-v1': _macfac, 'conceptgraph-v1': _conceptgraph, 'scheduled-best-v1': _scheduled_best,
         'decompose-v1': _decompose, 'decompose-v1c': lambda g, t, s: _decompose(g, t, s, complete_partitions=True), 'decompose-v2': _decompose2, 'decompose-v2-nd': lambda g, t, s: _decompose2(g, t, s, deliberate=False)}


def run(peer, g, task, seconds, measure_memory=False):
    if peer not in PEERS: raise ValueError(f'unknown peer {peer}')
    t0 = time.perf_counter(); c0 = time.process_time()
    if measure_memory: tracemalloc.start()
    try: p, partial, info = PEERS[peer](g, task, max(0.0, seconds))
    except MemoryError: p, partial, info = None, None, {'exhausted': 'memory'}
    peak = None
    if measure_memory: peak = round(tracemalloc.get_traced_memory()[1] / 1e6, 1); tracemalloc.stop()
    ok = fits(peer, g, p, task['cases'])
    return {'peer': peer, 'provenance': 'taught', 'program': p if ok else None, 'claimed': p is not None, 'fits_visible': ok,
            'partial': partial, 'info': info, 'cost': {'wall': round(time.perf_counter() - t0, 3), 'cpu': round(time.process_time() - c0, 3), 'peak_mb': peak}}


def probes(task):
    """20 probe inputs derived from the visible inputs only (reversed, rotated, last element dropped)."""
    out = []
    for c in task['cases']:
        x = c['input']
        if isinstance(x, list) and x: out += [x[::-1], x[1:] + x[:1], x[:-1]]
    seen, uniq = set(), []
    for x in out:
        k = dump(x)
        if k not in seen: seen.add(k); uniq.append(x)
    return uniq[:20]


def _how(a): return (a['info'] or {}).get('how') or 'forward'


def solve(g, task, seconds, plan=(('scheduled-v1', 1.0),), measure_memory=False, mode='first'):
    """mode='first': stop at the first program that fits (as before). mode='compete' (section 42): run every peer in its
    share, keep every fitting program, return the simplest (fewest nodes; ties forward before backward, then plan
    order) and whether the kept explanations disagree on probe inputs derived from the visible inputs."""
    if mode == 'compete': return _compete(g, task, seconds, plan, measure_memory)
    return _first(g, task, seconds, plan, measure_memory)


def _compete(g, task, seconds, plan, measure_memory):
    from .cosmos import size
    t0 = time.perf_counter(); attempts = []; carry = 0.0
    for i, (peer, share) in enumerate(plan):
        left = seconds - (time.perf_counter() - t0)
        if left <= 0: break
        cap = left if i == len(plan) - 1 else min(left, share * seconds + carry)
        a = run(peer, g, task, cap, measure_memory); attempts.append(a); carry = max(0.0, cap - a['cost']['wall'])
    fit = [a for a in attempts if a['fits_visible']]
    if not fit: return {'program': None, 'peer': None, 'executor': None, 'attempts': attempts, 'kept': 0, 'disagree': None}
    rank = {p: i for i, (p, _) in enumerate(plan)}
    best = min(fit, key=lambda a: (size(a['program']), _how(a) == 'backward', rank[a['peer']]))
    dis = None
    if len(fit) > 1:
        outs = []
        for a in fit:
            f = executor(a['peer'], g, a['program']); o = []
            for x in probes(task):
                try: o.append(dump(f(x)))
                except ERR: o.append('error')
            outs.append(o)
        dis = any(o != outs[0] for o in outs[1:])
    return {'program': best['program'], 'peer': best['peer'], 'executor': executor(best['peer'], g, best['program']), 'attempts': attempts,
            'kept': len(fit), 'disagree': dis}


# rei.scheduler: seconds the last peer leaves to installed specialists (explicit reallocation from the tail; 0 = none)
TAIL_RESERVE = [lambda left=None: 0.0]


def _first(g, task, seconds, plan, measure_memory):
    t0 = time.perf_counter(); attempts = []; carry = 0.0
    for i, (peer, share) in enumerate(plan):
        left = seconds - (time.perf_counter() - t0)
        if left <= 0: break
        cap = left if i == len(plan) - 1 else min(left, share * seconds + carry)
        if i == len(plan) - 1:
            r = TAIL_RESERVE[0](left)
            if r:
                cap = left - r
                if cap <= 0: break
        a = run(peer, g, task, cap, measure_memory); attempts.append(a); carry = max(0.0, cap - a['cost']['wall'])
        if a['fits_visible']:
            return {'program': a['program'], 'peer': peer, 'executor': executor(peer, g, a['program']), 'attempts': attempts}
    return {'program': None, 'peer': None, 'executor': None, 'attempts': attempts}
