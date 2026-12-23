"""A small typed computational knowledge graph (docs/SEMANTIC_COGNITION.md section 4.3). Default off.

Executable concepts (REI's unary operators and her remembered executables) are typed transitions between abstract
types, each with qualifiers learned by executing the concept on a battery of inputs (REI's own experience; nothing is
hand-labelled):
  requires   input properties needed for the concept to be defined ({} / nonempty / len2)
  ensures    output properties that held on every defined battery output (sorted, unique, all even, ...)
  preserves  input properties carried to the output whenever the input had them
  relations  relations between the concept's input and output (same length, shorter, elements drawn from the input,
             permutation, an element of the input, ...)
  evidence   the number of battery inputs behind the statement
This is a hyper-relational statement (main triple: in-type, concept, out-type; qualifiers as key-value pairs), after
Hogan et al. (Knowledge Graphs, 2021) and StarQE's qualified edges; the qualifiers are what makes a concept applicable.

Consumption by composition, after Hoogle+ (Guo et al., POPL 2020): a task's visible inputs give a start type and its
visible outputs a goal type; breadth-first reachability over the abstract types finds chains of concepts whose
guaranteed properties and relations are consistent with the goal. Chains are then checked by execution on the visible
cases (spurious chains are discarded, TYGAR's refinement step reduced to a filter). Two paths into search:
  1. a fitting chain is a candidate solution, held to semantic_memory's guard (a plain search finds a no-larger one);
  2. otherwise the concepts on the best consistent chains become one-hole macros (memories) and cheap operators
     (level tier 1, the rest tier 2) for a guided enumeration on a share of the budget; the rest is plain search.
Every execution (chain checks) and every candidate counts against the task budget; the graph's battery executions are
a storage-time cost reported separately.
"""
import random

from . import cosmos, construction
from . import semantic_memory as SM
from .cosmos import IDENT, dump, size, substitute

BATTERY_SEED = 9201
LIST_PROPS = ('empty', 'nonempty', 'len2', 'singleton', 'sorted', 'desc', 'unique', 'all_even', 'lt10')
NUM_PROPS = ('zero', 'nonneg', 'lt10', 'even')
START_RELS = frozenset({'len_eq', 'len_le', 'len_ge', 'el_sub', 'msub', 'perm'})


def battery(seed=BATTERY_SEED):
    """Varied integer lists: random, sorted, descending, distinct, even-only, small-valued, and the edge cases."""
    rng = random.Random(seed); xs = [[], [4], [7, 7], [0, 1]]
    for _ in range(10):
        x = [rng.randint(0, 19) for _ in range(rng.randint(2, 8))]
        xs += [x, sorted(x), sorted(x, reverse=True), sorted(set(x)), [2 * (v // 2) for v in x], [v % 10 for v in x]]
    out, seen = [], set()
    for x in xs:
        if dump(x) not in seen: seen.add(dump(x)); out.append(x)
    return out


def props(v):
    k = cosmos.kind(v)
    if k == 'list':
        nums = all(isinstance(a, (int, float)) and not isinstance(a, bool) for a in v)
        p = {'empty'} if not v else {'nonempty'}
        if len(v) >= 2: p.add('len2')
        if len(v) == 1: p.add('singleton')
        if nums:
            if all(a <= b for a, b in zip(v, v[1:])): p.add('sorted')
            if all(a >= b for a, b in zip(v, v[1:])): p.add('desc')
            if all(a % 2 == 0 for a in v): p.add('all_even')
            if all(a < 10 for a in v): p.add('lt10')
        if len({dump(a) for a in v}) == len(v): p.add('unique')
        return k, frozenset(p)
    if k == 'number':
        p = set()
        if v == 0: p.add('zero')
        if v >= 0: p.add('nonneg')
        if v < 10: p.add('lt10')
        if v == int(v) and int(v) % 2 == 0: p.add('even')
        return k, frozenset(p)
    return k, frozenset()


def relations(x, y):
    r = set()
    if isinstance(x, list) and isinstance(y, list):
        if len(y) == len(x): r.add('len_eq')
        if len(y) <= len(x): r.add('len_le')
        if len(y) >= len(x): r.add('len_ge')
        cx, cy = {}, {}
        for a in x: cx[dump(a)] = cx.get(dump(a), 0) + 1
        for a in y: cy[dump(a)] = cy.get(dump(a), 0) + 1
        if set(cy) <= set(cx): r.add('el_sub')
        if all(cy[k] <= cx.get(k, 0) for k in cy): r.add('msub')
        if cx == cy: r.add('perm')
    elif isinstance(x, list) and cosmos.kind(y) == 'number':
        if any(dump(a) == dump(y) for a in x): r.add('elem')
        if 0 <= y <= len(x): r.add('le_len')
    return frozenset(r)


def _compose_rel(prev, step, out_kind):
    """Relations of a chain to the original input after one more step (prev: list -> list so far)."""
    if out_kind == 'list':
        r = set()
        for a in ('len_eq', 'perm', 'msub', 'el_sub'):
            if a in prev and a in step: r.add(a)
        if ('len_le' in prev or 'len_eq' in prev) and ('len_le' in step or 'len_eq' in step): r.add('len_le')
        if ('len_ge' in prev or 'len_eq' in prev) and ('len_ge' in step or 'len_eq' in step): r.add('len_ge')
        if 'perm' in r: r |= {'msub', 'el_sub', 'len_eq'}
        return frozenset(r)
    r = set()
    if 'elem' in step and ('el_sub' in prev or 'msub' in prev): r.add('elem')
    if 'le_len' in step and 'len_eq' in prev: r.add('le_len')
    return frozenset(r)


def _run(p, x):
    ok, out = SM._run(p, x)
    if ok and isinstance(out, dict) and out.get('__undefined__'): return False, None
    return ok, out


def learn_concept(cid, body, in_kind, xs):
    """Qualified statement for a one-hole program `body` (IDENT marks the hole), learned by execution on `xs`."""
    defined, fails = [], []
    for x in xs:
        if cosmos.kind(x) != in_kind: continue
        ok, y = _run(body, x)
        (defined if ok else fails).append((x, y))
    if len(defined) < 3: return None
    out_kinds = {cosmos.kind(y) for _, y in defined}
    if len(out_kinds) != 1: return None
    ok_kind = next(iter(out_kinds)); req = frozenset()
    if fails:
        for cand in (frozenset({'nonempty'}), frozenset({'len2'})):
            if all(not (cand <= props(x)[1]) for x, _ in fails): req = cand; break
        else: req = frozenset({'partial'})
    outs = [props(y)[1] for _, y in defined]
    ens = frozenset.intersection(*outs) if outs else frozenset()
    pres = set()
    if ok_kind == in_kind:
        for p in LIST_PROPS if in_kind == 'list' else NUM_PROPS:
            with_p = [(props(x)[1], props(y)[1]) for x, y in defined if p in props(x)[1]]
            if len(with_p) >= 2 and all(p in py for _, py in with_p): pres.add(p)
    rel = frozenset.intersection(*[relations(x, y) for x, y in defined]) if in_kind == 'list' else frozenset()
    return {'id': cid, 'body': body, 'in': in_kind, 'out': ok_kind, 'requires': req, 'ensures': ens, 'preserves': frozenset(pres) - ens,
            'relations': rel, 'evidence': len(defined), 'size': size(body)}


class ShareSpent(Exception):
    """The peer's share ended while its graph was being built (PEER-METER)."""


SHARED = [None]       # rei.graph_cache: g -> the graph of the operators and g's memories, reused between solves (PEER-METER arm B)


class Graph:
    def __init__(self, until=None):
        self.until = until                                          # end of the share on semantic_memory.clock(); None = no limit
        self.concepts = {}; self.spent = 0; self.xs = battery()
        self.xs_num = sorted({v for x in self.xs for v in x} | {0, 1})

    def add(self, cid, body, in_kind):
        if cid in self.concepts: return
        if self.until is not None and SM.clock() >= self.until: raise ShareSpent()
        xs = self.xs if in_kind == 'list' else self.xs_num
        self.spent += len(xs); c = learn_concept(cid, body, in_kind, xs)
        self.concepts[cid] = c

    def add_base_ops(self):
        for op, (ins, o, _) in sorted(cosmos.OPS.items()):
            if len(ins) != 1 or op.startswith('d_k'): continue
            for k in ('list', 'number'):
                if ins[0] in ('*', k): self.add(f'op:{op}:{k}', [op, list(IDENT)], k)

    def add_memories(self, g, max_entries=256):
        for k, p in SM.memories(g)[:max_entries]:
            ik = (g.state['rei']['vocabulary'][k]['payload'] or {}).get('input_kind', 'list')
            self.add(f'mem:{k}', p, ik)

    def live(self): return [c for c in self.concepts.values() if c is not None]

    def statements(self):
        """The graph as hyper-relational statements (for inspection and the doc)."""
        return [{'subject': c['in'], 'predicate': c['id'], 'object': c['out'],
                 'qualifiers': {'requires': sorted(c['requires']), 'ensures': sorted(c['ensures']), 'preserves': sorted(c['preserves']),
                                'relations': sorted(c['relations']), 'evidence': c['evidence']}} for c in self.live()]


def goal_of(task):
    cs = task['cases']; ks = {cosmos.kind(c['output']) for c in cs}
    if len(ks) != 1: return None
    gp = frozenset.intersection(*[props(c['output'])[1] for c in cs])
    gr = frozenset.intersection(*[relations(c['input'], c['output']) for c in cs])
    return next(iter(ks)), gp, gr


def start_of(task):
    cs = task['cases']; ks = {cosmos.kind(c['input']) for c in cs}
    if len(ks) != 1: return None
    return next(iter(ks)), frozenset.intersection(*[props(c['input'])[1] for c in cs]), START_RELS


def _applicable(c, kind, ps):
    if c['in'] != kind: return False
    have = set(ps)
    if 'len2' in have or 'singleton' in have: have.add('nonempty')
    if 'partial' in c['requires']: return 'nonempty' in have
    return c['requires'] <= have


def reach(graph, task, depth=3, per_state=3, guided=True):
    """Breadth-first reachability over abstract types. Returns consistent chains, best first:
    [{'program', 'chain', 'score'}]. A chain is consistent when its guaranteed properties and relations all hold in
    every visible output (kind equal); its score counts how much of the goal it guarantees.
    guided=False (SC-2 control KG-noqual): the same frontier, so the same composition opportunities, but no consistency
    filter and no goal score: every chain of the goal's kind is returned, shortest and smallest first."""
    s, gl = start_of(task), goal_of(task)
    if s is None or gl is None: return []
    gk, gp, gr = gl; concepts = sorted(graph.live(), key=lambda c: (c['size'], c['id']))
    frontier = {(s[0], s[1], s[2]): [(list(IDENT), [])]}; seen = set(frontier); found = []
    for d in range(depth):
        nxt = {}
        for (k, ps, rs), paths in frontier.items():
            for c in concepts:
                if not _applicable(c, k, ps): continue
                ok = c['out']; nps = c['ensures'] | (c['preserves'] & ps)
                nrs = _compose_rel(rs, c['relations'], ok) if k == 'list' else frozenset()
                st = (ok, nps, nrs)
                for prog, chain in paths:
                    q = substitute(c['body'], prog); item = (q, chain + [c['id']])
                    try: sz = size(q)
                    except ValueError: continue                       # beyond the language's size or depth limits
                    if ok == gk and (not guided or (nps <= gp and nrs <= gr)):
                        sc = len(nps & gp) + 2 * len(nrs & gr) - 0.5 * (d + 1) if guided else -0.5 * (d + 1)
                        found.append({'program': q, 'chain': item[1], 'size': sz, 'score': sc})
                    if st in seen and st not in nxt: continue
                    lst = nxt.setdefault(st, [])
                    if len(lst) < per_state: lst.append(item)
        for st in nxt: seen.add(st)
        frontier = nxt
    found.sort(key=lambda f: (-f['score'], len(f['chain']), f['size'], dump(f['program'])))
    return found


def shuffled(graph, rng):
    """SC-2 control KG-shuf: the same concepts, but each concept's qualifiers (requires, ensures, preserves, relations)
    are those of another concept with the same input and output kinds, drawn by a permutation. Graph size and the
    distribution of qualifiers are kept; which concept carries which relation is random."""
    out = Graph(); out.spent = graph.spent; groups = {}
    for c in graph.live(): groups.setdefault((c['in'], c['out']), []).append(c)
    for _, cs in sorted(groups.items()):
        quals = [{k: c[k] for k in ('requires', 'ensures', 'preserves', 'relations')} for c in cs]; rng.shuffle(quals)
        for c, q in zip(cs, quals): out.concepts[c['id']] = dict(c, **q)
    return out


def restricted(graph, keep_memories):
    """The graph with every operator but only the memories in `keep_memories` (ids without the 'mem:' prefix)."""
    out = Graph(); out.spent = graph.spent
    out.concepts = {k: c for k, c in graph.concepts.items() if c is not None and (not k.startswith('mem:') or k[4:] in keep_memories)}
    return out


def beam_chains(graph, task, depth=3, beam=8, max_execs=20000):
    """SC-2 control MEM-chain (no graph): chains of the same concepts up to the same depth, kinds respected, but chosen by
    behavioural similarity of their outputs to the visible outputs (semantic memory's score), a beam of `beam` per
    depth. Returns (chains best first, executions spent). Execution is incremental: a concept runs on the previous
    step's outputs, one execution per case."""
    cases = task['cases']; gk = goal_of(task)
    if gk is None: return [], 0
    gk = gk[0]; ys = [c['output'] for c in cases]; execs = 0; found = []
    frontier = [(list(IDENT), [], [c['input'] for c in cases], cosmos.kind(cases[0]['input']))]
    concepts = sorted(graph.live(), key=lambda c: (c['size'], c['id']))
    for d in range(depth):
        scored = []
        for prog, chain, outs, k in frontier:
            for c in concepts:
                if c['in'] != k: continue
                if execs >= max_execs: break
                new, ok = [], True
                for o in outs:
                    r, y = _run(c['body'], o); execs += 1
                    if not r: ok = False; break
                    new.append(y)
                if not ok: continue
                q = substitute(c['body'], prog)
                try: sz = size(q)
                except ValueError: continue
                sim = sum(SM.similarity(a, b) for a, b in zip(new, ys)) / len(ys)
                item = (q, chain + [c['id']], new, c['out'])
                if c['out'] == gk: found.append({'program': q, 'chain': item[1], 'size': sz, 'score': sim})
                scored.append((sim, sz, item))
        scored.sort(key=lambda t: (-t[0], t[1]))
        frontier = [it for _, _, it in scored[:beam]]
    found.sort(key=lambda f: (-f['score'], len(f['chain']), f['size'], dump(f['program'])))
    return found, execs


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
        chains = reach(graph, task, guided=(chains_by == 'typed')); used = 0; limit = max_checks
    info = {'chains': len(chains), 'chains_by': chains_by}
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
                from .probe import operators
                cheap |= operators(c['body'])
        from .genesis import _inputs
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


def search_share(graph, task, until, max_checks=3000, top_paths=12, k_macros=8, guard_cands=20000):
    """`search` held to its share (PEER-METER): `until` is the share's end on semantic_memory.clock(), checked before every
    chain and, by the slices, before every candidate. A fitting chain or composition is always kept; the guard gets what is
    left of the share. The guided enumeration gets half of what the chain checks leave, plain search the rest, as in search."""
    cases = task['cases']; cand = None; used = 0
    chains = reach(graph, task); info = {'chains': len(chains), 'chains_by': 'typed', 'via': None}
    for f in chains:
        if used >= max_checks or SM.clock() >= until: break
        ok = True
        for c in cases:
            r, y = _run(f['program'], c['input']); used += 1
            if not r or dump(y) != dump(c['output']): ok = False; break
        if ok and (cand is None or f['size'] < size(cand)): cand = f['program']; info.update(via='path', chain=f['chain'])
    info['checks'] = used
    if cand is None and chains and SM.clock() < until:
        mems, cheap = [], set()
        for cid in [cid for f in chains[:top_paths] for cid in f['chain']]:
            c = graph.concepts.get(cid)
            if c is None: continue
            if cid.startswith('mem:') and c['in'] == 'list' and c['body'] not in mems and len(mems) < k_macros: mems.append(c['body'])
            if cid.startswith('op:'): cheap.add(cid.split(':')[1])
            elif cid.startswith('mem:'):
                from .probe import operators
                cheap |= operators(c['body'])
        from .genesis import _inputs
        xs = _inputs(task); e = construction.FactorialEnumerator({'t': {'train': xs, 'probe': xs}}); okm = []
        for b in mems:
            try: e.set_macros(okm + [('list', b, 1)]); okm.append(('list', b, 1))
            except SM.ERR: pass
        e.set_macros(okm)
        if cheap: e.op_cost = {op: (1 if op in cheap else 2) for op in list(cosmos.OPS) + list(cosmos.HIGHER)}
        e.run(0.0); e.arm(task); left = until - SM.clock()
        if left > 0:
            try: cand = e.slice(seconds=0.5 * left)
            except MemoryError: cand = None
        used += e.generated; info.update(macros=len(okm), cheap_ops=len(cheap))
        if cand is not None: info['via'] = 'compose'
    left = until - SM.clock()
    if left > 0:
        q, gen = SM._plain(task, None if cand is None else guard_cands, False, left); used += gen
        if q is not None and cand is None: cand = q; info['via'] = 'plain-reserve'
        elif q is not None and size(q) <= size(cand): cand = q; info = dict(info, via='guard', replaced=info['via'])
    return cand, dict(info, generated=used)
