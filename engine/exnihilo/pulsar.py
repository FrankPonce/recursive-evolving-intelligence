"""PULSAR: measured fast paths for the engine (2026-12-02). Every fast path is behind a flag, default OFF;
cosmos.execute stays the trusted reference interpreter. Measurements and equivalence evidence: docs/PULSAR.md.

Flags (configure([...]) enables exactly the named ones, process-wide):
  child_outputs   M1 compositional evaluation: a bottom-up enumerator evaluates a candidate [op, c1, ...] from the
                  outputs its children produced when THEY were executed, instead of re-running the whole tree on every
                  input. Exact mirror of cosmos.execute (fuel, error classes, bounds, output-kind check); the cache keeps
                  each admitted program's raw value (before the final kind check, which only applies at the root),
                  its node-visit count (fuel) and its serialized form.
  fast_dump       M3 serialization of node outputs inside M1: flat lists of plain ints are written directly
                  ('[' + ','.join(map(repr, x)) + ']', identical to json for exact ints), everything else through one
                  reused json.JSONEncoder with cosmos.dump's settings (json.dumps builds a new encoder per call).
  scalar_bounds   M3b inside M1: bound checks and serialization of scalar node outputs without the JSON encoder
                  (the reference serializes every int/bool output just to check it is under 64 KiB).
  struct_cache    M2 size / depth / redundancy / type of a candidate from its children's cached values (no tree walks).
  rs1_actions     M4 RS1: memoize the pure function actions(world, state).
  sleep_corpus    M5 Cosmos sleep: incremental corpus (only trials since the previous sleep are expanded and ranked).
  step_refs       M6 Cosmos step: the bank filter builds set(active) once per step instead of once per trial, and
                  computes refs() with an explicit stack instead of recursive set unions.
  fit_model_fast  M7 Cosmos sleep: fit_model's post-order walk derives each node's kind from its children's kinds
                  instead of calling infer() on every subtree (quadratic). Only without higher-order operators.

Preconditions shared by M1/M2 (checked here; a violation falls back to the reference path):
  * the enumerator's library is empty (search.Enumerator always passes lib={}); no work meter is active;
  * program depth <= cosmos.MAX_DEPTH < 24, so the reference's depth>24 guard can never fire inside a program.
"""
from . import cosmos
_SEQT = cosmos._SEQT
from .cosmos import IDENT, OPS, HIGHER, UNDEFINED, MAX_DEPTH, bounded, dump, infer, kind   # value limits: cosmos.MAX_* at call time

FLAGS = {}
KNOWN = ('child_outputs', 'fast_dump', 'scalar_bounds', 'struct_cache', 'rs1_actions', 'sleep_corpus', 'step_refs', 'fit_model_fast')
CAUGHT = (ValueError, TypeError, KeyError, OverflowError, RecursionError)  # exactly what cosmos.outputs catches
UNDEF_DUMP = dump(UNDEFINED)
FUEL = 256   # legacy constant; evaluation reads cosmos.FUEL (the active limits profile)
assert MAX_DEPTH < 24  # the reference's expanded-depth guard is unreachable for programs that pass size()


def configure(opts):
    """Enable exactly the named fast paths (process-wide). Unknown names are an error."""
    opts = set(opts or ())
    bad = opts - set(KNOWN)
    if bad: raise ValueError(f'unknown PULSAR options {sorted(bad)}')
    FLAGS.clear(); FLAGS.update({k: k in opts for k in KNOWN})
    global _dump, _FLAT, _bnd, _SCALAR
    _dump = _ENC.encode if FLAGS['fast_dump'] else dump; _FLAT = FLAGS['fast_dump']
    _SCALAR = FLAGS['scalar_bounds']; _bnd = bounded_scalar if _SCALAR else bounded


_ENC = cosmos.json.JSONEncoder(sort_keys=True, separators=(',', ':'), allow_nan=False)  # == cosmos.dump's settings
_dump = dump; _FLAT = False; _SCALAR = False; _bnd = bounded


def on(name): return FLAGS.get(name, False)


# ------------------------------------------------------------------------------------------ bounds + serialization
def bounded_scalar(x):
    """cosmos.bounded(x) for an interior node output: exact ints and bools are checked directly (an int's only
    possible failure is the numeric bound; a bool's JSON is 4-5 bytes); anything else goes to the reference."""
    t = type(x)
    if t is int:
        if abs(x) > 1e12: raise ValueError('numeric bound')
        return x
    if t is bool: return x
    return bounded(x)


def bounded_dump(x):
    """cosmos.bounded(x) at depth 0 (same checks, same order, same exception classes) and returns dump(x), which the
    reference computes for the byte check anyway and then throws away. Fast path for flat lists of plain ints."""
    if _SCALAR:
        t = type(x)
        if t is int:
            if abs(x) > 1e12: raise ValueError('numeric bound')
            return repr(x)
        if t is bool: return 'true' if x else 'false'
    if type(x) is list and len(x) <= cosmos.MAX_ITEMS:
        for v in x:
            if type(v) is not int: break
            if abs(v) > 1e12: raise ValueError('numeric bound')
        else:
            d = '[' + ','.join(map(repr, x)) + ']' if _FLAT else dump(x)
            if len(d.encode()) > cosmos.MAX_VALUE_BYTES: raise ValueError('value bytes')
            return d
    k = kind(x)
    if k == 'number' and (abs(x) > 1e12 or not cosmos.math.isfinite(x)): raise ValueError('numeric bound')
    if k == 'text' and len(x) > cosmos.MAX_TEXT: raise ValueError('string bound')
    if k in ('record', 'list'):
        if len(x) > cosmos.MAX_ITEMS: raise ValueError('collection bound')
        if k == 'record' and any(not isinstance(key, str) or len(key) > cosmos.MAX_KEY for key in x): raise ValueError('record key')
        for v in (x.values() if k == 'record' else x): bounded(v, 1)
    d = _dump(x)
    if len(d.encode()) > cosmos.MAX_VALUE_BYTES: raise ValueError('value bytes')
    return d


# ------------------------------------------------------------------------------------------ M1 compositional evaluation
class _Err:
    __slots__ = ()
    def __repr__(self): return 'ERR'


ERRV = _Err()  # a cached subtree that raised a caught exception on this input


def _ev(t, v, i, box, depth, cache):
    """cosmos.execute's inner `ev` with lib={} and no meter, plus: a subtree found in `cache` (evaluated on root input
    i before) is replaced by its stored value and charged its stored node visits. i is None inside function slots of
    higher-order operators (input = element), where the cache is never consulted."""
    if i is not None:
        ent = cache.get(id(t))
        if ent is not None:
            val = ent[1][i]
            if val is ERRV: raise ValueError('cached error')  # reference: same subtree raises (or runs out of fuel)
            box[0] -= ent[2][i]
            if box[0] < 0: raise ValueError('expanded fuel')
            return val
    box[0] -= 1
    if box[0] < 0 or depth > 24: raise ValueError('expanded fuel')
    if t == IDENT: return v
    op = t[0]
    if op in HIGHER:
        f = t[1]
        out = HIGHER[op][4](lambda e: _ev(f, e, None, box, depth + 1, cache), *[_ev(a, v, i, box, depth + 1, cache) for a in t[2:]])
        _bnd(out); return out
    args = [_ev(a, v, i, box, depth + 1, cache) for a in t[1:]]
    if cosmos.PRECHECK and op in cosmos.PRECHECK: cosmos.PRECHECK[op](*args)
    out = OPS[op][2](*args)
    _bnd(out)
    if cosmos.ELEM_CHARGE:                                      # accounting v8 (= cosmos.elem_extra, inlined)
        n = len(out) if type(out) in _SEQT else 0
        for a in args:
            if type(a) in _SEQT: n += len(a)
        if n >= 64:
            box[0] -= n >> 6
            if box[0] < 0: raise ValueError('expanded fuel')
    return out


def _root(t, v, i, box, cache):
    """Like _ev for the root node, but the root's bound check also yields its serialization."""
    box[0] -= 1
    if box[0] < 0: raise ValueError('expanded fuel')
    if t == IDENT: return v, bounded_dump(v)
    op = t[0]
    if op in HIGHER:
        f = t[1]
        out = HIGHER[op][4](lambda e: _ev(f, e, None, box, 1, cache), *[_ev(a, v, i, box, 1, cache) for a in t[2:]])
    else:
        args = [_ev(a, v, i, box, 1, cache) for a in t[1:]]
        if cosmos.PRECHECK and op in cosmos.PRECHECK: cosmos.PRECHECK[op](*args)
        out = OPS[op][2](*args)
        if cosmos.ELEM_CHARGE:                                  # accounting v8 (= cosmos.elem_extra, inlined), after the bound
            d = bounded_dump(out)
            n = len(out) if type(out) in _SEQT else 0
            for a in args:
                if type(a) in _SEQT: n += len(a)
            if n >= 64:
                box[0] -= n >> 6
                if box[0] < 0: raise ValueError('expanded fuel')
            return out, d
    return out, bounded_dump(out)


class Inputs:
    """Per-world input facts the reference recomputes on every execute call: bounded(x) and kind(x)."""
    def __init__(self, xs):
        self.xs = list(xs); self.ok = []; self.kinds = []
        for x in self.xs:
            try: bounded(x); self.ok.append(True); self.kinds.append(kind(x))
            except CAUGHT: self.ok.append(False); self.kinds.append(None)


def evaluate(q, inp, cache):
    """Returns (out, key, vals, visits): out == cosmos.outputs(q, xs), key == dump(out); vals/visits are the cache
    entry for q (raw value or ERRV, and node visits, per input). Requires lib={} and size(q) to have passed."""
    out, dumps, vals, visits = evaluate_dumps(q, inp, cache)
    return out, '[' + ','.join(dumps) + ']', vals, visits


def evaluate_dumps(q, inp, cache):
    """As evaluate, but returns the per-input serializations (dump(out[i])) instead of the joined key."""
    expected = {}
    for k in set(inp.kinds):
        if k is None: continue
        try: expected[k] = infer(q, k, {})
        except CAUGHT: expected[k] = None
    out = []; dumps = []; vals = []; visits = []
    for i, x in enumerate(inp.xs):
        exp = expected.get(inp.kinds[i])
        if not inp.ok[i] or exp is None:  # reference: bounded(x) / infer raise before evaluation
            out.append(UNDEFINED); dumps.append(UNDEF_DUMP); vals.append(ERRV); visits.append(0); continue
        box = [cosmos.FUEL]
        try:
            y, d = _root(q, x, i, box, cache)
        except CAUGHT:
            out.append(UNDEFINED); dumps.append(UNDEF_DUMP); vals.append(ERRV); visits.append(0); continue
        vals.append(y); visits.append(cosmos.FUEL - box[0])
        if kind(y) != exp: out.append(UNDEFINED); dumps.append(UNDEF_DUMP)  # reference: output-kind check, root only
        else: out.append(y); dumps.append(d)
    return out, dumps, vals, visits


def seed_cache(xs):
    """Cache entry for the level-0 program IDENT: value x, one node visit."""
    return (IDENT, list(xs), [1] * len(xs))


# ------------------------------------------------------------------------------------------ M2 structural cache
def struct_info(q, kind_in, sinfo):
    """(size, depth, kind, redundant) of candidate q from its children's cached info, or None if any child is not
    cached (caller falls back to the reference size/redundant/infer). Mirrors cosmos.size (shape/arity/node/depth
    bounds), cosmos.redundant (novelty rule, SELF_RELATE off) and cosmos.infer (lib={})."""
    if not isinstance(q, list) or not q or not isinstance(q[0], str) or len(q) > 4: return None
    ch = []; op = q[0]
    for j, c in enumerate(q[1:]):
        s = sinfo.get(id(c))
        if s is None: return None
        # every child must have been typed for the world's input kind, except a higher-order function body (its own)
        if s[5] != (HIGHER[op][0] if op in HIGHER and j == 0 else kind_in): return None
        ch.append(s)
    if not ch: return None
    n = 1 + sum(s[0] for s in ch); d = 1 + max(s[1] for s in ch)
    if n > cosmos.MAX_NODES or d > MAX_DEPTH: raise ValueError('program size/depth')
    # redundant: root self-pair, or a child that is itself redundant or renders below an operator
    red = (len(q) == 3 and ch[0][4] == ch[1][4]) or any(s[3] or c[0] == 'render' for s, c in zip(ch, q[1:]))
    # infer (children's kinds were inferred for the same input kind)
    if op in HIGHER:
        fin, fout, args, out, _ = HIGHER[op]
        if len(q) != len(args) + 2: raise ValueError('operator arity')
        if ch[0][2] not in (fout, '*') and fout != '*': raise ValueError('function type')
        for s, expected in zip(ch[1:], args):
            if expected not in ('*', s[2]): raise ValueError('type mismatch')
        k = out
    elif op in OPS:
        args, k, _ = OPS[op]
        if len(q) != len(args) + 1: raise ValueError('operator arity')
        for s, expected in zip(ch, args):
            if expected not in ('*', s[2]): raise ValueError('type mismatch')
    else: raise ValueError('unknown operator')
    return (n, d, k, red, None, kind_in)


def struct_entry(q, info):
    """Complete the cached tuple with the program's serialization (used for the self-pair test of its parents)."""
    return (info[0], info[1], info[2], info[3], dump(q), info[5])


def struct_ref(q, kind_in):
    """Reference-computed structural tuple (for programs not built from cached children, e.g. level 0 or pools)."""
    n = cosmos.size(q); d = _depth(q)
    return (n, d, infer(q, kind_in, {}), cosmos.redundant(q), dump(q), kind_in)


def _depth(q):
    return 0 if len(q) == 1 else 1 + max(_depth(c) for c in q[1:])


def sha(key):
    """digest(out) given key == dump(out): sha256 of the same serialization."""
    return cosmos.hashlib.sha256(key.encode()).hexdigest()


# ------------------------------------------------------------------------------------------ M5 incremental sleep corpus
_SLEEP = {}  # id(trials list) -> memo; at most 8 campaigns are remembered (oldest evicted)


def _subtrees(q):
    yield q
    for c in q[1:]: yield from _subtrees(c)


def sleep_corpus(s, lib):
    """(corpus, arm_of, counts, contributors) exactly as cosmos.sleep builds them from ALL trials, maintained
    incrementally: only trials appended since the previous call are expanded; when a corpus entry is replaced by a
    smaller program its subtree counts are withdrawn first. Preconditions (else a full rebuild): the trials list is the
    same object and only grew, no world was removed, SELF_RELATE is unchanged (redundant() depends on it). Trials,
    worlds' roots/law and library programs are never mutated in place by the engine (library entries are immutable;
    pruning replaces s['trials'] with a new list)."""
    tl = s['trials']; relate = cosmos.SELF_RELATE.get(); wids = s['worlds'].keys()
    m = _SLEEP.get(id(tl))
    if m is None or m['trials'] is not tl or len(tl) < m['upto'] or m['relate'] != relate or not m['wids'] <= set(wids):
        if len(_SLEEP) >= 8: _SLEEP.pop(next(iter(_SLEEP)))
        m = _SLEEP[id(tl)] = {'trials': tl, 'upto': 0, 'relate': relate, 'wids': set(), 'corpus': {}, 'arm_of': {},
                              'sub': {}, 'counts': {}, 'contributors': {}, 'size': {}}
    corpus, arm_of, sub, counts, contributors, sz = (m[k] for k in ('corpus', 'arm_of', 'sub', 'counts', 'contributors', 'size'))

    def withdraw(ck):
        root, arm = corpus[ck][0], arm_of.get(ck)
        for dq in sub[ck]:
            key = (root, dq); counts[key][1] -= 1
            if counts[key][1] == 0: del counts[key]
            if arm:
                c = contributors[key]; c[arm] -= 1
                if c[arm] == 0:
                    del c[arm]
                    if not c: del contributors[key]

    def deposit(ck):
        root, e = corpus[ck]; arm = arm_of.get(ck); qs = {}
        for x in _subtrees(e):
            if x != IDENT and cosmos.size(x) >= 3 and not cosmos.redundant(x): qs[dump(x)] = x
        sub[ck] = list(qs)
        for dq, q in qs.items():
            key = (root, dq); counts.setdefault(key, [q, 0])[1] += 1
            if arm: contributors.setdefault(key, {}).setdefault(arm, 0); contributors[key][arm] += 1

    for t in tl[m['upto']:]:
        if not t.get('novel') or not t.get('ok'): continue
        w = s['worlds'].get(t['world'])
        if not w or w.get('law'): continue
        e = cosmos.expanded(w, t['program'], lib)
        if e is None: continue
        key = (w['root'], t['signature']); n = cosmos.size(e)
        if key not in corpus or n < sz[key]:
            if key in corpus: withdraw(key)
            corpus[key] = (w['root'], e); arm_of[key] = t.get('arm'); sz[key] = n; deposit(key)
    m['upto'] = len(tl); m['wids'] = set(wids)
    return corpus, arm_of, counts, contributors


# ------------------------------------------------------------------------------------------ M6 iterative refs
def refs_iter(p):
    """cosmos.refs (library ids referenced anywhere in p) without recursion; same 'program shape' error."""
    out = set(); stack = [p]
    while stack:
        q = stack.pop()
        if not isinstance(q, list) or not q or not isinstance(q[0], str): raise ValueError('program shape')
        if q[0].startswith('p_'): out.add(q[0])
        stack.extend(q[1:])
    return out


# ------------------------------------------------------------------------------------------ content-addressed cache
# For DETERMINISTIC, input-only artifacts. Only categories on the ALLOW-LIST can be cached; each names its entry
# source files, and the key covers (category, parameters, configuration, the bytes of every repository source file
# the entries import, transitively). Configuration = installed operators (names + signatures), higher-order operators,
# execution profile, enabled fast paths, pool mode/cap, Python version. Any change to any of these is a new key.
# Isolation rule: held-out / hidden-case evaluation is never cached (not on the allow-list; evaluation-like names are
# refused as a second guard), and callers re-run every hidden check (no cached result may stand in for one).
import os as _os
_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
CACHEABLE = {  # category -> entry source files (relative to the repository root)
    'ca2_generate': ('examples/ca2_diag.py',),          # CA2 task generation (data: inputs, outputs, references)
    'element_pool': ('exnihilo/search.py',),             # count-built higher-order element-function pool
}
FORBIDDEN = ('hidden', 'held', 'eval', 'valid', 'fits', 'confirm', 'score')
CACHE_DIR = _os.environ.get('PULSAR_CACHE', _os.path.join(_ROOT, '.pulsar_cache'))
CACHE_STATS = {'hits': 0, 'misses': 0, 'cold_seconds': 0.0, 'warm_seconds': 0.0}


def source_closure(entries, root=_ROOT):
    """Repository source files reachable from `entries` through import statements (exnihilo.* and sibling modules of
    examples/), parsed with ast; the entries themselves included. Standard-library imports are not followed."""
    import ast
    todo = [_os.path.join(root, e) if not _os.path.isabs(e) else e for e in entries]; seen = set()
    while todo:
        f = _os.path.normpath(todo.pop())
        if f in seen or not _os.path.exists(f): continue
        seen.add(f)
        with open(f, encoding='utf-8') as fh: tree = ast.parse(fh.read())
        here = _os.path.dirname(f)
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import): names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ''
                if node.level: base = ('exnihilo.' + base if base else 'exnihilo') if here.endswith('exnihilo') else base
                names = [base] + [f'{base}.{a.name}' if base else a.name for a in node.names]
            for n in names:
                parts = n.split('.')
                cands = [_os.path.join(root, *parts) + '.py', _os.path.join(root, *parts, '__init__.py'),
                         _os.path.join(here, parts[0] + '.py'), _os.path.join(root, 'examples', parts[0] + '.py')]
                todo += [c for c in cands if _os.path.exists(c)]
    return sorted(seen)


def code_digest(paths):
    h = cosmos.hashlib.sha256()
    for p in sorted(str(x) for x in paths):
        h.update(_os.path.relpath(p, _ROOT).replace(_os.sep, '/').encode())
        with open(p, 'rb') as fh: h.update(fh.read())
    return h.hexdigest()


def configuration():
    """Everything outside the code and parameters that can change a deterministic artifact."""
    import sys
    return {'ops': sorted([k, list(v[0]), v[1]] for k, v in cosmos.OPS.items()),
            'higher': sorted([k, v[0], v[1], list(v[2]), v[3]] for k, v in cosmos.HIGHER.items()),
            'profile': _ACTIVE[0], 'flags': sorted(k for k, v in FLAGS.items() if v), 'pool': dict(POOL),
            'python': list(sys.version_info[:2]), **_limits_key()}


def _limits_key():
    # value/fuel limits are part of the key only when they differ from legacy-256, so legacy keys are unchanged
    lim = [cosmos.MAX_ITEMS, cosmos.MAX_VALUE_BYTES, cosmos.MAX_TEXT, cosmos.MAX_KEY, cosmos.FUEL]
    return {} if lim == [256, 65536, 8192, 8192, 256] else {'limits': lim}


def content_key(category, params):
    if category not in CACHEABLE: raise ValueError(f'{category!r} is not a cacheable artifact category {sorted(CACHEABLE)}')
    return cosmos.hashlib.sha256(dump([category, params, configuration(), code_digest(source_closure(CACHEABLE[category]))]).encode()).hexdigest()


def cached(category, params, compute):
    """compute() once per key; the JSON result is stored under CACHE_DIR/<category>-<key>.json. Cold (compute + store)
    and warm (load) seconds are accounted separately in CACHE_STATS."""
    import time as _t
    if any(w in category.lower() for w in FORBIDDEN): raise ValueError(f'refusing to cache an evaluation-like computation: {category}')
    t0 = _t.perf_counter(); key = content_key(category, params); path = _os.path.join(CACHE_DIR, f'{category}-{key[:24]}.json')
    if _os.path.exists(path):
        with open(path, encoding='utf-8') as f: v = cosmos.json.load(f)
        CACHE_STATS['hits'] += 1; CACHE_STATS['warm_seconds'] += _t.perf_counter() - t0
        return v
    v = compute()
    _os.makedirs(CACHE_DIR, exist_ok=True); tmp = path + f'.{_os.getpid()}.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: cosmos.json.dump(v, f)
    _os.replace(tmp, path)  # atomic: concurrent workers never read a partial file
    CACHE_STATS['misses'] += 1; CACHE_STATS['cold_seconds'] += _t.perf_counter() - t0
    with open(path, encoding='utf-8') as f: return cosmos.json.load(f)  # cold and warm callers get the same JSON form


# ------------------------------------------------------------------------------------------ execution profiles
# One shared switch for how the engine computes (Astra/Frank, 2026-12-02; AGENTS.md section 5):
#   legacy       historical behaviour exactly: no fast paths, higher-order pool built under a wall-clock budget
#   reference    deterministic pool built by candidate count, trusted evaluator only
#   accelerated  reference + the ADOPTED fast paths (same decisions as reference; tests/test_pulsar*.py)
# Library default (nothing selected) is 'legacy', so every historical, frozen and preregistered runner replays
# unchanged without being edited. New development selects a profile explicitly: pulsar.profile('accelerated'), or
# pulsar.profile(pulsar.dev_default()), which honours GRAVITAL_PROFILE and otherwise returns 'accelerated'.
# GRAVITAL_PROFILE set in the environment is applied at import, EXCEPT inside a frozen runner (any script named in
# a PREREG_*.md file, or a *confirm*/sealed* script): those always run 'legacy'.
ADOPTED = ('child_outputs', 'fast_dump', 'scalar_bounds', 'sleep_corpus')  # M5 adopted after long-run equivalence (10,000 trials) and scaling
MECH_VERSIONS = {'child_outputs': 'M1.1', 'fast_dump': 'M3.1', 'scalar_bounds': 'M3b.1', 'struct_cache': 'M2.1',
                 'rs1_actions': 'M4.1', 'sleep_corpus': 'M5.1', 'step_refs': 'M6.1', 'fit_model_fast': 'M7.1'}
POOL = {'mode': 'time', 'cap': 1500}
PROFILES = {'legacy': {'flags': (), 'pool': 'time'},
            'reference': {'flags': (), 'pool': 'count'},
            'accelerated': {'flags': ADOPTED, 'pool': 'count'}}
_ACTIVE = ['legacy']


def frozen_runner(script=None):
    """True if the running script is frozen/preregistered (named in a PREREG_*.md, or a confirm/sealed runner)."""
    import re, sys
    script = _os.path.basename(script or (sys.argv[0] if sys.argv and sys.argv[0] else ''))
    if not script.endswith('.py'): return False
    if 'confirm' in script or script.startswith('sealed'): return True
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    for name in _os.listdir(root):
        if name.startswith('PREREG') and name.endswith('.md'):
            with open(_os.path.join(root, name), encoding='utf-8', errors='replace') as f:
                if re.search(r'(?<![\w/])(examples/)?' + re.escape(script) + r'\b', f.read()): return True
    return False


def profile(name=None, extra=()):
    """Select an execution profile (and optionally extra experimental flags). Returns the active profile name."""
    if name is None: return _ACTIVE[0]
    if name not in PROFILES: raise ValueError(f'unknown execution profile {name!r}; choose from {sorted(PROFILES)}')
    p = PROFILES[name]; configure(tuple(p['flags']) + tuple(extra)); POOL['mode'] = p['pool']; _ACTIVE[0] = name
    return name


def dev_default():
    """Profile for NEW development runners: GRAVITAL_PROFILE if set, else 'accelerated'."""
    return _os.environ.get('GRAVITAL_PROFILE', 'accelerated')


def stamp(seed=None, budget=None, **extra):
    """Provenance for a result: source commit (and whether the tree was dirty), profile, enabled mechanisms with
    versions, pool mode and fingerprint, seed, budget, interpreter and platform."""
    import platform, subprocess, sys, time as _t
    from . import search
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    def git(*a):
        try: return subprocess.run(['git', *a], cwd=root, capture_output=True, text=True, timeout=20).stdout.strip()
        except Exception: return None
    status = git('status', '--porcelain', '--untracked-files=no')
    on_flags = sorted(k for k, v in FLAGS.items() if v)
    return {'commit': git('rev-parse', 'HEAD'), 'dirty': bool(status) if status is not None else None, 'profile': _ACTIVE[0],
            'mechanisms': {k: MECH_VERSIONS[k] for k in on_flags}, 'pool': {'mode': POOL['mode'], 'cap': POOL['cap'] if POOL['mode'] == 'count' else None,
            'fingerprint': search.pool_fingerprint()}, 'seed': seed, 'budget': budget, 'python': sys.version.split()[0],
            'platform': platform.platform(), 'utc': _t.strftime('%Y-%m-%dT%H:%M:%SZ', _t.gmtime()), **extra}


def _from_env():
    name = _os.environ.get('GRAVITAL_PROFILE')
    if not name: return
    if frozen_runner():
        import sys
        print(f'[pulsar] GRAVITAL_PROFILE={name} ignored: frozen/preregistered runner stays legacy', file=sys.stderr); return
    profile(name)


configure(())
_from_env()
