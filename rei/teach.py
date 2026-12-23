"""P4 TEACH: distilled, bounded knowledge from offline self-teaching (experiments/TEACH/PREREG.md; 2026-12-21).

  distill(programs)   REI's own verified teaching solutions -> a STORE (JSON): behavior-deduplicated programs (shortest
                      per behavior), taught library candidates (list -> list subtrees and whole programs ranked by
                      recurrence x (size - 1), the AB-1 rule, at most N_ENTRIES), taught memories (whole programs with
                      their generated visible cases), and provenance
  installed(store)    bounded activation during solves: a taught entry is OFFERED to a solve only if it passes a gate on
                      the task's VISIBLE cases (outputs equal the targets: score 3; targets one element-wise map, filter
                      or reordering away: score 1, Rei.one_step), at most CAP entries (best score, then smallest).
                      Nothing qualifies -> nothing offered -> REI's code path unchanged. REI's own library entries are
                      offered exactly as without TEACH. Gate executions go through this module's `execute`, which
                      rei/work.py's work mode replaces with the charged one, so the gate's cost is inside the allowance.
                      memories=True also loads the taught memories into semantic memory (macfac / conceptgraph).

Off unless `installed(...)` is entered; no solver module imports this file. The store never contains evaluation
material: its programs come from generated tasks filtered against evaluation visible cases (experiments/TEACH).
"""
from __future__ import annotations

import contextlib
import hashlib
import json
from pathlib import Path

from rei import engine as _engine  # noqa: F401
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import IDENT, dump, execute  # noqa: E402  (execute: replaced by work mode's charged version)

VERSION = 'teach-v1'
STORE_SCHEMA = 'teach-store-v1'
N_ENTRIES = 64
CAP = 4
THRESHOLD = 1.0
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
STATS = {'solves': 0, 'offered_solves': 0, 'offered_entries': 0, 'gate_execs': 0}


def _sha(x):
    return hashlib.sha256((x if isinstance(x, str) else dump(x)).encode()).hexdigest()


def _subtrees(q):
    yield q
    for c in q[1:]:
        if isinstance(c, list) and c and isinstance(c[0], str):
            yield from _subtrees(c)


# ---- distillation ---------------------------------------------------------------------------------------------------
def distill(items, n_entries=N_ENTRIES, provenance=None, seed=0):
    """items: [{'program', 'cases' (visible, generated), 'family', 'source'}] of verified REI solutions. Returns a store
    dict. Runs in REI's base language (rei.replay's context), so every kept program is executable in every mode."""
    from rei import const1, replay
    from rei.solver import redundant, within_limits
    cfg = replay.Config(seed=seed); counter = replay.Counter(); prof = replay.Profile()
    best, rejected = {}, {}
    with replay._language():
        for it in items:
            p = replay.translate(it['program'])
            if p is not None and const1.literals_in(p):         # CONST-1 literals -> digit trees (base language)
                p = const1.expand(p)
            if p is None:
                rejected['stage_only'] = rejected.get('stage_only', 0) + 1; continue
            ok = True                                    # must reproduce its own visible cases in the base language
            for c in it['cases']:
                r = replay.run(p, c['input'], counter)
                if r[0] != 'ok' or dump(r[1]) != dump(c['output']):
                    ok = False; break
            if not ok:
                rejected['base_language'] = rejected.get('base_language', 0) + 1; continue
            why, info = replay.evaluate(p, {}, prof, cfg, counter, lenient=True)
            if why:
                rejected[why] = rejected.get(why, 0) + 1; continue
            key = info['behavior']; cur = best.get(key)
            cand = (info['size'], dump(p))
            if cur is None or cand < (cur['size'], dump(cur['program'])):
                best[key] = {'program': p, 'cases': it['cases'], 'size': info['size'], 'family': it.get('family'),
                             'source': it.get('source', 'teach-solve')}
        progs = sorted(best.values(), key=lambda r: (r['size'], dump(r['program'])))
        counts = {}
        for r in progs:
            seen = set()
            for q in _subtrees(r['program']):
                k = dump(q)
                if q == IDENT or k in seen or not within_limits(q) or cosmos.size(q) < 3 or redundant(q):
                    continue
                seen.add(k); counts.setdefault(k, [q, 0])[1] += 1
        ranked = []
        for q, c in sorted(counts.values(), key=lambda x: (-x[1] * (cosmos.size(x[0]) - 1), dump(x[0]))):
            try:
                if cosmos.infer(q, 'list', {}) == 'list':
                    ranked.append((q, c))
            except ERR:
                pass
    entries = [{'name': 'd_l' + _sha(q)[:8], 'body': q, 'count': c, 'size': cosmos.size(q)} for q, c in ranked[:n_entries]]
    return {'schema': STORE_SCHEMA, 'version': VERSION, 'provenance': dict(provenance or {}, profile=(provenance or {}).get('profile', 'autonomous')),
            'entries': entries, 'memories': [{'program': r['program'], 'cases': r['cases'], 'family': r['family'],
                                              'source': r['source']} for r in progs],
            'counts': {'items': len(items), 'behaviors': len(progs), 'entries': len(entries), 'rejected': rejected}}


def save(store, path):
    text = json.dumps(store, sort_keys=True, indent=0) + '\n'
    tmp = Path(str(path) + '.tmp')
    with open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    tmp.replace(path)
    return _sha(text)


KNOWLEDGE = Path(__file__).resolve().parent / 'knowledge'
DEFAULT_STORE = 'teach_store_v1.json'
_DEFAULT = {}


def default_store():
    """The shipped store (rei/knowledge/teach_store_v1.json), loaded once per process and checked against
    rei/knowledge/MANIFEST.json (sha256, schema, version): a corrupted or swapped file raises instead of teaching."""
    if 'store' not in _DEFAULT:
        p = KNOWLEDGE / DEFAULT_STORE
        b = p.read_bytes()
        man = json.loads((KNOWLEDGE / 'MANIFEST.json').read_text(encoding='utf-8'))['files'][DEFAULT_STORE]
        if hashlib.sha256(b).hexdigest() != man['sha256']:
            raise ValueError(f'{p}: sha256 does not match rei/knowledge/MANIFEST.json')
        s = json.loads(b.decode('utf-8'))
        if s.get('schema') != man['schema'] or s.get('version') != man['version']:
            raise ValueError(f'{p}: schema/version do not match the manifest')
        _DEFAULT['store'] = s
    return _DEFAULT['store']


def load(path):
    s = json.loads(Path(path).read_text(encoding='utf-8'))
    if s.get('schema') != STORE_SCHEMA:
        raise ValueError(f'not a TEACH store: {path}')
    return s


# ---- bounded activation ---------------------------------------------------------------------------------------------
def gate(task, entries, cap=CAP, threshold=THRESHOLD):
    """Names of at most `cap` taught entries whose outputs on the task's visible inputs score >= threshold (3 exact,
    1 one map / filter / reordering away, 0.5 slice, as Rei.one_step). Runs in the solve's operator context."""
    from rei import solver
    from rei.solver import Rei
    # solver.execute: work mode always replaces this binding (rei.solver is imported before any work_mode), so the
    # gate's executions are charged whatever the import order of this module (process-history independence)
    xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    if not all(isinstance(x, list) for x in xs):
        return []
    scored = []
    for e in entries:
        try:
            outs = []
            for x in xs:
                STATS['gate_execs'] += 1
                outs.append(solver.execute(e['body'], x, {}))
        except ERR:
            continue
        s = Rei.one_step(outs, ys)
        if s >= threshold:
            scored.append((-s, e['size'], e['name']))
    return [n for _, _, n in sorted(scored)[:cap]]


@contextlib.contextmanager
def activation(rei, task, store, memories=False, cap=CAP, threshold=THRESHOLD):
    """TEACH for ONE solve of `rei` (used by installed() and by REI's defaults, rei/defaults.py: teach_ctx). Taught
    entries join rei.library once and stay (a learned solution may call one); they are inert unless the gate offers
    them: Rei.select then offers REI's own entries exactly as before plus the gated taught ones only. Re-entrant: a
    nested solve (e.g. LANG-STR) runs inside the same activation."""
    from rei import solver
    if getattr(rei, '_teach_active', False):
        yield None
        return
    entries = store['entries']
    taught = {e['name']: e['body'] for e in entries}
    STATS['solves'] += 1
    if memories and not getattr(rei, '_teach_memories', False):
        _load_memories(rei, store); rei._teach_memories = True
    if getattr(rei, '_teach_store', None) != store.get('version'):
        rei._teach_own = {n for n in rei.names() if n in taught}      # entries REI acquired herself
        have = {dump(b) for b in rei.library}
        rei.library = list(rei.library) + [b for b in taught.values() if dump(b) not in have]
        rei._teach_store = store.get('version')
    with solver.ab_ctx(), rei._named():
        gated = gate(task, entries, cap, threshold)
    STATS['offered_solves'] += bool(gated); STATS['offered_entries'] += len(gated)
    rel0 = rei.relevance
    rei._teach_gated, rei._teach_relevance, rei._teach_active, rei._teach_taught = gated, rel0, True, set(taught)
    rei.relevance = True
    try:
        yield gated
    finally:
        rei.relevance = rel0; rei._teach_gated = None; rei._teach_active = False


def select_with_teach(rei, task, pool, real_select):
    """Rei.select during a TEACH activation: REI's own active entries (by REI's relevance if she uses it, else all)
    plus the gated taught entries."""
    taught = getattr(rei, '_teach_taught', set())
    own_active = {n for n in rei.active() if n not in taught or n in getattr(rei, '_teach_own', set())}
    own = real_select(rei, task, own_active) if rei._teach_relevance else own_active
    return set(own) | set(rei._teach_gated)


@contextlib.contextmanager
def installed(store=None, path=None, memories=False, cap=CAP, threshold=THRESHOLD):
    """TEACH on for every Rei.solve inside the block (experiments; the evaluation arm TAUGHT)."""
    from rei import solver
    store = store if store is not None else load(path)
    real_solve = solver.Rei.solve

    def solve(rei, task, seconds, *a, **k):
        with activation(rei, task, store, memories, cap, threshold):
            return real_solve(rei, task, seconds, *a, **k)

    solver.Rei.solve = solve
    try:
        yield store
    finally:
        solver.Rei.solve = real_solve


def _load_memories(rei, store):
    from exnihilo import semantic_memory as SM
    rei._load_memory()
    with rei._mctx():
        for m in store['memories']:
            SM.remember(rei.g, m['program'], m['cases'], 'taught', f"TEACH {store['version']}")


def stats():
    return dict(STATS)
