"""Persistent procedural memory + contextual working vocabulary (CTX-1; docs/research/contextual-library-proposal.md,
with the advisor's amendments of 2026-12-18). Active only after `configure(rei, ...)`; REI's default is unchanged.

Separate notions (all recorded per task):
  W_search   operators the search may enumerate: the context's working vocabulary + temporarily activated memories
  W_exec     everything executable: W_search plus private dependencies, resolved through the kernel's private `lib`
             argument (cosmos.execute(p, x, lib)), which no enumerator, deduce or concept graph ever reads
  retrieval  wall time spent scoring and recalling procedural memories
  fuel       executions that failed because the kernel's evaluation fuel ran out (nested private dependencies share it)

Knowledge channels:
  working vocabulary   named library entries active in the current context (searchable)
  procedural store     every solved experience as a DEPENDENCY-COMPLETE memory: the program plus the bodies of every
                       named entry it calls, transitively; recalled by behaviour, applied directly when it fits, or
                       (ACT / RAND arms) temporarily activated as one searchable operator each (its dependencies stay
                       private). Acquired programs do not enter the engine's semantic memory in CTX mode (identical in
                       every arm; the engine memory keeps its preloaded corpus).

Modes (`configure`):
  vocab  'all'      every named entry ever learned is searchable (REI before CTX-1)
         'local'    a fresh vocabulary per SESSION (discarded from activation when the session ends)
         'restore'  a vocabulary per CONTEXT IDENTITY: returning to a context restores its vocabulary (identity oracle)
         'none'     no named library at all
  scope  'session'  recall only memories from the current session
         'all'      recall memories from every session so far
  act    'none' | 'act' (top-r recalled memories activated) | 'rand' (r random memories: size-matched control)
Oracles: the runner tells REI when a session starts (boundary oracle, every lifelong arm) and, for 'restore' only,
which context identity it is (identity oracle). Author concept identities and reference code are never given.
"""
from __future__ import annotations

import contextlib
import hashlib
import random
import re
import time

from rei import engine as _engine  # noqa: F401
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402

# STORE-1 (2026-12-20; docs/research/store-1-prereg.md): translate programs built with REI-best-only operators into
# base-stage operators before storing (rei/translate.py). False (default): store unchanged.
STORE_TRANSLATE = False
# LIB-BOUND (rei/libbound.py): None (default) = REI unchanged; a libbound.Config() bounds each solve's active vocabulary.
LIB_BOUND = None
# CONSOLIDATE-MEM (docs/research/consolidate-mem-prereg-draft.md): False (default) = consolidation unchanged. True: library
# candidates may call stored memories, which become PRIVATE registry dependencies (never searchable unless promoted).
CONSOLIDATE_MEM = False
CONSOLIDATE_MEM_MAX = 4                     # memory-dependent entries admitted per consolidation round (bounded probation)


def memory_deps(rei, progs):
    """Stored memories that the given solutions call, registered in the context registry under their own name as private
    dependencies (stable id = the memory's program hash; an existing different body under that name is a version conflict:
    skipped and counted). Returns the store entries (for temporary installation during the type filter)."""
    from rei.solver import calls
    c = rei.ctx; reg = c['registry']; st = c.setdefault('consolidate_mem', {'registered': 0, 'conflicts': 0, 'admitted': 0, 'cycles': 0})
    by_name = {'d_m' + e['id'][:10]: e for e in c['store']}
    out = []
    for p in progs:
        for n in calls(p):
            e = by_name.get(n)
            if e is None or e in out:
                continue
            if n in reg and dump(reg[n]) != dump(e['program']):
                st['conflicts'] += 1; continue
            if n not in reg:
                reg[n] = e['program']; st['registered'] += 1
                for dn, body in e['deps'].items():               # the memory's own private dependencies, transitively
                    reg.setdefault(dn, body)
            out.append(e)
    return out


def bound_memory_candidates(rei, cands, k):
    """The ordinary top-k, with at most CONSOLIDATE_MEM_MAX memory-dependent entries; acyclic by construction (a new
    entry cannot be called by an older memory), checked."""
    from rei.solver import calls, lib_name
    st = rei.ctx['consolidate_mem']; out, n_mem = [], 0
    for q in cands:
        if len(out) >= k:
            break
        mem = [n for n in calls(q) if is_mem(n)]
        if mem:
            if n_mem >= CONSOLIDATE_MEM_MAX:
                continue
            if lib_name(q) in deps_of(rei, q):
                st['cycles'] += 1; continue
            n_mem += 1; st['admitted'] += 1
        out.append(q)
    return out


VOCABS, SCOPES, ACTS = ('all', 'local', 'restore', 'none'), ('session', 'all'), ('none', 'act', 'rand')
# Exact name formats. A prefix test is wrong: base operators d_last / d_max / d_min / d_mod / d_mul share the prefixes.
LIB_NAME, MEM_NAME = re.compile(r'd_l[0-9a-f]{8}'), re.compile(r'd_m[0-9a-f]{10}')


def is_lib(n): return bool(LIB_NAME.fullmatch(n))


def is_mem(n): return bool(MEM_NAME.fullmatch(n))


def configure(rei, vocab='local', scope='session', act='none', r=4):
    assert vocab in VOCABS and scope in SCOPES and act in ACTS
    rei.ctx = {'vocab': vocab, 'scope': scope, 'act': act, 'r': r, 'key': None, 'identity': None, 'session': None,
               'vocab_of': {}, 'solutions_of': {}, 'store': [], 'registry': {}, 'rejected': {}, 'stats': []}
    if vocab == 'none':
        rei.use_library = False
    return rei


def on(rei):
    return getattr(rei, 'ctx', None) is not None


def set_session(rei, session, identity=None):
    """Boundary oracle: a new session starts. `identity` is passed only to 'restore' arms (identity oracle)."""
    c = rei.ctx; c['session'] = session; c['identity'] = identity
    c['key'] = identity if c['vocab'] == 'restore' and identity is not None else session
    c['vocab_of'].setdefault(c['key'], []); c['solutions_of'].setdefault(c['key'], [])


def private_lib(rei, names=None):
    reg = rei.ctx['registry']
    return {n: {'program': reg[n], 'input_kind': 'list', 'output_kind': 'list'} for n in (reg if names is None else names) if n in reg}


def deps_of(rei, program):
    """Transitive closure of the named entries a program calls (bodies taken from the registry)."""
    from rei.solver import calls
    reg = rei.ctx['registry']; out, todo = {}, [n for n in calls(program) if n in reg]
    while todo:
        n = todo.pop()
        if n in out: continue
        out[n] = reg[n]; todo += [m for m in calls(reg[n]) if m in reg and m not in out]
    return out


def run(rei, program, x, deps=None):
    """Execute with private dependencies (never installed in the searchable operator table)."""
    lib = {n: {'program': b, 'input_kind': 'list', 'output_kind': 'list'} for n, b in (deps or deps_of(rei, program)).items()}
    return execute(program, x, lib)


def working(rei):
    """Names the search may enumerate in this context (before temporary activation)."""
    c = rei.ctx
    if c['vocab'] == 'none': return set()
    if c['vocab'] == 'all': return set(rei.names())
    return set(c['vocab_of'].get(c['key'], []))


def scope_entries(rei):
    c = rei.ctx
    return [e for e in c['store'] if c['scope'] == 'all' or e['session'] == c['session']]


def recall(rei, task):
    """Score in-scope memories by behaviour on the task's visible inputs. Returns (exact_fit_entry, ranked, stats)."""
    from exnihilo import semantic_memory as SM
    from rei.solver import ab_ctx
    t0 = time.perf_counter(); xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    ranked, exact, fuel = [], None, 0
    with ab_ctx():
        for e in scope_entries(rei):
            try:
                outs = [run(rei, e['program'], x, e['deps']) for x in xs]
            except Exception as ex:                                     # noqa: BLE001
                fuel += 'fuel' in str(ex); continue
            if exact is None and all(dump(o) == dump(y) for o, y in zip(outs, ys)):
                exact = e
            ranked.append((sum(SM.similarity(o, y) for o, y in zip(outs, ys)) / len(ys), e))
    ranked.sort(key=lambda t: (-t[0], t[1]['id']))
    return exact, [e for _, e in ranked], {'retrieval_s': round(time.perf_counter() - t0, 3), 'fuel_failures': fuel, 'in_scope': len(scope_entries(rei))}


def activation_set(rei, task, ranked):
    """Memories temporarily activated as searchable operators (bounded by r)."""
    c = rei.ctx
    if c['act'] == 'none' or not ranked: return []
    if c['act'] == 'act':
        return ranked[:c['r']]
    pool = scope_entries(rei)
    seed = int(hashlib.sha256(repr([x['input'] for x in task['cases']]).encode()).hexdigest()[:12], 16)
    return random.Random(seed).sample(pool, min(c['r'], len(pool)))


@contextlib.contextmanager
def activated(rei, entries):
    """Install each activated memory as ONE searchable list -> list operator; its dependencies stay private."""
    added = []
    for e in entries:
        n = 'd_m' + e['id'][:10]
        if n not in cosmos.OPS:
            cosmos.OPS[n] = (('list',), 'list', lambda x, e=e: run(rei, e['program'], x, e['deps'])); added.append(n)
    try:
        yield [('d_m' + e['id'][:10]) for e in entries]
    finally:
        for n in added: cosmos.OPS.pop(n, None)


def store(rei, task, program, via, source):
    """Add a dependency-complete procedural memory; record a rejection reason if it cannot be stored."""
    from rei.solver import ab_ctx, within_limits
    c = rei.ctx; pid = hashlib.sha256(dump(program).encode()).hexdigest()[:16]
    if any(e['id'] == pid for e in c['store']):
        return None
    if not within_limits(program):
        c['rejected']['kernel limits'] = c['rejected'].get('kernel limits', 0) + 1; return None
    deps = deps_of(rei, program)
    _calls = __import__('rei.solver', fromlist=['calls']).calls
    for n in [n for n in _calls(program) if is_mem(n)]:       # a temporarily activated memory the solution used:
        m = next((e for e in c['store'] if 'd_m' + e['id'][:10] == n), None)   # it becomes a private dependency too
        if m is not None:
            deps[n] = m['program']; deps.update(m['deps'])
    missing = [n for n in _calls(program) if (is_lib(n) or is_mem(n)) and n not in deps]
    if missing:
        c['rejected']['missing dependency'] = c['rejected'].get('missing dependency', 0) + 1
        c.setdefault('missing_names', []).append({'missing': missing, 'via': via, 'registry': len(c['registry']),
                                                  'library_has': [n for n in missing if n in rei.names()]})
        return None
    try:
        with ab_ctx():
            ok = all(dump(run(rei, program, x['input'], deps)) == dump(x['output']) for x in task['cases'])
    except Exception as ex:                                             # noqa: BLE001
        if STORE_TRANSLATE and 'fuel' not in str(ex):          # STORE-1: exact translation into base operators
            from rei import translate as _tr
            t = _tr.translate(program)
            if t is not None and t != program:
                tid = store(rei, task, t, via, source)
                if tid is not None:
                    c['translated'] = c.get('translated', 0) + 1
                    c.setdefault('translated_ids', {})[tid] = pid
                    return tid
        key = 'fuel' if 'fuel' in str(ex) else 'not executable in REI context'
        c['rejected'][key] = c['rejected'].get(key, 0) + 1
        c.setdefault('reject_errors', []).append({'error': str(ex)[:200], 'via': via, 'calls': sorted(_calls(program))}); return None
    if not ok:
        c['rejected']['does not reproduce'] = c['rejected'].get('does not reproduce', 0) + 1; return None
    e = {'id': pid, 'program': program, 'deps': deps, 'cases': [{'input': x['input'], 'output': x['output']} for x in task['cases']],
         'session': c['session'], 'identity': c['identity'], 'via': via, 'source': source}
    c['store'].append(e)
    return pid
