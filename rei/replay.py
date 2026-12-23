"""DREAM-1: offline self-generated experience (replay and dreams) for GUIDE-1 (CROSS-1 directive, 2026-12-20).

DreamCoder (Ellis et al., PLDI 2021, arXiv 2006.08381) trains its recognition model Q(program | task) during sleep on
two kinds of self-supervised data: REPLAYS, the best programs found for tasks solved while awake, and FANTASIES, tasks
made by running programs sampled from the learned library on inputs drawn from the empirical input distribution. Its
Algorithm 5 keys every fantasy by its observable behavior and keeps only the shortest program per behavior, so the
model learns one canonical program per behavior (learned symmetry breaking, supplement S4.6). The recognition model is
a "bigram over trees": a distribution over the next routine given the parent routine and the argument index.

This module is REI's version of that sleep data, built only from REI's own acquired knowledge:

  replay           each acquired program (solved experiences in Rei.pool, Rei.solutions, named library entries
                   d_l<hash>, acquired semantic memories) is run on freshly GENERATED valid inputs for its signature;
                   the record carries the examples, the GUIDE-1 property signature of those examples, the operators and
                   abstractions used, the program shape and its bigram events
  dreams           type-compatible compositions of acquired programs and abstractions: q o p (p's output fills q's
                   input) and splices (p applied to one subterm of q); rejected when ill-typed, erroring, constant or
                   near-constant, identity, over-expensive, or behaviorally duplicate (the shortest program per
                   behavior is kept, as in Algorithm 5)
  specializations  a program whose outputs commute with a relabeling of the input's elements (equality-generic: any
                   bijection; order-generic: an order-preserving one) is run on int, char, word and event sequences;
                   all specializations share one `family` id, so the guidance model sees one structure under several
                   surface forms

Constraints honored here (CROSS-1): no language model, no external reference solutions, no authored examples copied
into records (inputs are generated; only value and length RANGES are read from REI's own visible cases), nothing read or
written under sealed or benchmark paths, generated content kept apart (`generated: true`, `authored: false`, its own
output directory, a manifest with hashes and a provenance ledger). Engine files are not modified. The switch ENABLED is
off by default and no solver module imports this file; `generate` refuses to run unless the switch is on or force=True.

Cost. Generation is offline sleep work, outside any solve allowance. Its kernel work (executions, node visits) is
counted and written to the manifest, not charged to a solve.

Interfaces owned elsewhere (adapters below fall back cleanly while those modules are absent):
  GUIDE-1 property signature   rei.guidance.properties.io_signature(inputs, outputs)   (MBX)
  GUIDE-1 training examples    rei.guidance.generate.from_program(program, examples, rng)   (MBX; see to_guide1)
  domain-neutral signature     rei.abstract1.signature(cases)             (const-compose, ABSTRACT-1)
  shared sources               rei.abstract1.sources_of(rei)              (const-compose, ABSTRACT-1)
  base-operator translation    rei.translate.translate(p)                 (STORE-1)
  text operators               rei.lang_str                               (lang-str, LANG-STR / POLY-1)
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import random
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from rei import engine as _engine  # noqa: F401  (engine/ on sys.path)
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import IDENT, dump  # noqa: E402

ENABLED = False
VERSION = 'dream1-v1'
RECORD_SCHEMA = 'dream1-record-v1'
FALLBACK_PROPERTIES = 'dream1-fallback-properties-v0'
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError,
       AttributeError)
REPO = Path(__file__).resolve().parents[1]
DEFAULT_OUT = REPO / 'scratch' / 'dream1'        # gitignored; reporting batches go under experiments/DREAM-1/results/
# Never read or written: sealed material, authored benchmark data, the engine snapshot.
FORBIDDEN = ('d:/automata-eval', str(REPO / 'data').replace('\\', '/').lower(),
             str(REPO / 'benchmarks').replace('\\', '/').lower(), str(REPO / 'engine').replace('\\', '/').lower())

REJECTS = ('type', 'stage_only', 'exec_error', 'too_few_valid', 'constant', 'near_constant', 'identity', 'expensive',
           'size', 'duplicate', 'superseded')


# ---- determinism ---------------------------------------------------------------------------------------------------
def _sha(x):
    return hashlib.sha256((x if isinstance(x, str) else dump(x)).encode()).hexdigest()


def rng(*parts):
    """A Random seeded from a sha256 of the parts (independent of PYTHONHASHSEED and process history)."""
    return random.Random(int(_sha(list(parts))[:16], 16))


SEALED_COMPONENTS = ('automata-eval',)           # refused wherever they appear in a path, on any OS


def _check_path(p):
    raw = str(p).replace('\\', '/').lower()
    s = str(Path(p).resolve()).replace('\\', '/').lower()
    if any(c in SEALED_COMPONENTS for c in raw.split('/') + s.split('/')):
        raise PermissionError(f'DREAM-1 never touches sealed material: {p}')
    if any(x == f or x.startswith(f + '/') for x in (raw, s) for f in FORBIDDEN):
        raise PermissionError(f'DREAM-1 never touches {p}')
    return Path(p)


# ---- program utilities ---------------------------------------------------------------------------------------------
def is_term(p):
    return isinstance(p, list) and bool(p) and isinstance(p[0], str)


def ops_in(p, out=None):
    out = {} if out is None else out
    if is_term(p) and p != IDENT:
        out[p[0]] = out.get(p[0], 0) + 1
        for c in p[1:]:
            ops_in(c, out)
    return out


def depth(p):
    return 1 + max((depth(c) for c in p[1:] if is_term(c)), default=0) if is_term(p) else 0


def size(p):
    return cosmos.size(p)


def higher(op):
    """Higher-order operator (first argument is a body over one element): installed in cosmos.HIGHER, or named h_* /
    e_* (every higher-order name in REI and its peers), so the answer does not depend on the active language context."""
    return op in cosmos.HIGHER or op[:2] in ('h_', 'e_')


def bigrams(p, parent='<start>', arg=0, in_body=False, out=None):
    """DreamCoder's recognition target: (parent routine, child routine, argument index) for every node. The outer input
    is '$x'; the input inside a higher-order body slot (bound to one element) is '$e'."""
    out = [] if out is None else out
    if p == IDENT:
        out.append([parent, '$e' if in_body else '$x', arg]); return out
    if not is_term(p):
        return out
    out.append([parent, p[0], arg])
    hi = higher(p[0])
    for i, c in enumerate(p[1:]):
        bigrams(c, p[0], i, in_body or (hi and i == 0), out)
    return out


def shape(p, names=()):
    """The program's skeleton: H higher-order, L library entry, F first-order, K constant (zero-information unary
    d_k*), x the outer input, e an element input."""
    def go(q, body):
        if q == IDENT:
            return 'e' if body else 'x'
        op = q[0]
        tag = ('H' if higher(op) else 'L' if op in names or op.startswith('d_l') else
               'K' if op.startswith('d_k') and len(op) == 4 else 'F')
        if tag == 'K':
            return 'K'
        hi = higher(op)
        return tag + '(' + ','.join(go(c, body or (hi and i == 0)) for i, c in enumerate(q[1:])) + ')'
    return go(p, False)


def compose(q, p):
    """q o p: p's output fills every outer-input position of q (not inside higher-order body slots)."""
    if q == IDENT:
        return p
    if not is_term(q):
        return q
    if higher(q[0]):
        return [q[0], q[1], *(compose(c, p) for c in q[2:])]
    return [q[0], *(compose(c, p) for c in q[1:])]


def list_slots(q, path=()):
    """Paths of non-input subterms of q outside higher-order body slots (candidate splice points)."""
    if not is_term(q) or q == IDENT:
        return []
    out = [path] if path else []
    hi = higher(q[0])
    for i, c in enumerate(q[1:], 1):
        if hi and i == 1:
            continue
        out += list_slots(c, path + (i,))
    return out


def splice(q, path, p):
    """q with the subterm at `path` replaced by p applied to it."""
    if not path:
        return compose(p, q)
    q = list(q); i = path[0]
    q[i] = splice(q[i], path[1:], p)
    return q


# ---- input generation ----------------------------------------------------------------------------------------------
@dataclass
class Profile:
    """Ranges for generated inputs. Read from REI's own visible cases (ranges only, never values), else defaults."""
    len_lo: int = 0
    len_hi: int = 8
    val_lo: int = -9
    val_hi: int = 20

    @staticmethod
    def from_cases(cases):
        ls, vs = [], []
        for c in cases or []:
            x = c.get('input')
            if isinstance(x, list):
                ls.append(len(x)); vs += [v for v in x if type(v) is int]
            elif type(x) is int:
                vs.append(x)
        if not ls and not vs:
            return Profile()
        p = Profile()
        if ls:
            p.len_lo, p.len_hi = 0, max(2, min(12, max(ls)))
        if vs:
            p.val_lo, p.val_hi = max(-50, min(vs)), min(99, max(max(vs), min(vs) + 4))
        return p


def _int_list(r, pr, n=None):
    n = r.randint(pr.len_lo, pr.len_hi) if n is None else n
    return [r.randint(pr.val_lo, pr.val_hi) for _ in range(n)]


def _edge_lists(r, pr):
    a = _int_list(r, pr, max(3, pr.len_hi // 2))
    return [[], [r.randint(pr.val_lo, pr.val_hi)], sorted(a), sorted(a, reverse=True), a + a[:2],
            [a[0]] * 3 if a else [1, 1, 1]]


GENERATORS = {
    # name: (kind of the input, element kind or None, generator(rng, profile) -> value)
    'list_num': ('list', 'number', lambda r, pr: _int_list(r, pr)),
    'list_nonneg': ('list', 'number', lambda r, pr: [abs(v) for v in _int_list(r, pr)]),
    'list_pairs': ('list', 'list', lambda r, pr: [_int_list(r, pr, 2) for _ in range(r.randint(0, max(1, pr.len_hi // 2)))]),
    'num': ('number', None, lambda r, pr: r.randint(pr.val_lo, pr.val_hi)),
}


def probe_inputs(gen, profile, n, seed):
    """A fixed, deterministic probe set per (generator, profile, seed): edge cases first, then random draws. The same
    probe set is used for every program with this generator, so behaviors are comparable (Algorithm 5's key)."""
    kind, _, g = GENERATORS[gen]
    r = rng('probe', gen, asdict(profile), seed)
    xs = _edge_lists(r, profile) if gen in ('list_num',) else []
    if gen == 'list_nonneg':
        xs = [[abs(v) for v in x] for x in _edge_lists(r, profile)]
    # three value scales in turn (the profile's, 0..99, -50..50): REI's programs carry thresholds and moduli built from
    # constants (d_k3 * d_k5 * d_k2 = 30), so one narrow scale makes many filters constant on the whole probe set
    scales = [profile, Profile(profile.len_lo, profile.len_hi, 0, 99), Profile(profile.len_lo, profile.len_hi, -50, 50)]
    i = 0
    while len(xs) < n:
        xs.append(g(r, scales[i % 3])); i += 1
    seen, out = set(), []
    for x in xs:                                   # distinct inputs only
        if dump(x) not in seen:
            seen.add(dump(x)); out.append(x)
    return out[:n]


# ---- execution -----------------------------------------------------------------------------------------------------
def _language():
    from rei.solver import ab_ctx, language
    st = contextlib.ExitStack()
    st.enter_context(language()); st.enter_context(ab_ctx())
    return st


@contextlib.contextmanager
def installed(deps):
    """Library entries (name -> body) installed as named list -> list operators, as Rei._named does."""
    added = []
    try:
        for n, e in sorted((deps or {}).items()):
            if n not in cosmos.OPS:
                cosmos.OPS[n] = (('list',), 'list', lambda x, e=e: cosmos.execute(e, x, {})); added.append(n)
        yield
    finally:
        for n in added:
            cosmos.OPS.pop(n, None)


class Counter:
    def __init__(self):
        self.executions = 0; self.nodes = 0; self.errors = 0


def run(p, x, counter=None):
    """('ok', output, nodes) or ('err', ExceptionName, nodes): one Python-reference kernel execution."""
    m = {'nodes': 0, 'bytes': 0}
    tok = cosmos._meter.set(m)
    try:
        out = cosmos.execute(p, x, {})
        res = ('ok', out, m['nodes'])
    except ERR as e:
        res = ('err', type(e).__name__, m['nodes'])
    finally:
        cosmos._meter.reset(tok)
    if counter is not None:
        counter.executions += 1; counter.nodes += res[2]; counter.errors += res[0] == 'err'
    return res


def well_typed(p, kind):
    try:
        return cosmos.infer(p, kind, {})
    except ERR:
        return None


# ---- adapters to modules owned by other sessions ------------------------------------------------------------------
def _try(modname):
    try:
        return __import__(modname, fromlist=['_'])
    except ImportError:
        return None


def properties(cases):
    """(version, signature) of the GUIDE-1 property signature of these cases. Uses MBX's rei.guidance.properties when
    importable, else a small BUSTLE-style fallback (values 0 N/A, 1 all true, 2 all false, 3 mixed)."""
    m = _try('rei.guidance.properties')
    if m is not None and hasattr(m, 'io_signature'):          # MBX: io_signature(inputs, outputs); signature(pairs)
        return (getattr(m, 'REGISTRY_VERSION', 'guidance.properties'),
                list(m.io_signature([c['input'] for c in cases], [c['output'] for c in cases])))
    return FALLBACK_PROPERTIES, list(_fallback_properties(cases))


def _same(a, b):
    return dump(a) == dump(b)


def _fallback_properties(cases):
    def lst(v): return isinstance(v, list)
    def num(v): return type(v) in (int, float)
    preds = [
        lambda x, y: lst(y), lambda x, y: num(y), lambda x, y: type(y) is bool, lambda x, y: isinstance(y, str),
        lambda x, y: (len(y) == len(x)) if lst(x) and lst(y) else None,
        lambda x, y: (len(y) < len(x)) if lst(x) and lst(y) else None,
        lambda x, y: (len(y) > len(x)) if lst(x) and lst(y) else None,
        lambda x, y: (len(y) == 0) if lst(y) else None,
        lambda x, y: all(any(_same(e, f) for f in x) for e in y) if lst(x) and lst(y) else None,
        lambda x, y: sorted(map(dump, x)) == sorted(map(dump, y)) if lst(x) and lst(y) else None,
        lambda x, y: _same(y, x[::-1]) if lst(x) and lst(y) else None,
        lambda x, y: (all(a <= b for a, b in zip(y, y[1:])) if all(num(e) for e in y) else None) if lst(y) and len(y) > 1 else None,
        lambda x, y: _same(y, x[:len(y)]) if lst(x) and lst(y) else None,
        lambda x, y: _same(y, x[len(x) - len(y):]) if lst(x) and lst(y) and len(y) <= len(x) else None,
        lambda x, y: (y == len(x)) if lst(x) and num(y) else None,
        lambda x, y: any(_same(y, e) for e in x) if lst(x) and not lst(y) else None,
        lambda x, y: (y > 0) if num(y) else None,
        lambda x, y: (y == 0) if num(y) else None,
        lambda x, y: (len(set(map(dump, y))) == len(y)) if lst(y) else None,
        lambda x, y: (all(num(e) for e in y)) if lst(y) else None,
    ]
    out = []
    for f in preds:
        vals = []
        for c in cases:
            try:
                v = f(c['input'], c['output'])
            except ERR:
                v = None
            if v is not None:
                vals.append(bool(v))
        out.append(0 if not vals else 1 if all(vals) else 2 if not any(vals) else 3)
    return out


def abstract_signature(cases):
    m = _try('rei.abstract1')
    if m is None or not hasattr(m, 'signature'):
        return None
    try:
        s = m.signature(cases)
        return json.loads(dump(s))
    except ERR:
        return None


def translate(p):
    m = _try('rei.translate')
    return m.translate(p) if m is not None else p


# ---- sources -------------------------------------------------------------------------------------------------------
@dataclass
class Source:
    ref: str                         # stable reference: library name, memory id, pool index, ...
    origin: str                      # 'pool' | 'solution' | 'library' | 'memory' | 'schema'
    program: list
    provenance: str = 'acquired'     # 'acquired' | 'taught' | 'transferred'
    cases: list = field(default_factory=list)   # visible cases, used for input ranges only (never copied)


def lib_name(entry):
    from rei.solver import lib_name as ln
    return ln(entry)


def library_of(rei):
    return {lib_name(e): e for e in getattr(rei, 'library', [])}


def closure(program, lib):
    """Library entries a program calls, transitively (name -> body)."""
    from rei.solver import calls
    out, todo = {}, list(calls(program) & set(lib))
    while todo:
        n = todo.pop()
        if n in out:
            continue
        out[n] = lib[n]; todo += list(calls(lib[n]) & set(lib))
    return out


def sources_from_rei(rei, provenance=('acquired',), library=True, memories=True):
    """REI's acquired knowledge, in a deterministic order. With rei.abstract1 importable, its sources_of(rei) (the
    store ABSTRACT-1 reads) contributes too, so both mechanisms see the same experience."""
    out, seen = [], set()

    def add(s):
        k = dump(s.program)
        if is_term(s.program) and k not in seen:
            seen.add(k); out.append(s)
    for i, e in enumerate(getattr(rei, 'pool', []) or []):
        if e.get('program') is not None:
            add(Source(f'pool:{i}', 'pool', e['program'], 'acquired', e.get('cases') or []))
    for i, p in enumerate(getattr(rei, 'solutions', []) or []):
        add(Source(f'solution:{i}', 'solution', p))
    if library:
        for n, e in sorted(library_of(rei).items()):
            add(Source(n, 'library', [n, list(IDENT)]))
    if memories:
        voc = (getattr(rei, 'g', None) and rei.g.state.get('rei', {}).get('vocabulary')) or {}
        for mid in sorted(voc):
            m = voc[mid]
            if not isinstance(m, dict) or m.get('kind') != 'executable-concept':
                continue
            if m.get('provenance', 'acquired') not in provenance:
                continue
            prog = (m.get('payload') or {}).get('program')
            if prog is not None:
                add(Source(mid, 'memory', prog, m.get('provenance', 'acquired')))
    a1 = _try('rei.abstract1')
    if a1 is not None and hasattr(a1, 'sources_of'):
        try:
            for i, s in enumerate(a1.sources_of(rei)):
                prog = s.get('program') if isinstance(s, dict) else None
                if prog is not None:
                    add(Source(f'abstract1:{i}', 'pool', prog, s.get('provenance', 'acquired'), s.get('cases') or []))
        except ERR:
            pass
    return out


def load_rei(path):
    """An REI object from a pickle (rei.intervene captures store the pickled REI) or from a lineage directory (read-only:
    a persistent Rei that is never committed)."""
    p = _check_path(path)
    if p.is_dir():
        from rei.solver import Rei
        return Rei(persistent=True, lineage=str(p))
    import pickle
    return pickle.loads(p.read_bytes())


# ---- evaluation of one program -------------------------------------------------------------------------------------
@dataclass
class Config:
    seed: int = 0
    n_probe: int = 24                # inputs per probe set (behavior key)
    n_examples: int = 8              # examples recorded per record (a seeded subset of the valid probe outputs)
    min_valid: int = 6               # valid executions needed on the probe set
    max_err_frac: float = 0.5        # more errors than this fraction of the probe set: rejected
    max_mode_frac: float = 0.75      # the most common output on more than this fraction of valid inputs: near-constant
    max_size: int = 40               # program nodes (named calls count 1, as the library prior does)
    max_nodes_per_exec: int = 200    # mean kernel nodes per execution
    dreams: int = 2000               # candidate dreams examined per round (root compositions and splices)
    splice_frac: float = 0.3         # share of candidates that are splices
    depth3: bool = False             # a second round in which surviving dreams are parents too
    specialize: bool = True
    domains: tuple = ('number', 'char', 'word', 'event')
    provenance: tuple = ('acquired',)
    library: bool = True
    memories: bool = True
    generators: tuple = ('list_num', 'list_nonneg', 'list_pairs', 'num')


def _choose_generator(p, profile, cfg, counter):
    """The generator under which p is well typed and executes on the most probe inputs (ties: generator order)."""
    best = None
    for gen in cfg.generators:
        kind = GENERATORS[gen][0]
        if well_typed(p, kind) is None:
            continue
        xs = probe_inputs(gen, profile, cfg.n_probe, cfg.seed)
        res = [run(p, x, counter) for x in xs]
        ok = sum(r[0] == 'ok' for r in res)
        if best is None or ok > best[0]:
            best = (ok, gen, xs, res)
    return best


def near_constant(outs, cfg):
    counts = {}
    for o in outs:
        counts[dump(o)] = counts.get(dump(o), 0) + 1
    return max(counts.values()) > cfg.max_mode_frac * len(outs)


def evaluate(p, deps, profile, cfg, counter, lenient=False):
    """Validity checks for one program. Returns (None, info) on success or (reason, None). `lenient` (replays: REI's
    own solutions) skips the near-constant rule; their examples are still chosen output-diverse."""
    try:
        n = size(p)
    except ERR:
        return 'size', None
    if n > cfg.max_size:
        return 'size', None
    with installed(deps):
        best = _choose_generator(p, profile, cfg, counter)
        if best is None:
            return 'type', None
        ok, gen, xs, res = best
        if ok < cfg.min_valid:
            return ('exec_error' if ok == 0 else 'too_few_valid'), None
        if (len(xs) - ok) > cfg.max_err_frac * len(xs):
            return 'exec_error', None
        outs = [r[1] for r in res if r[0] == 'ok']
        if len({dump(o) for o in outs}) == 1:
            return 'constant', None
        if not lenient and near_constant(outs, cfg):
            return 'near_constant', None
        if all(r[0] == 'ok' and _same(r[1], x) for r, x in zip(res, xs)):
            return 'identity', None
        nodes = sum(r[2] for r in res) / len(res)
        if nodes > cfg.max_nodes_per_exec:
            return 'expensive', None
        behavior = _sha([gen, [dump(r[1]) if r[0] == 'ok' else '!' + r[1] for r in res]])
    return None, {'gen': gen, 'xs': xs, 'res': res, 'behavior': behavior, 'size': n, 'nodes': nodes}


def _diverse(pairs, n, r):
    """n of the (input, output) pairs, output-diverse first: one per distinct output in seeded order, round-robin,
    then returned in probe order."""
    groups = {}
    for i, (_, y) in enumerate(pairs):
        groups.setdefault(dump(y), []).append(i)
    order = sorted(groups); r.shuffle(order)
    for g in order:
        r.shuffle(groups[g])
    idx = []
    while len(idx) < min(n, len(pairs)):
        for g in order:
            if groups[g] and len(idx) < n:
                idx.append(groups[g].pop())
    return [pairs[i] for i in sorted(idx)]


def _examples(info, cfg, key):
    pairs = [(x, r[1]) for x, r in zip(info['xs'], info['res']) if r[0] == 'ok']
    return [{'input': x, 'output': y} for x, y in _diverse(pairs, cfg.n_examples, rng('examples', key, cfg.seed))]


def _elem_kind(vals):
    ks = {cosmos.kind(e) for v in vals if isinstance(v, list) for e in v}
    return ks.pop() if len(ks) == 1 else ('mixed' if ks else None)


def make_record(kind, p, deps, info, cfg, origin, family=None, examples=None):
    ex = examples if examples is not None else _examples(info, cfg, dump(p))
    pv, props = properties(ex)
    ins = [c['input'] for c in ex]; outs = [c['output'] for c in ex]
    rid = _sha([kind, p, ex])[:16]
    return {
        'schema': RECORD_SCHEMA, 'version': VERSION, 'kind': kind, 'generated': True, 'authored': False, 'id': rid,
        'program': p, 'canonical': None, 'deps': deps,
        'type': {'in': cosmos.kind(ins[0]), 'out': cosmos.kind(outs[0]), 'elem_in': _elem_kind(ins),
                 'elem_out': _elem_kind(outs), 'generator': info.get('gen')},
        'examples': ex, 'properties': props, 'properties_version': pv, 'abstract_sig': abstract_signature(ex),
        'ops': ops_in(p), 'abstractions': sorted(deps), 'shape': shape(p, deps), 'bigrams': bigrams(p),
        'size': info['size'], 'depth': depth(p), 'nodes_exec': info['nodes'], 'behavior': info['behavior'],
        'origin': origin, 'family': family, 'genericity': None,
    }


# ---- cross-type specializations ------------------------------------------------------------------------------------
EVENTS = ('up', 'down', 'left', 'right', 'tick', 'reset', 'open', 'close', 'push', 'pop', 'start', 'stop', 'on', 'off',
          'read', 'write', 'enter', 'leave', 'grant', 'deny', 'ping', 'pong', 'lock', 'unlock', 'save', 'load')


def _domain_map(domain, values, r, order):
    """A bijection from the probe's element values to `domain`; order-preserving when `order` (chars and words keep
    the numeric order lexicographically, so dump-ordered sorting agrees)."""
    vs = sorted(set(values))
    if domain == 'number':
        tgt = sorted(r.sample(range(100, 1000), len(vs)))
    elif domain == 'char':
        if len(vs) > 26:
            return None
        tgt = [chr(ord('a') + i) for i in sorted(r.sample(range(26), len(vs)))]
    elif domain == 'word':
        tgt = ['w%03d' % i for i in sorted(r.sample(range(100, 1000), len(vs)))]
    elif domain == 'event':
        if len(vs) > len(EVENTS):
            return None
        tgt = sorted(r.sample(EVENTS, len(vs)))
    else:
        raise ValueError(f'unknown domain {domain}')
    if not order:
        r.shuffle(tgt)
    return dict(zip(vs, tgt))


def _relabel(v, g):
    if isinstance(v, list):
        return [_relabel(e, g) for e in v]
    if type(v) is int and v in g:
        return g[v]
    return v


def genericity_inputs(cfg, n=None):
    """Probe inputs for the genericity test: element values in 100..199, disjoint from lengths, indices and the d_k
    constants, so a numeric output that is not an element is never mistaken for one."""
    r = rng('generic', cfg.seed)
    xs = [[], [r.randint(100, 199)]]
    while len(xs) < (n or cfg.n_probe):
        k = r.randint(2, 8); pool = r.sample(range(100, 200), r.randint(2, k))
        xs.append([r.choice(pool) for _ in range(k)])
    return xs


def genericity(p, deps, cfg, counter):
    """'equality' if p commutes with arbitrary relabelings of the elements on the probe set, 'order' if only with
    order-preserving ones, else None. Checked in the integer domain; specialize() re-checks each target domain."""
    xs = genericity_inputs(cfg)
    with installed(deps):
        base = [run(p, x, counter) for x in xs]
        if sum(b[0] == 'ok' for b in base) < cfg.min_valid:
            return None
        level = None
        for order in (True, False):
            good = True
            for t in range(2):
                for x, b in zip(xs, base):
                    if b[0] != 'ok':
                        continue
                    g = _domain_map('number', x, rng('gmap', dump(x), order, t, cfg.seed), order)
                    r2 = run(p, _relabel(x, g), counter)
                    if r2[0] != 'ok' or not _same(r2[1], _relabel(b[1], g)):
                        good = False; break
                if not good:
                    break
            if not good:
                break
            level = 'order' if order else 'equality'
    return level


def specialize(p, deps, cfg, counter, family, level, origin):
    """Records of p on each target element domain where the relabeling commutes on every valid probe input."""
    xs = genericity_inputs(cfg)
    out = []
    with installed(deps):
        base = [(x, run(p, x, counter)) for x in xs]
        base = [(x, b) for x, b in base if b[0] == 'ok']
        for dom in cfg.domains:
            order = level == 'order'
            if dom == 'event' and order:
                continue                          # events are unordered symbols: equality-generic programs only
            exs, nodes = [], 0
            for x, b in base:
                g = _domain_map(dom, x, rng('spec', dom, dump(x), cfg.seed), order)
                if g is None:
                    exs = None; break
                x2 = _relabel(x, g); r2 = run(p, x2, counter); nodes += r2[2]
                if r2[0] != 'ok' or not _same(r2[1], _relabel(b[1], g)):
                    exs = None; break
                exs.append({'input': x2, 'output': r2[1]})
            if not exs or len(exs) < cfg.min_valid or near_constant([e['output'] for e in exs], cfg):
                continue
            ex = [{'input': x, 'output': y} for x, y in _diverse([(e['input'], e['output']) for e in exs],
                                                                cfg.n_examples, rng('spex', dom, dump(p), cfg.seed))]
            info = {'size': size(p), 'nodes': nodes / max(1, len(base)), 'gen': f'generic:{dom}',
                    'behavior': _sha(['generic', dom, [dump(e['output']) for e in exs]])}
            rec = make_record('specialization', p, deps, info, cfg, dict(origin, domain=dom),
                              family=family, examples=ex)
            rec['genericity'] = level
            out.append(rec)
    return out


# ---- the generator -------------------------------------------------------------------------------------------------
class Batch:
    def __init__(self, cfg):
        self.cfg = cfg; self.counter = Counter()
        self.records, self.by_behavior = [], {}
        self.rejects = {k: {} for k in ('replay', 'dream', 'specialization')}
        self.valid = []                               # (record, deps) usable as dream parents

    def reject(self, kind, reason):
        self.rejects[kind][reason] = self.rejects[kind].get(reason, 0) + 1

    @staticmethod
    def _key(p):
        return (size(p), dump(p))

    def admit(self, rec, kind):
        """Algorithm 5: one record per behavior, the shortest program wins (ties by dump order). Replays always stay
        (they are REI's actual solutions) and record the shortest equivalent program seen as `canonical`."""
        b = rec['behavior']; old = self.by_behavior.get(b)
        if old is None:
            self.by_behavior[b] = rec; self.records.append(rec); return True
        better = self._key(rec['program']) < self._key(old['program'])
        if old['kind'] == 'replay':                   # replays come first; an equivalent shorter program is noted
            if better and (old['canonical'] is None or self._key(rec['program']) < self._key(old['canonical'])):
                old['canonical'] = rec['program']
            self.reject(kind, 'duplicate'); return False
        if not better:                                # old is a dream at least as short
            self.reject(kind, 'duplicate'); return False
        self.records = [r for r in self.records if r is not old]
        self.reject(old['kind'], 'superseded')
        self.by_behavior[b] = rec; self.records.append(rec)
        return True


def _profile_for(sources):
    cases = [c for s in sources for c in s.cases]
    return Profile.from_cases(cases)


def generate(rei=None, sources=None, cfg=None, out_dir=None, force=False, lib=None, note=None):
    """Run one DREAM-1 batch. `rei` (an REI object) or `sources` (a list of Source; then `lib` maps library names to
    bodies). Writes records.jsonl and manifest.json under out_dir (default scratch/dream1/<batch id>) and appends to the
    provenance ledger. Returns the manifest."""
    if not (ENABLED or force):
        raise RuntimeError('DREAM-1 is off (rei.replay.ENABLED = False); pass force=True for an explicit run')
    cfg = cfg or Config()
    t0 = time.perf_counter()
    if sources is None:
        sources = sources_from_rei(rei, cfg.provenance, cfg.library, cfg.memories)
        lib = library_of(rei)
    lib = lib or {}
    profile = _profile_for(sources)
    B = Batch(cfg)
    with _language():
        # 1. replays
        for s in sources:
            p = translate(s.program)
            if p is None:
                B.reject('replay', 'stage_only'); continue
            deps = closure(p, lib)
            why, info = evaluate(p, deps, profile, cfg, B.counter, lenient=True)
            if why:
                B.reject('replay', why); continue
            rec = make_record('replay', p, deps, info, cfg, {'source': s.origin, 'ref': s.ref,
                                                             'provenance': s.provenance})
            if B.admit(rec, 'replay'):
                B.valid.append((rec, deps))
        # 2. dreams (with cfg.depth3, a second round in which surviving dreams are parents too)
        parents = sorted(B.valid, key=lambda t: (t[0]['size'], dump(t[0]['program'])))
        for rnd in range(2 if cfg.depth3 else 1):
            r = rng('dreams', cfg.seed, rnd, [t[0]['id'] for t in parents])
            born = []
            for op, q, p, path in _dream_candidates(parents, cfg, r):
                prog = compose(q[0]['program'], p[0]['program']) if op == 'compose' else \
                    splice(q[0]['program'], path, p[0]['program'])
                deps = dict(sorted({**q[1], **p[1]}.items()))
                why, info = evaluate(prog, deps, profile, cfg, B.counter)
                if why:
                    B.reject('dream', why); continue
                rec = make_record('dream', prog, deps, info, cfg, {'source': 'dream', 'op': op, 'round': rnd,
                                                                   'parents': [q[0]['id'], p[0]['id']],
                                                                   'path': list(path) if path else None})
                if B.admit(rec, 'dream'):
                    born.append((rec, deps))
            live = {id(x) for x in B.records}
            parents = sorted(parents + [t for t in born if id(t[0]) in live],
                             key=lambda t: (t[0]['size'], dump(t[0]['program'])))
        # 3. cross-type specializations of generic programs (replays and surviving dreams)
        if cfg.specialize:
            base = [rec for rec in B.records if rec['kind'] in ('replay', 'dream')]
            for rec in base:
                level = genericity(rec['program'], rec['deps'], cfg, B.counter)
                rec['genericity'] = level
                if level is None:
                    continue
                fam = 'fam-' + rec['behavior'][:12]
                rec['family'] = fam
                specs = specialize(rec['program'], rec['deps'], cfg, B.counter, fam, level,
                                   {'source': 'specialization', 'parents': [rec['id']]})
                if not specs:
                    B.reject('specialization', 'no_domain')
                B.records += specs
    return _write(B, sources, lib, out_dir, t0, note)


def _dream_candidates(parents, cfg, r):
    """Seeded candidates: root compositions q o p over ordered pairs (sampled when there are more than the budget),
    plus splices of p into a subterm of q. Type compatibility is checked by evaluate()."""
    n = len(parents)
    if n < 1:
        return []
    n_splice = int(cfg.dreams * cfg.splice_frac); n_comp = cfg.dreams - n_splice
    pairs = [(i, j) for i in range(n) for j in range(n)]          # q o q included (tail o tail)
    pick = pairs if len(pairs) <= n_comp else r.sample(pairs, n_comp)
    out = [('compose', parents[i], parents[j], None) for i, j in sorted(pick)]
    sp = []
    for i, j in pairs:
        for path in list_slots(parents[i][0]['program']):
            sp.append((i, j, path))
    pick = sp if len(sp) <= n_splice else r.sample(sp, n_splice)
    out += [('splice', parents[i], parents[j], path) for i, j, path in sorted(pick)]
    return out


def _git_sha():
    try:
        return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=REPO, capture_output=True, text=True,
                              timeout=10).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def fingerprint(sources, lib):
    return _sha({'sources': sorted(dump(s.program) for s in sources), 'library': sorted(dump(e) for e in lib.values())})


def _write_text(path, text):
    """Write UTF-8 with LF line ends, via a temporary file renamed into place (a failed write leaves no empty file)."""
    tmp = Path(str(path) + '.tmp')
    with open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    tmp.replace(path)


def _write(B, sources, lib, out_dir, t0, note):
    recs = sorted(B.records, key=lambda r: (r['kind'], r['id']))
    body = ''.join(json.dumps(r, sort_keys=True, ensure_ascii=False) + '\n' for r in recs)
    data_sha = _sha(body)
    batch = f"{VERSION}-{data_sha[:12]}"
    out = _check_path(Path(out_dir) if out_dir else DEFAULT_OUT / batch)
    out.mkdir(parents=True, exist_ok=True)
    _write_text(out / 'records.jsonl', body)
    kinds = {}
    for rr in recs:
        kinds[rr['kind']] = kinds.get(rr['kind'], 0) + 1
    fams = {rr['family'] for rr in recs if rr.get('family')}
    man = {'schema': 'dream1-manifest-v1', 'version': VERSION, 'batch': batch, 'generated': True, 'authored': False,
           'git': _git_sha(), 'config': asdict(B.cfg), 'source_fingerprint': fingerprint(sources, lib),
           'sources': len(sources), 'library': len(lib), 'records': len(recs), 'by_kind': kinds,
           'families': len(fams), 'rejects': B.rejects,
           'properties_version': recs[0]['properties_version'] if recs else None,
           'work': {'executions': B.counter.executions, 'nodes': B.counter.nodes, 'errors': B.counter.errors,
                    'charged_to_solves': False},
           'files': {'records.jsonl': data_sha}, 'note': note}
    text = json.dumps(man, indent=1, sort_keys=True) + '\n'
    _write_text(out / 'manifest.json', text)
    man['manifest_sha256'] = _sha(text)
    man['path'] = str(out)
    man['wall_seconds'] = round(time.perf_counter() - t0, 3)       # reported, not hashed (not deterministic)
    ledger(out.parent, {'event': 'batch', 'batch': batch, 'manifest_sha256': man['manifest_sha256'],
                        'records_sha256': data_sha, 'source_fingerprint': man['source_fingerprint'], 'git': man['git'],
                        'wall_seconds': man['wall_seconds']})
    return man


# ---- provenance and the trainer's side -----------------------------------------------------------------------------
def ledger(root, entry):
    root = _check_path(root); root.mkdir(parents=True, exist_ok=True)
    with open(root / 'ledger.jsonl', 'a', encoding='utf-8', newline='') as f:
        f.write(json.dumps(dict(entry, at=time.strftime('%Y-%m-%dT%H:%M:%S')), sort_keys=True) + '\n')


def register_model(model_id, manifests, trainer_version, root=None, metrics=None):
    """For GUIDE-1's trainer: one ledger line per model version, citing the dataset manifests it trained on."""
    entries = []
    for m in manifests:
        m = Path(m)
        entries.append({'manifest': str(m), 'sha256': _sha(m.read_text(encoding='utf-8'))})
    ledger(root or DEFAULT_OUT, {'event': 'model', 'model_id': model_id, 'trainer_version': trainer_version,
                                 'datasets': entries, 'metrics': metrics})


def read_records(path, kinds=None):
    """Records of a batch (path to records.jsonl or its directory). Refuses records not marked generated."""
    p = Path(path)
    p = p / 'records.jsonl' if p.is_dir() else p
    with open(p, encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            if r.get('schema') != RECORD_SCHEMA or not r.get('generated') or r.get('authored'):
                raise ValueError(f'not a DREAM-1 generated record: {r.get("id")}')
            if kinds is None or r['kind'] in kinds:
                yield r


def training_examples(path, kinds=None):
    """(task view, target) pairs for GUIDE-1: the task view is what a solve would see (examples and their property
    signature); the target is the MDL program with its bigram events, operators, abstractions and shape."""
    for r in read_records(path, kinds):
        tgt = r['canonical'] or r['program']
        yield ({'cases': r['examples'], 'properties': r['properties'], 'properties_version': r['properties_version'],
                'abstract_sig': r['abstract_sig'], 'type': r['type']},
               {'program': tgt, 'bigrams': bigrams(tgt) if r['canonical'] else r['bigrams'],
                'ops': ops_in(tgt), 'abstractions': r['abstractions'], 'shape': r['shape'] if not r['canonical']
                else shape(tgt, r['deps']), 'kind': r['kind'], 'family': r['family'], 'id': r['id']})


def to_guide1(path, seed=0, kinds=None, n_negatives=1, max_candidates=4000):
    """GUIDE-1 training examples ('guide1-example-v1', MBX's rei.guidance.generate.from_program) from a DREAM-1 batch.
    from_program executes the record's sub-expressions; library calls and language v2 operators need REI's language
    context and the record's library closure installed, which this wrapper provides. Provenance links every example to
    its DREAM-1 record (id, kind, family, generation origin) and the batch's records.jsonl hash."""
    from rei.guidance import generate as G
    p = Path(path); p = p / 'records.jsonl' if p.is_dir() else p
    data_sha = _sha(p.read_text(encoding='utf-8'))
    out = []
    with _language():
        for r in read_records(p, kinds):
            g = rng('guide1', r['id'], seed)
            with installed(r['deps']):
                prog = r['canonical'] or r['program']
                prov = {'dream1': r['id'], 'kind': r['kind'], 'family': r['family'], 'origin': r['origin'],
                        'records_sha256': data_sha, 'generated': True, 'authored': False}
                try:
                    out += G.from_program(prog, r['examples'], g, n_negatives=n_negatives,
                                          max_candidates=max_candidates, source='dream1-' + r['kind'], provenance=prov)
                except ERR:
                    continue
    return out
