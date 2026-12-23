"""Active semantic memory v0 (docs/INVENTION_ENGINE.md section 61; design after Astra, outbox (112)-(114)). Default off.

remember   a verified, content-addressed vocabulary entry of kind executable-concept (program fits >= 2 given cases)
activate   behavioural retrieval: score each remembered executable (and its compositions with one unary list operator
           before or after it) by agreement of its outputs on the task's visible inputs with the visible outputs
search     knowledge-conditioned synthesis: direct application of activated memories, then the enumerator with the
           activated memories as one-hole macros (cost one level); `complete` uses construction.CompleteEnumerator
study_step solve on visible cases and remember the result (provenance acquired); for forks and educational lineages,
           never the canonical lineage
No language model, no embeddings: retrieval is grounded in execution on the task's own examples.
"""
import hashlib
import random

from . import cosmos, schedule
from .cosmos import IDENT, dump, execute, infer, size, substitute
from .lineage import Mind

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
KINDS = ('executable-concept', 'taught-program')
UNARY = ('reverse', 'sort', 'unique', 'adjacent', 'flatten', 'delta', 'd_tail', 'd_init')


def _run(p, x):
    try: return True, execute(p, x, {})
    except ERR: return False, None


def remember(g, program, cases, provenance='acquired', source='study'):
    """Store a verified executable; returns its entry id or None. Must run in the consuming execution context."""
    if program is None or len(cases) < 2: return None
    kinds = {cosmos.kind(c['input']) for c in cases}
    if len(kinds) != 1: return None
    ik = next(iter(kinds))
    try: ok_kind = infer(program, ik, {})
    except ERR: return None
    for c in cases:
        ok, out = _run(program, c['input'])
        if not ok or dump(out) != dump(c['output']): return None
    eid = 'sem_' + hashlib.sha256(dump([ik, program]).encode()).hexdigest()[:16]
    m = Mind(g)
    if eid in m.r['vocabulary']: return eid
    m.add_entry(eid, 'executable-concept', {'program': program, 'input_kind': ik, 'output_kind': ok_kind, 'examples': len(cases), 'size': size(program)},
                provenance, 'development', {'source': source})
    return eid


def memories(g):
    voc = (g.state.get('rei') or {}).get('vocabulary') or {}
    return [(k, v['payload']['program']) for k, v in sorted(voc.items()) if v.get('kind') in KINDS and v.get('status') != 'archived' and v.get('payload', {}).get('program')]


def similarity(a, b):
    if dump(a) == dump(b): return 1.0
    if cosmos.kind(a) != cosmos.kind(b): return 0.0
    if isinstance(a, list):
        n = max(len(a), len(b), 1)
        return 0.35 * (1 - abs(len(a) - len(b)) / n) + 0.65 * sum(dump(x) == dump(y) for x, y in zip(a, b)) / n
    return 0.1


def variants(p):
    yield p, 'as is'
    for u in UNARY:
        yield substitute(p, [u, list(IDENT)]), f'after {u}'
        yield [u, p], f'then {u}'


def activate(g, task, limit=8, max_entries=256, rng=None, selective=False):
    """Top `limit` memories by behavioural similarity on the visible cases: [{'id','program','best','how','score'}].
    rng: a random.Random -> `limit` random memories instead (the irrelevant-knowledge control).
    selective (section 62): score = 0.8 x similarity + 0.2 x usefulness, and activation counts are recorded."""
    cases = task['cases'][:8]; mems = memories(g)[:max_entries]
    if rng is not None:
        pick = rng.sample(mems, min(limit, len(mems)))
        return [{'id': k, 'program': p, 'best': p, 'how': 'random', 'score': 0.0, 'executions': 0} for k, p in pick]
    ranked, execs = [], 0
    for k, p in mems:
        best = (0.0, p, 'as is')
        for q, how in variants(p):
            sc = 0.0
            for c in cases:
                ok, out = _run(q, c['input']); execs += 1
                if not ok: sc = -1; break
                sc += similarity(out, c['output'])
            if sc >= 0 and sc / len(cases) > best[0]: best = (sc / len(cases), q, how)
        u = usefulness(g, k) if selective else 0.0
        ranked.append({'id': k, 'program': p, 'best': best[1], 'how': best[2], 'similarity': round(best[0], 4),
                       'score': round((0.8 * best[0] + 0.2 * u) if selective else best[0], 4)})
    ranked.sort(key=lambda d: (-d['score'], size(d['program']), d['id']))
    out = ranked[:limit]
    clock = _tick(g)
    for d in out:
        d['executions'] = execs
        if selective: _usage(g, d['id'])['activated'] += 1
    return out


def fits(p, cases):
    for c in cases:
        ok, out = _run(p, c['input'])
        if not ok or dump(out) != dump(c['output']): return False
    return True


def clock():
    """The clock the enumerator's slices read: metered work under a work budget (reading it is free), else the real clock."""
    return schedule.time.perf_counter()


def _plain(task, cands, complete, seconds=None):
    from . import construction
    from .genesis import _inputs
    xs = _inputs(task); e = (construction.CompleteEnumerator if complete else construction.FactorialEnumerator)({'t': {'train': xs, 'probe': xs}})
    e.run(0.0); e.arm(task)
    try: p = e.slice(seconds=seconds, cands=None if cands is None else max(0, cands))
    except MemoryError: p = None
    return p, e.generated


def search(g, task, cands, activated, complete=False, guard_cands=0, plain_share=None):
    """Knowledge-conditioned synthesis. Returns (program or None, info). Run inside the execution context.
    Unguarded (default, sections 61/62): the first activated memory that fits is returned; else the enumerator with the
    activated memories as macros spends the rest of the budget.
    Guarded (section 65): every fitting recall competes and the smallest is kept; a plain search of `guard_cands` then
    runs, and a fitting program no larger than the memory-derived one wins (for recall and composition alike);
    memory-conditioned search may use at most `plain_share` of the remaining budget, the rest goes to plain search."""
    from . import construction
    from .genesis import _inputs
    used = activated[0]['executions'] if activated else 0
    recalls = [d for d in activated if fits(d['best'], task['cases'])]
    if recalls and not guard_cands:
        d = recalls[0]; return d['best'], {'via': 'recall', 'memory': d['id'], 'how': d['how'], 'generated': used}
    cand, info = None, {}
    if recalls:
        d = min(recalls, key=lambda d: (size(d['best']), d['id'])); cand = d['best']; info = {'via': 'recall', 'memory': d['id'], 'how': d['how']}
    else:
        budget = cands - used - guard_cands
        share = budget if plain_share is None else int(budget * (1 - plain_share))
        xs = _inputs(task); cls = construction.CompleteEnumerator if complete else construction.FactorialEnumerator
        e = cls({'t': {'train': xs, 'probe': xs}}); ok = []
        for d in activated:
            try: e.set_macros(ok + [('list', d['program'], 1)]); ok.append(('list', d['program'], 1))
            except ERR: pass
        e.set_macros(ok); e.run(0.0); e.arm(task)
        try: cand = e.slice(cands=max(0, share))
        except MemoryError: cand = None
        used += e.generated; info = {'via': 'compose' if cand is not None else None, 'macros': len(ok)}
        if cand is None and plain_share is not None:                          # the preserved plain budget
            q, gen = _plain(task, max(0, cands - used), complete); used += gen
            if q is not None: info = {'via': 'plain-reserve'}; cand = q
            if not guard_cands: return cand, dict(info, generated=used)
    if cand is not None and guard_cands and info.get('via') in ('recall', 'compose'):
        q, gen = _plain(task, guard_cands, complete); used += gen
        if q is not None and size(q) <= size(cand): info = {'via': 'guard', 'replaced': info.get('via')}; cand = q
    elif cand is None and guard_cands and not info:
        pass
    return cand, dict(info, generated=used)


def search_share(task, seconds, until, activated, guard_share=0.5, guard_cands=20000):
    """macfac-v1's guarded search held to its share (PEER-METER): `seconds` is the share, `until` its end on clock().
    Direct recall always completes. A recalled or composed program is kept, and the guard (at most guard_share of the share,
    at most guard_cands candidates, never past the share) can only replace it by one no larger. Without a recall, the
    memory-conditioned search gets the share minus that reserve, and the plain search whatever is left."""
    from . import construction
    from .genesis import _inputs
    used = activated[0]['executions'] if activated else 0; reserve = guard_share * seconds
    recalls = [d for d in activated if fits(d['best'], task['cases'])]
    cand, info = None, {}
    if recalls:
        d = min(recalls, key=lambda d: (size(d['best']), d['id'])); cand = d['best']; info = {'via': 'recall', 'memory': d['id'], 'how': d['how']}
    else:
        xs = _inputs(task); e = construction.FactorialEnumerator({'t': {'train': xs, 'probe': xs}}); ok = []
        for d in activated:
            try: e.set_macros(ok + [('list', d['program'], 1)]); ok.append(('list', d['program'], 1))
            except ERR: pass
        e.set_macros(ok); e.run(0.0); e.arm(task); left = until - reserve - clock()
        if left > 0:
            try: cand = e.slice(seconds=left)
            except MemoryError: cand = None
        used += e.generated; info = {'via': 'compose' if cand is not None else None, 'macros': len(ok), 'composed': e.generated}
    left = until - clock()
    if left > 0:
        q, gen = _plain(task, None if cand is None else guard_cands, False, left if cand is None else min(left, reserve)); used += gen
        if q is not None and cand is None: cand = q; info = dict(info, via='plain-reserve')
        elif q is not None and size(q) <= size(cand): cand = q; info = {'via': 'guard', 'replaced': info['via']}
    return cand, dict(info, generated=used)


def study_step(g, task, cands, limit=8, complete=False, rng=None):
    """Activate, search, and remember a found program (acquired). For forks only."""
    act = activate(g, task, limit=limit, rng=rng)
    p, info = search(g, task, cands, act, complete=complete)
    info['remembered'] = remember(g, p, task['cases'], 'acquired', 'study') if p is not None else None
    info['activated'] = [(d['id'], d['score'], d['how']) for d in act]
    return p, info


# ---- selective memory (section 62) --------------------------------------------------------------------------------
def _usage(g, eid):
    e = g.state['rei']['vocabulary'][eid]
    return e.setdefault('usage', {'activated': 0, 'used': 0, 'last_used': None})


def _tick(g):
    r = g.state['rei']; r['semantic_clock'] = r.get('semantic_clock', 0) + 1; return r['semantic_clock']


def usefulness(g, eid):
    u = g.state['rei']['vocabulary'][eid].get('usage') or {'activated': 0, 'used': 0}
    return (u['used'] + 1) / (u['activated'] + 2)


def credit(g, program, activated, info):
    """Mark activated memories that contributed: recalled directly, or their program occurs inside the solution."""
    if program is None: return []
    sol = dump(program); hit = []
    for d in activated:
        if (info.get('via') == 'recall' and info.get('memory') == d['id']) or dump(d['program']) in sol:
            u = _usage(g, d['id']); u['used'] += 1; u['last_used'] = g.state['rei'].get('semantic_clock', 0); hit.append(d['id'])
    return hit


def consolidate_memory(g, cap=200):
    """Keep at most `cap` executable memories active; taught entries are protected; the rest are ranked by usefulness,
    then recency, then smaller size, and those beyond the cap are archived (never deleted)."""
    m = Mind(g); voc = m.r['vocabulary']
    live = [k for k, v in voc.items() if v.get('kind') in KINDS and v.get('status') != 'archived']
    if len(live) <= cap: return []
    free = [k for k in live if voc[k].get('provenance') != 'taught']
    keep_taught = len(live) - len(free)
    order = sorted(free, key=lambda k: (-usefulness(g, k), -((voc[k].get('usage') or {}).get('last_used') or 0), size(voc[k]['payload']['program']), k))
    drop = order[max(0, cap - keep_taught):]
    for k in drop: m.set_status(k, 'archived', 'selective retention (62): below the active cap by usefulness')
    return drop


def study(g, task, cands, limit=8, complete=False, cap=200, selective=True):
    """study_step with selective memory: activate (usefulness-aware), search, remember, credit, consolidate."""
    act = activate(g, task, limit=limit, selective=selective)
    p, info = search(g, task, cands, act, complete=complete)
    info['remembered'] = remember(g, p, task['cases'], 'acquired', 'study') if p is not None else None
    info['credited'] = credit(g, p, act, info) if selective else []
    info['archived'] = consolidate_memory(g, cap) if (selective and cap) else []
    info['activated'] = [(d['id'], d['score'], d['how']) for d in act]
    return p, info
