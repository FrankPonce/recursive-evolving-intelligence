"""NEURO-C2: a CrossBeam-style learned operand-selection specialist (COMPASS-1 item B, 2026-12-21). Default OFF.

Adapted algorithms (pure-Python reimplementations, no code copied; third_party/README.md has the pinned commit):
  CrossBeam (Shi et al., ICLR 2022; github.com/google-research/crossbeam @ c43cb52, Apache-2.0)
    - crossbeam/algorithm/synthesis.py   the bottom-up loop: per operator, propose K argument tuples from the value set,
                                         execute, keep new values (semantic deduplication), stop on the target; on-policy
                                         training: when the ground-truth tuple of the generating program is missing from
                                         the proposals, it is constructed from the trace and added as the positive
    - crossbeam/algorithm/beam_search.py sequential scoring of argument positions with type masks (invalid values -inf)
    - crossbeam/unique_randomizer/unique_randomizer.py   sampling of argument tuples WITHOUT replacement: a trie of
                                         unsampled probability mass, propagated upward when a tuple is completed
REI's contributions: the value pool is REI's (rei/value_pool.py: native bulk export of property signatures and value
encodings, or the same interface from a Python enumerator); features are BUSTLE-style property bits plus encoding
equality, so scoring needs no per-value Python callback in native mode; the model is a per-(operator, position) linear
pointer scorer trained with numpy offline and evaluated in plain Python; every score and every proposal is charged
under rei/work.py; behavioural duplicates are tracked apart from syntactic ones; the specialist runs only AFTER REI's
ordinary solver (exact inverse witnesses, COMPOSE's complements, MH2V's selection all come first) on the remaining
share of the allowance.

Operators (multi-argument, where Cartesian enumeration is expensive): concat; element-wise combinations of two lists
(base-language e_mapi over zip with + / b-a / a-b / * / max / min / mod); number arithmetic (add, subtract, d_mul, d_mod,
d_fdiv); list x number (d_take, d_drop, d_snoc, d_nth) and number x list (d_cons); comparisons (d_gt, equal) and
conditional selection (d_ifl, d_ifn). Higher-order bodies are a follow-up (bodies are not pool values).
"""
from __future__ import annotations

import contextlib
import json
import math
import os
import random
from pathlib import Path

from rei import engine as _engine  # noqa: F401
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from rei import native_run, native_text  # noqa: E402

X = ['input']
SWITCHES = {'S': False, 'placement': 'unused', 'seed': 'task'}   # seed 'task': per-task sampling seed; 'count': the old one
# placement 'unused' (v2, default): REI's ordinary solve runs on the FULL allowance, charged exactly as without NEURO-C2;
# the specialist runs only when it returned no program, on whatever allowance it left unused (run 1: failing default
# solves typically stop at 80-87 % of the allowance). 'split' (v1, run 1): the ordinary solve on (1 - SHARE) of the
# allowance first; that shrank every stage's share and moved results both ways (RESULT1.md).
SHARE = 0.10               # the specialist's share: REI's ordinary solve gets the rest first
K = 10                     # tuples per operator per round (CrossBeam k)
LAMBDA = 10                # at most LAMBDA * K samples per operator per round (UniqueRandomizer tries)
MAX_ROUNDS = 3
MAX_POOL = 400             # values kept from the enumerator (smallest first) plus discovered ones
SCORES_PER_UNIT = 10       # work charge: one visits_logical unit per this many pointer scores
MODEL_PATH = Path(__file__).resolve().parent / 'neuro_c2_model.json'
FEATURE_VERSION = 'nc2-feat-v2'
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
LAST = None
STATS = {'solves': 0, 'stage_runs': 0, 'found': 0, 'proposals': 0, 'new_values': 0, 'behavioural_dups': 0,
         'syntactic_dups': 0, 'scores': 0}

ROW = ['d_tail', ['flatten', X]]


def _rowbody(b):
    return cosmos.substitute(b, ROW)


# name -> (argument kinds, builder(args) -> program, output kind)
COMB = {'add': ['sum', X], 'rsub': ['d_head', ['delta', X]], 'sub': ['subtract', ['d_head', X], ['d_last', X]],
        'mul': ['d_product', X], 'max': ['d_max', X], 'min': ['d_min', X], 'mod': ['d_mod', ['d_head', X], ['d_last', X]]}
OPERATORS = {'concat': (('list', 'list'), lambda a: ['concat', a[0], a[1]], 'list')}
for _n, _b in COMB.items():
    OPERATORS['zip_' + _n] = (('list', 'list'), (lambda b: lambda a: ['e_mapi', _rowbody(b), ['zip', a[0], a[1]]])(_b), 'list')
for _o in ('add', 'subtract', 'd_mul', 'd_mod', 'd_fdiv'):
    OPERATORS[_o] = (('number', 'number'), (lambda o: lambda a: [o, a[0], a[1]])(_o), 'number')
OPERATORS.update({
    'd_take': (('list', 'number'), lambda a: ['d_take', a[0], a[1]], 'list'),
    'd_drop': (('list', 'number'), lambda a: ['d_drop', a[0], a[1]], 'list'),
    'd_snoc': (('list', 'number'), lambda a: ['d_snoc', a[0], a[1]], 'list'),
    'd_cons': (('number', 'list'), lambda a: ['d_cons', a[0], a[1]], 'list'),
    'd_nth': (('list', 'number'), lambda a: ['d_nth', a[0], a[1]], 'number'),
    'd_gt': (('number', 'number'), lambda a: ['d_gt', a[0], a[1]], 'bool'),
    'equal': (('number', 'number'), lambda a: ['equal', a[0], a[1]], 'bool'),
    'd_ifl': (('bool', 'list', 'list'), lambda a: ['d_ifl', a[0], a[1], a[2]], 'list'),
    'd_ifn': (('bool', 'number', 'number'), lambda a: ['d_ifn', a[0], a[1], a[2]], 'number'),
})
OP_NAMES = tuple(sorted(OPERATORS))


# ---- the value pool ----------------------------------------------------------------------------------------------------
def _kind(vals):
    ks = set()
    for v in vals:
        if v is None:
            return None
        ks.add('bool' if type(v) is bool else ('number' if type(v) in (int, float) else ('list' if isinstance(v, list) else 'other')))
    return ks.pop() if len(ks) == 1 else None


class Pool:
    """REI's value pool with the rei/value_pool.ValuePool fields this specialist reads (n, m, signatures, encoding(i, j),
    kinds, levels, programs()) plus the values themselves (needed to verify and to continue the bottom-up loop).
    Built from (program, per-input values) entries; property bytes are rei.value_pool.props_py (the Python reference of
    the native pool.rs signatures) and encodings are canonical dumps (equal bytes <=> equal values, as natively)."""

    def __init__(self, entries, targets):
        from rei.value_pool import props_py
        self.targets = targets
        self.m = len(targets)
        self.progs, self.values, self.kinds, self.levels, self.enc, self.sig = [], [], [], [], [], []
        self.index = {}                                   # behaviour (tuple of encodings) -> entry
        self._props = props_py
        for p, vals, lvl in entries:
            self.add(p, vals, lvl, props_py)

    @property
    def n(self):
        return len(self.progs)

    def add(self, p, vals, lvl, props=None):
        props = props or self._props
        k = _kind(vals)
        if k is None:
            return None
        enc = tuple(dump(v) for v in vals)
        if enc in self.index:
            return None
        self.index[enc] = len(self.progs)
        self.progs.append(p); self.values.append(vals); self.kinds.append(k); self.levels.append(lvl); self.enc.append(enc)
        sig = native_text.PROP_BYTES(vals, self.targets) if native_text.PROP_BYTES is not None and props is self._props else None
        self.sig.append(bytes(props(v, t) for v, t in zip(vals, self.targets)) if sig is None else sig)
        return len(self.progs) - 1

    def encoding(self, i, j):
        return self.enc[i][j].encode()

    def signature(self, i):
        return self.sig[i]

    def programs(self):
        return self.progs


def smallest(progs, cap, end=None):
    """sorted(progs, key=(size, dump))[:cap], the text written only for programs that can be among them; None once `end` (rei.stage_pools.real_deadline) is past"""
    from rei import stage_pools
    sizes = []
    for i in range(0, len(progs), 4096):
        if stage_pools.left(end) == 0.0: return None
        sizes += [cosmos.size(p) for p in progs[i:i + 4096]]
    if cap < len(progs):
        last = sorted(sizes)[max(cap, 1) - 1]; keep = [(k, p) for k, p in zip(sizes, progs) if k <= last]
    else: keep = list(zip(sizes, progs))
    if stage_pools.left(end) == 0.0: return None
    return [p for _, p in sorted(keep, key=lambda t: (t[0], dump(t[1])))[:cap]]


TABLE_S = 3e-6             # real time to build the behaviour table, per program tried (about 1.6 us measured): nothing can stop it once begun


def pool_from_enumerator(e, xs, ys, cap=MAX_POOL, end=None):
    """Pool entries from an enumerator's behaviour table (the native ValuePool export where available). None if the real time until `end` is too short."""
    from exnihilo import backward
    from rei import stage_pools
    if end is not None and stage_pools.left(end) <= TABLE_S * len(e.trials): return None
    try:
        if hasattr(e, 'backward_table'): raise ValueError    # NativeEnumerator: its table below, equal to the Python one, entry for entry
        from rei.value_pool import ValuePool
        vp = ValuePool.of(e, programs=True)                       # native bulk export (one call)
        progs = vp.programs()
    except Exception:  # noqa: BLE001  (Python enumerator: the same entries from its behaviour table)
        progs = None
    if progs is None:
        tab, _, _ = backward.build_table(e)
        progs = list(tab.values())
    progs = smallest(progs, cap, end)
    if progs is None: return None
    ents = []
    for p in progs:
        try:
            vals = native_run.run_all(cosmos.execute, p, xs)
        except ERR:
            continue
        ents.append((p, vals, 0))
    for x0 in (X,):
        try:
            ents.insert(0, (x0, list(xs), 0))
        except Exception:  # noqa: BLE001
            pass
    for c in range(0, 4):                                         # small constants (digit operators)
        q = [f'd_k{c}', X]
        try:
            ents.append((q, native_run.run_all(cosmos.execute, q, xs), 0))
        except ERR:
            pass
    return Pool(ents, ys)


# ---- features and the model --------------------------------------------------------------------------------------------
N_PROPS = 8
KINDS = ('list', 'number', 'bool')


def _target_relations(vals, targets):
    """v2: per value, fractions of inputs where it is a prefix / suffix of the target list, shorter than it, and
    element-wise <= / >= / == the target on aligned positions (cheap, once per value; what concat, max / min and the
    element-wise combinations need)"""
    m = max(1, len(targets)); pre = suf = sh = le = ge = eq = 0.0
    for v, t in zip(vals, targets):
        if isinstance(v, list) and isinstance(t, list):
            if len(v) <= len(t) and dump(t[:len(v)]) == dump(v): pre += 1
            if len(v) <= len(t) and (not v or dump(t[len(t) - len(v):]) == dump(v)): suf += 1
            if len(v) < len(t): sh += 1
            pairs = [(a, b) for a, b in zip(v, t) if type(a) in (int, float) and type(b) in (int, float)]
            if pairs and len(v) == len(t):
                le += all(a <= b for a, b in pairs); ge += all(a >= b for a, b in pairs)
                eq += sum(a == b for a, b in pairs) / len(pairs)
    return [pre / m, suf / m, sh / m, le / m, ge / m, eq / m]


def value_features(pool, i):
    """property-bit means over inputs (8), kind one-hot (3), size and level (2), bias (1), target relations (6): 20"""
    sig = pool.signature(i); m = max(1, len(sig))
    f = [sum((b >> k) & 1 for b in sig) / m for k in range(N_PROPS)]
    f += [1.0 if pool.kinds[i] == k else 0.0 for k in KINDS]
    try:
        f += [min(cosmos.size(pool.progs[i]), 20) / 20.0, min(pool.levels[i], 5) / 5.0, 1.0]
    except ValueError:
        f += [1.0, min(pool.levels[i], 5) / 5.0, 1.0]
    return f + _target_relations(pool.values[i], pool.targets)


def pair_features(pool, i, j):
    """same value on every input, same kind, both length-equal to the targets, both in the targets (4)"""
    si, sj = pool.signature(i), pool.signature(j)
    L = 1 << 3; IN = 1 << 5
    return [1.0 if pool.enc[i] == pool.enc[j] else 0.0, 1.0 if pool.kinds[i] == pool.kinds[j] else 0.0,
            sum(1 for a, b in zip(si, sj) if a & L and b & L) / max(1, len(si)),
            sum(1 for a, b in zip(si, sj) if a & IN and b & IN) / max(1, len(si))]


N_V, N_P = 20, 4
_MODEL = [None, None]


def load(path=None):
    path = str(path or MODEL_PATH)
    if _MODEL[0] == path:
        return _MODEL[1]
    try:
        m = json.loads(Path(path).read_text(encoding='utf-8'))
        if m.get('feature_version') != FEATURE_VERSION:
            m = None
    except (OSError, ValueError):
        m = None
    _MODEL[0], _MODEL[1] = path, m
    return m


def weights(model, op, pos):
    w = (model or {}).get('w', {}).get(f'{op}/{pos}')
    if w is None:
        return [0.0] * (N_V + (N_P if pos else 0))
    return w


def _charge(k, n=1):
    from rei import work
    m = work.active()
    if m is not None and n:
        m.charge(k, n)


def position_logits(pool, op, pos, prefix, model, vf):
    """masked log-scores of every pool value for argument `pos` of `op` given the chosen prefix"""
    kinds = OPERATORS[op][0]
    w = weights(model, op, pos)
    out = []
    for i in range(pool.n):
        if pool.kinds[i] != kinds[pos]:
            out.append(-math.inf); continue                     # incremental type mask
        z = sum(a * b for a, b in zip(w[:N_V], vf[i]))
        if pos and prefix:
            pf = pair_features(pool, prefix[-1], i)
            z += sum(a * b for a, b in zip(w[N_V:], pf))
        out.append(z)
    STATS['scores'] += pool.n
    _charge('visits_logical', max(1, pool.n // SCORES_PER_UNIT))
    return out


def _softmax(zs):
    mx = max((z for z in zs if z != -math.inf), default=None)
    if mx is None:
        return None
    ex = [math.exp(z - mx) if z != -math.inf else 0.0 for z in zs]
    s = sum(ex)
    return [e / s for e in ex]


# ---- UniqueRandomizer (adapted algorithm) ------------------------------------------------------------------------------
class _Node:
    __slots__ = ('parent', 'idx', 'probs', 'mass', 'children', 'total')

    def __init__(self, parent=None, idx=None):
        self.parent, self.idx = parent, idx
        self.probs = self.mass = self.children = None
        self.total = None


class UniqueRandomizer:
    """Sequences of choices sampled WITHOUT replacement (CrossBeam's UniqueRandomizer, reimplemented): each trie node
    keeps its children's original probabilities and their remaining unsampled mass; completing a sequence marks the
    leaf exhausted and propagates the reduced mass up to the root. Deterministic under a seeded random.Random."""

    def __init__(self, rng):
        self.rng = rng; self.root = _Node(); self.cur = self.root

    def needs_probabilities(self):
        return self.cur.children is None

    def sample(self, probs=None):
        node = self.cur
        if node.children is None:
            node.probs = list(probs); node.mass = list(probs); node.children = [None] * len(probs)
            node.total = sum(probs)
        tot = node.total
        if tot <= 0:
            return None
        r = self.rng.random() * tot; acc = 0.0; pick = None
        for i, w in enumerate(node.mass):
            if w <= 0:
                continue
            acc += w
            if r < acc:
                pick = i; break
        if pick is None:
            pick = max((i for i, w in enumerate(node.mass) if w > 0), default=None)
            if pick is None:
                return None
        if node.children[pick] is None:
            node.children[pick] = _Node(node, pick)
        self.cur = node.children[pick]
        return pick

    def complete(self):
        """mark the current sequence sampled and propagate unsampled mass to the root"""
        node = self.cur
        node.children = []; node.total = 0.0
        while node.parent is not None:
            par = node.parent
            if node.children == [] or node.total == 0:
                par.mass[node.idx] = 0.0
            else:
                par.mass[node.idx] = par.probs[node.idx] * (node.total / max(1e-300, sum(node.probs)))
            par.total = sum(par.mass)
            node = par
        self.cur = self.root

    def exhausted(self):
        return self.root.total is not None and self.root.total <= 0


def propose(pool, op, model, vf, k=K, lam=LAMBDA, rng=None, mode='sample'):
    """up to k distinct argument tuples for op: deterministic top-k beam ('beam') or UniqueRandomizer sampling ('sample').
    Each position's distribution is computed once per distinct prefix (cached), as in sequential pointer scoring."""
    arity = len(OPERATORS[op][0])
    if mode == 'beam':
        beam = [((), 0.0)]
        for pos in range(arity):
            nxt = []
            for pre, s in beam:
                zs = position_logits(pool, op, pos, list(pre), model, vf)
                ps = _softmax(zs)
                if ps is None:
                    continue
                for i, p in enumerate(ps):
                    if p > 0:
                        nxt.append((pre + (i,), s + math.log(p)))
            nxt.sort(key=lambda t: (-t[1], t[0]))
            beam = nxt[:k]
        return [t for t, _ in beam]
    rng = rng or random.Random(0)
    ur = UniqueRandomizer(rng); out = []; cache = {}
    for _ in range(lam * k):
        if len(out) >= k or ur.exhausted():
            break
        pre = []
        ok = True
        for pos in range(arity):
            if ur.needs_probabilities():
                key = tuple(pre)
                if key not in cache:
                    cache[key] = _softmax(position_logits(pool, op, pos, pre, model, vf))
                ps = cache[key]
                if ps is None:
                    ok = False; break
                i = ur.sample(ps)
            else:
                i = ur.sample()
            if i is None:
                ok = False; break
            pre.append(i)
        if not ok:
            break
        ur.complete()
        out.append(tuple(pre))
    return out


# ---- propose in Rust (experiments/NATIVE-NC2/PLAN.md, step 3a) -----------------------------------------------------------
# REI_NC2, read at import. native (default): mode 'sample' runs in native/rei_native/src/nc2.rs while the native backend is on;
# python: the functions above; check: both, compared at every call, Python's result used, one line per search in REI_NC2_LOG.
PROPOSE = os.environ.get('REI_NC2', '') or 'native'
if PROPOSE not in ('native', 'python', 'check'):
    raise ValueError(f'REI_NC2={PROPOSE!r}: native, python or check')
PROPOSE_LOG = os.environ.get('REI_NC2_LOG', '')
_NATIVE_OK = [None]


def _native_module():
    """rei_native if its sums, exponentials and draws equal this Python's on stored cases, else None (with a warning)"""
    if _NATIVE_OK[0] is None:
        try:
            from rei.native_enum import rei_native as rn
            r = random.Random(20261222); sums = [[r.uniform(-1, 1) * 10.0 ** r.randint(-e, e) for _ in range(n)] for e in (0, 3, 17) for n in range(0, 40, 3)]
            sums += [[1e100, 1.0, -1e100], [-0.0], [0.1] * 10, [1e308, 1e308, -1e308]]; g = rn.Nc2(list(r.getstate()[1]))
            ok = (all(repr(float(sum(x))) == repr(rn.nc2_sum(x)) for x in sums) and all(math.exp(-x / 7) == rn.nc2_exp(-x / 7) for x in range(3000))
                  and all(r.random() == g.random() for _ in range(700)))
        except (ImportError, AttributeError):
            rn = None; ok = False
        if not ok:
            import sys
            print('WARNING: NEURO-C2 proposes in Python: ' + ('rei_native has no Nc2, build it again' if rn is None else 'Rust and this Python differ in a sum, exp or draw'), file=sys.stderr, flush=True)
        _NATIVE_OK[0] = rn if ok else False
    return _NATIVE_OK[0] or None


class NativePropose:
    """propose(mode='sample') for one search: the pool's numbers and the random generator live in Rust. Charges and statistics are made here,
    one score call after the other as position_logits makes them, so an exhausted allowance stops at the same call."""

    def __init__(self, rn, pool, vf, rng):
        self.pool, self.rng, self.start = pool, rng, rng.getstate()
        self.check = PROPOSE == 'check'; self.done = {'proposals': 0, 'tuples': 0, 'different': 0}
        self.r = rn.Nc2(list(self.start[1]))
        for i in range(pool.n): self.add(i, vf[i])

    def add(self, i, features):
        k = self.pool.kinds[i]; self.r.add(KINDS.index(k) if k in KINDS else len(KINDS), self.pool.signature(i), features)

    def propose(self, op, model, vf):
        kinds = OPERATORS[op][0]
        out, calls = self.r.propose([KINDS.index(k) for k in kinds], [weights(model, op, pos) for pos in range(len(kinds))], K, LAMBDA * K)
        out = [tuple(t) for t in out]
        if self.check:
            before = STATS['scores']; ref = propose(self.pool, op, model, vf, rng=self.rng)
            same = out == ref and calls * self.pool.n == STATS['scores'] - before and tuple(self.r.state()) == self.rng.getstate()[1]
            self.done['proposals'] += 1; self.done['tuples'] += len(ref); self.done['different'] += not same
            if not same and not PROPOSE_LOG: raise AssertionError(f'NEURO-C2: Rust and Python propose different tuples for {op}')
            return ref
        for _ in range(calls):
            STATS['scores'] += self.pool.n
            _charge('visits_logical', max(1, self.pool.n // SCORES_PER_UNIT))
        return out

    def close(self):
        """leave the caller's generator where Python would have left it"""
        if not self.check: self.rng.setstate((self.start[0], tuple(self.r.state()), self.start[2]))
        elif PROPOSE_LOG:
            with open(PROPOSE_LOG, 'a', encoding='utf-8') as f:
                f.write(('same' if not self.done['different'] else 'DIFFERENT') + ''.join(f' {k}={v}' for k, v in self.done.items()) + '\n')


def _native_propose(pool, vf, rng):
    from rei import solver
    if PROPOSE == 'python' or solver.BIDIR_ENUMERATOR is None or type(rng) is not random.Random: return None
    rn = _native_module()
    return None if rn is None else NativePropose(rn, pool, vf, rng)


# ---- the search loop (adapted from CrossBeam's synthesize) -----------------------------------------------------------
def search(pool, task, deadline, clock, model, rng, trace=None, samples=None, mode='sample'):
    """Bottom-up rounds over OPERATORS. Returns a program fitting every visible case, or None. Training mode (trace given):
    when the trace's next (op, argument programs) is not among the proposals, its tuple is constructed and added as the
    positive; each decision is appended to `samples` as (op, candidate tuples' features, positive index)."""
    xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    target = tuple(dump(y) for y in ys)
    vf = [value_features(pool, i) for i in range(pool.n)]
    nat = _native_propose(pool, vf, rng) if mode == 'sample' and trace is None else None
    try:
        return _rounds(pool, xs, target, deadline, clock, model, rng, trace, samples, mode, vf, nat)
    finally:
        if nat is not None: nat.close()


def _rounds(pool, xs, target, deadline, clock, model, rng, trace, samples, mode, vf, nat):
    for rnd in range(MAX_ROUNDS):
        grew = False
        for op in OP_NAMES:
            if clock() > deadline:
                return None
            kinds, build, outk = OPERATORS[op]
            if any(all(pool.kinds[i] != k for i in range(pool.n)) for k in kinds):
                continue
            tuples = nat.propose(op, model, vf) if nat is not None else propose(pool, op, model, vf, rng=rng, mode=mode)
            pos_idx = None
            if trace is not None and trace and trace[0]['op'] == op:
                want = tuple(pool.index.get(e) for e in trace[0]['arg_encs'])
                if None not in want:
                    was_in = want in tuples
                    pos_idx = tuples.index(want) if was_in else None
                    if pos_idx is None:                            # missing from the beam: add it as the positive
                        tuples.append(want); pos_idx = len(tuples) - 1
                    if samples is not None:                        # one pointer decision per argument position
                        for pos in range(len(kinds)):
                            cand = [i for i in range(pool.n) if pool.kinds[i] == kinds[pos]]
                            rows = [vf[i] + (pair_features(pool, want[pos - 1], i) if pos else []) for i in cand]
                            samples.append({'key': f'{op}/{pos}', 'rows': rows, 'positive': cand.index(want[pos]),
                                            'in_beam': was_in})
            for t in tuples:
                p = build([pool.progs[i] for i in t])
                STATS['proposals'] += 1
                _charge('generated')
                try:
                    vals = native_run.run_all(cosmos.execute, p, xs)
                except ERR:
                    continue
                enc = tuple(dump(v) for v in vals)
                if enc == target and trace is None:
                    return p
                j = pool.add(p, vals, rnd + 1)
                if j is None:
                    STATS['behavioural_dups'] += 1                 # same behaviour as an existing value (tracked apart)
                    continue
                vf.append(value_features(pool, j)); grew = True; STATS['new_values'] += 1
                if nat is not None: nat.add(j, vf[j])
            if trace is not None and trace and trace[0]['op'] == op and pos_idx is not None:
                trace.pop(0)
                if not trace:
                    return None
        if not grew:
            break
    return None


def task_seed(task):
    """the sampler's seed from the task's visible cases only: NC2's answer on a task does not depend on what ran before
    it in the process (task order, worker assignment, other mechanisms' stage runs)"""
    import hashlib
    return int(hashlib.sha256(dump([[c['input'], c['output']] for c in task['cases']]).encode()).hexdigest()[:16], 16)


def stage(rei, task, seconds, offer=None):
    """The specialist on one task: an enumerator pool in REI's language, then the learned bottom-up loop."""
    global LAST
    from rei import solver, stage_pools
    from rei.solver import ab_ctx
    clock = solver.time.perf_counter
    t0 = clock(); deadline = t0 + seconds
    st = {'pool': 0, 'found': None, 'exhausted': False}
    before = STATS['proposals']                 # process-wide total: never in the row, it depends on earlier tasks
    LAST = st
    xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    model = load()
    with ab_ctx():
        end = stage_pools.real_deadline(seconds)          # None: only charged work limits this call
        e = stage_pools.enumerator(xs, 'neuro_c2', task['cases'], end)
        e.run(0.0); e.run(0.3 * seconds)
        progs = [tr['program'] for tr in e.trials]
        i, how = native_run.first_fit(cosmos.execute, progs, task['cases'], stage_pools.left(end))
        if how == 'fits':
            st['found'] = 'enumerator'; return progs[i]
        if how == 'time':
            st['exhausted'] = True; return None
        pool = pool_from_enumerator(e, xs, ys, end=end)
        if pool is None:
            st['exhausted'] = True; return None
        st['pool'] = pool.n
    with ab_ctx():
        seed = task_seed(task) if SWITCHES.get('seed', 'task') == 'task' else STATS['stage_runs']   # 'count': before 2026-12-21
        p = search(pool, task, deadline, clock, model, random.Random(seed))
    st['proposals'] = STATS['proposals'] - before
    if p is not None:
        st['found'] = 'neuro_c2'; STATS['found'] += 1
    elif clock() > deadline:
        st['exhausted'] = True
    return p


@contextlib.contextmanager
def installed(S=False, share=None, placement=None, seed=None):
    """Switch the specialist on: REI's ordinary solve runs on (1 - SHARE) of the allowance first; only when it returns
    no program does NEURO-C2 run on what remains. S False: nothing is patched."""
    global SHARE
    from rei import solver
    old = dict(SWITCHES), SHARE
    SWITCHES.update(S=S)
    if placement is not None:
        SWITCHES['placement'] = placement
    if seed is not None:
        SWITCHES['seed'] = seed
    if share is not None:
        SHARE = share
    saved = []
    if S:
        real_solve = solver.Rei._solve

        def _solve(self, task, seconds, offer=None):
            from rei.multihyp import _now
            t0 = _now()                                    # uncharged: the ordinary solve is charged as without NEURO-C2
            split = SWITCHES.get('placement') == 'split'
            r = real_solve(self, task, (1.0 - SHARE) * seconds if split else seconds, offer)
            STATS['solves'] += 1
            if r.get('program') is not None:
                return r
            left = seconds - (_now() - t0)
            if left <= 0:
                return r
            STATS['stage_runs'] += 1
            p = stage(self, {'cases': task['cases']}, left, offer)
            if p is None:
                return r

            def ok(cases, p=p):
                from rei.solver import ab_ctx
                with ab_ctx():
                    try:
                        return all(dump(cosmos.execute(p, c['input'], {})) == dump(c['output']) for c in cases)
                    except ERR:
                        return False
            return {'program': p, 'via': 'neuro_c2', 'ok': ok}
        saved.append((solver.Rei, '_solve', real_solve)); solver.Rei._solve = _solve
    try:
        yield
    finally:
        for obj, attr, val in reversed(saved):
            setattr(obj, attr, val)
        SWITCHES.clear(); SWITCHES.update(old[0]); SHARE = old[1]


# ---- on-policy training data from KNOWN generating programs (never development hidden tests) ---------------------------
BASE_LIST = (['input'], ['reverse', X], ['d_tail', X], ['d_init', X], ['d_nsort', X], ['d_scan', X], ['delta', X],
             ['unique', X], ['d_every2', X])
BASE_NUM = (['d_head', X], ['d_last', X], ['length', X], ['sum', X], ['d_max', X], ['d_min', X], ['d_k1', X],
            ['d_k2', X], ['d_k3', X])
BASE_BOOL = (['d_gt', ['d_head', X], ['d_last', X]], ['d_gt', ['length', X], ['d_k4', X]], ['equal', ['d_head', X], ['d_last', X]])


def generate_task(rng, depth=1):
    """A task from a KNOWN generating program: op(args) over small structural / aggregate programs (depth 2: one argument
    is itself a generated combination), on generated integer-list inputs. Returns (task, trace) or None when the
    program errors or is constant. The trace lists the program's operator applications bottom-up with their argument
    programs, as CrossBeam's training traces."""
    from rei.solver import ab_ctx
    pick = {'list': BASE_LIST, 'number': BASE_NUM, 'bool': BASE_BOOL}
    ops = [o for o in OP_NAMES]
    op = rng.choice(ops)
    kinds, build, outk = OPERATORS[op]
    args = [rng.choice(pick[k]) for k in kinds]
    steps = []
    if depth == 2:
        inner_ops = [o for o in ops if OPERATORS[o][2] == kinds[0]]
        if inner_ops:
            o2 = rng.choice(inner_ops); k2, b2, _ = OPERATORS[o2]
            a2 = [rng.choice(pick[k]) for k in k2]
            steps.append((o2, a2)); args[0] = b2(a2)
    steps.append((op, args))
    prog = build(args)
    xs = [[rng.randint(-5, 20) for _ in range(rng.randint(3, 8))] for _ in range(6)]
    with ab_ctx():
        try:
            ys = [cosmos.execute(prog, x, {}) for x in xs]
        except ERR:
            return None
        if len({dump(y) for y in ys}) < 2:
            return None
        trace = []
        for o, a in steps:
            try:
                trace.append({'op': o, 'args': a, 'arg_encs': [tuple(dump(cosmos.execute(q, x, {})) for x in xs) for q in a]})
            except ERR:
                return None
    task = {'cases': [{'input': x, 'output': y} for x, y in zip(xs, ys)], 'program': prog, 'generated': True}
    return task, trace


def collect(n_tasks, seed, model=None, enum_seconds=0.05):
    """On-policy samples: for each generated task, REI's pool (enumerator values + every trace argument), then the
    bottom-up loop in training mode with the current model (deterministic top-k beam, as CrossBeam trains)."""
    import time as _time
    from exnihilo import search as S
    from rei.solver import ab_ctx
    rng = random.Random(seed); samples = []; made = 0; missed = 0; decisions = 0
    while made < n_tasks:
        g = generate_task(rng, depth=1 if rng.random() < 0.6 else 2)
        if g is None:
            continue
        task, trace = g; made += 1
        xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
        with ab_ctx():
            e = S.Enumerator({'t': {'train': xs, 'probe': xs}}, []); e.run(0.0); e.run(enum_seconds)
            pool = pool_from_enumerator(e, xs, ys, cap=150)
            for step in trace:                                   # trace arguments are pool values (CrossBeam traces)
                for q in step['args']:
                    try:
                        pool.add(q, [cosmos.execute(q, x, {}) for x in xs], 0)
                    except ERR:
                        pass
            n0 = len(samples)
            search(pool, task, _time.perf_counter() + 5.0, _time.perf_counter, model, rng, trace=[dict(t) for t in trace],
                   samples=samples, mode='beam')
            for smp in samples[n0:]:
                decisions += 1; missed += not smp['in_beam']
    return samples, {'tasks': made, 'decisions': decisions, 'missed_actions': missed}
