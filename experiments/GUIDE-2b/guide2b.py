"""GUIDE-2b harness (PLAN.md, frozen with it before any result). Protocol v4 (docs/research/small-guide/BAKEOFF-PROTOCOL.md):
split.py, replay.py (record, decision, right, path_keys, replay, summary, growth, overlap), arms.py and cards.py imported
unchanged. Features through the native kernel featk.c (equality-tested against the Python reference). No solver change.

  records   --out DIR [--workers N]                    one record per world, two vocabularies (half the worlds each)
  realism   --out DIR [--workers N]                    records for REI's TEACH solutions (test only)
  cards     --out DIR                                  operator cards for the taught vocabulary (it includes the base one)
  train     --out DIR                                  decisions from train targets; every learned arm; z-scales, log Z
  constants --out DIR                                  t_native, kernel and Python cost per value, scoring cost per arm
  replay    --out DIR --part val|test|new_ops|realism [--workers N]
  choose    --out DIR                                  choices on val (M3, charged), written before test is opened
  summary   --out DIR                                  test verdict (5x, better than G2 and FREQ) + descriptive tables
  smoke     --out DIR [--workers N]                    separate salt; levels, g, right steps, overlap, heap = replay

Records, decisions, models and replay rows hold task-derived values: never committed.
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import glob
import gzip
import hashlib
import heapq
import json
import math
import os
import pickle
import random
import sys
import time
from multiprocessing import get_context
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for _p in (ROOT, ROOT / 'experiments' / 'SMALL-GUIDE', HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
from rei import engine as _engine  # noqa: E402,F401  (puts engine/ on sys.path)

SMOKE_SALT = 'guide-2b-smoke-v1'
SALT = os.environ.get('GUIDE2B_SALT', 'guide-2b-worlds-v1')   # the Verda SMOKE=1 pipeline sets SMOKE_SALT
N_WORLDS = int(os.environ.get('GUIDE2B_WORLDS', 300))
_CAPS = os.environ.get('GUIDE2B_CAPS')                 # smoke only: "base_cap,taught_cap"
VOCABS = {'base': {'max_level': 4, 'cap': 300_000}, 'taught': {'max_level': 3, 'cap': 400_000}}
if _CAPS:
    VOCABS['base']['cap'], VOCABS['taught']['cap'] = (int(x) for x in _CAPS.split(','))
TARGETS = {'train': 8, 'val': 4, 'test': 8, 'new_ops': 4}
MIN_DEPTH = 3
MULTS = (1, 2, 4, 8, 16)
KEYS = ('level', 'path')
LIVE_CHECKPOINTS = (1_000, 4_000, 16_000, 64_000)
MAX_RIGHT, MAX_WRONG = 15, 80
MAX_DECISIONS = 3000          # training decisions sampled (seeded) to bound memory
BAR = 5.0                     # Amendment 3 / protocol v4: 5x less work than today's order, guide time charged
REALISM_MAX = 60
SEED = 20261222
DIM = 14 + 4 + 1 + 41         # per slot: property bits, kind, present, card relations held where defined


# ---- worlds, vocabularies ---------------------------------------------------------------------------------------------
def _hint(*parts):
    return int(hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:12], 16)


def world_inputs(w, salt=SALT):
    r = random.Random(_hint(salt, 'inputs', w))
    xs, seen = [], set()
    while len(xs) < 5:
        x = [r.randint(-5, 20) for _ in range(r.randint(3, 8))]
        if json.dumps(x) not in seen:
            seen.add(json.dumps(x)); xs.append(x)
    return xs


def world_vocab(w, salt=SALT):
    return 'base' if _hint(salt, 'vocab', w) % 2 == 0 else 'taught'


def taught_store():
    from rei import teach
    return teach.default_store()


def held_entries():
    import split
    return split.held_out_entries([e['name'] for e in taught_store()['entries']])


def held_ops():
    import split
    return tuple(split.HELD_OUT_BASE) + tuple(held_entries())


@contextlib.contextmanager
def vocabulary(rei, vocab):
    """base: REI's single-shot language and substrate with her own library entries as named operators.
    taught: base plus the 64 entries of TEACH's default store as named operators."""
    from exnihilo.cosmos import dump
    from rei import solver
    lib0 = list(rei.library)
    if vocab == 'taught':
        have = {dump(b) for b in rei.library}
        rei.library = lib0 + [e['body'] for e in taught_store()['entries'] if dump(e['body']) not in have]
    try:
        with solver.language(), solver.ab_ctx(), rei._named():
            yield
    finally:
        rei.library = lib0


def completed_level(rec, cap):
    """Highest completed level: all of them if the record ended before the cap, else the one below the last."""
    top = int(rec.level.max()) if len(rec.level) else 0
    return top if len(rec.level) < cap else top - 1


def constant_value(key):
    v = json.loads(key)
    return all(json.dumps(x) == json.dumps(v[0]) for x in v)


def choose_targets(rec, w, vocab, rng, smoke=False):
    """Values first kept at depth >= 3 on a completed level, not constant, whose split part is defined; per part at most
    TARGETS[part], stratified by depth. The `smoke` command's worlds get part 'smoke'."""
    import split
    top = completed_level(rec, VOCABS[vocab]['cap'])
    held = held_entries()
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for v in range(rec.n):
        d = int(rec.vlevel[v])
        if d < MIN_DEPTH or d > top or constant_value(rec.keys[v]):
            continue
        p = rec.programs[v]
        if not (isinstance(p, list) and p and isinstance(p[0], str)):
            continue
        pt = 'smoke' if smoke else split.part(p, w, held)
        if pt is not None:
            by[pt][d].append(v)
    out = []
    for pt, depths in by.items():
        n = TARGETS.get(pt, 3)
        for d in depths:
            rng.shuffle(depths[d])
        got = 0
        while got < n and any(depths[d] for d in depths):
            for d in sorted(depths):
                if depths[d] and got < n:
                    out.append({'value': depths[d].pop(), 'part': pt, 'depth': d}); got += 1
    return out, top


# ---- per-target features (native kernel) --------------------------------------------------------------------------------
class TargetFeats:
    """All values' features against one target: code, kind, T, D (featk.features), plus the per-slot rows of X."""

    def __init__(self, enc, target_key, want_rel=True):
        import featk
        self.code, self.kind, self.T, self.D = featk.features(enc, target_key, want_rel)
        self.n = len(self.code)
        bits = ((self.code[:, None] >> np.arange(14)) & 1).astype(np.uint8)
        kind = np.eye(4, dtype=np.uint8)[np.minimum(self.kind, 3)]
        held = ((self.D > 0) & (self.T == self.D)).astype(np.uint8) if self.T is not None else np.zeros((self.n, 41), np.uint8)
        self.xv = np.concatenate([bits, kind, np.ones((self.n, 1), np.uint8), held], axis=1)      # [n, DIM]

    def X(self, args):
        out = np.zeros((len(args), 3, DIM), np.uint8)
        for s in range(3):
            a = args[:, s]; ok = a >= 0
            out[ok, s] = self.xv[a[ok]]
        return out.reshape(len(args), -1)

    def TD(self, args):
        T = np.zeros((len(args), 3, 41), np.float64); D = np.zeros_like(T)
        for s in range(3):
            a = args[:, s]; ok = a >= 0
            T[ok, s] = self.T[a[ok]]; D[ok, s] = self.D[a[ok]]
        return T, D


def target_flagged(enc, target_key):
    """True when the kernel cannot take this target (featk.features then uses Python for every value)."""
    import featk
    t = json.loads(target_key)
    return len(t) != enc['nex'] or any(featk._ex_kind(x) == 3 for x in t)


# ---- arms -----------------------------------------------------------------------------------------------------------
def contexts(code, kind, slot):
    return [('b', slot, i) for i in range(14) if (code >> i) & 1] + [('c', slot, int(code)), ('k', slot, int(kind))]


class PreTable:
    """score = Σ_slots Σ_ctx (B[ctx, op] + G[ctx] . desc(op)); contexts depend only on (code, kind, slot), so scores are
    computed once per distinct (code, kind) and gathered (score_all). G is shared across operators: an operator unseen in
    training is scored through its card descriptor."""

    def __init__(self, descs):
        self.descs = descs; self.ddim = len(next(iter(descs.values())))
        self.ctx, self.cols = {}, {}; self.B = np.zeros((0, 0)); self.G = np.zeros((0, self.ddim))

    def desc(self, op):
        return self.descs.get(op, np.zeros(self.ddim, np.uint8)).astype(float)

    def _rows(self, ck):
        return [self.ctx[x] for s, (c, k) in enumerate(ck) if c >= 0 for x in contexts(c, k, s) if x in self.ctx]

    def score_rows(self, ops, cks):
        return np.array([(self.B[self._rows(ck), self.cols[op]].sum() if op in self.cols else 0.0)
                         + float((self.G[self._rows(ck)].sum(0) @ self.desc(op))) for op, ck in zip(ops, cks)])

    def fit(self, decisions, epochs=3, lr=0.05, l2=1e-4, seed=SEED):
        for d in decisions:
            for op in d['op']:
                self.cols.setdefault(op, len(self.cols))
            for cks in d['ck']:
                for s, (c, k) in enumerate(cks):
                    if c >= 0:
                        for x in contexts(c, k, s):
                            self.ctx.setdefault(x, len(self.ctx))
        B = np.zeros((len(self.ctx), len(self.cols))); B[:self.B.shape[0], :self.B.shape[1]] = self.B; self.B = B
        G = np.zeros((len(self.ctx), self.ddim)); G[:self.G.shape[0]] = self.G; self.G = G
        mB = np.zeros_like(self.B); vB = np.zeros_like(self.B); mG = np.zeros_like(self.G); vG = np.zeros_like(self.G); t = 0
        rng = random.Random(seed); order = list(range(len(decisions)))
        for _ in range(epochs):
            rng.shuffle(order)
            for bi in range(0, len(order), 32):
                gB = np.zeros_like(self.B); gG = np.zeros_like(self.G)
                for di in order[bi:bi + 32]:
                    d = decisions[di]
                    rows = [(self._rows(ck), self.cols[op], self.desc(op)) for op, ck in zip(d['op'], d['ck'])]
                    sc = np.array([self.B[r, c].sum() + (self.G[r] @ dv).sum() for r, c, dv in rows])
                    p = np.exp(sc - sc.max()); p /= p.sum()
                    y = np.asarray(d['y'], float); q = p * y; q /= max(q.sum(), 1e-12)
                    for (r, c, dv), g in zip(rows, p - q):
                        if r:
                            gB[r, c] += g; gG[r] += g * dv
                gB += l2 * self.B; gG += l2 * self.G; t += 1
                for P, gP, m, v in ((self.B, gB, mB, vB), (self.G, gG, mG, vG)):
                    m *= .9; m += .1 * gP; v *= .999; v += .001 * gP * gP
                    P -= lr * (m / (1 - .9 ** t)) / (np.sqrt(v / (1 - .999 ** t)) + 1e-8)
        return self

    def score_all(self, op_names, ops, args, code, kind):
        """Scores of candidates (ops [m] index into op_names; args [m, 3]) from per-value code and kind."""
        if not self.ctx:
            return np.zeros(len(ops))
        uk, inv = np.unique(np.stack([code, kind], 1), axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        colmap = np.array([self.cols.get(n, -1) for n in op_names]); Dm = np.array([self.desc(n) for n in op_names])
        s = np.zeros(len(ops))
        for slot in range(3):
            VB = np.zeros((len(uk), len(op_names))); VG = np.zeros((len(uk), len(op_names)))
            for u, (c, k) in enumerate(uk):
                r = [self.ctx[x] for x in contexts(int(c), int(k), slot) if x in self.ctx]
                if r:
                    b = self.B[r].sum(0); VB[u] = np.where(colmap >= 0, b[np.maximum(colmap, 0)], 0.0)
                    VG[u] = Dm @ self.G[r].sum(0)
            a = args[:, slot]; ok = a >= 0
            s[ok] += VB[inv[a[ok]], ops[ok]] + VG[inv[a[ok]], ops[ok]]
        return s


class ValueTable:
    """Restart bonus: logistic on a value's contexts against the target (positives: values on the target's derivations)."""

    def __init__(self):
        self.w = {}

    def fit(self, pairs, epochs=3, lr=0.1, seed=SEED):
        data = list(pairs); rng = random.Random(seed)
        for _ in range(epochs):
            rng.shuffle(data)
            for (c, k), y in data:
                z = sum(self.w.get(x, 0.0) for x in contexts(c, k, 0))
                g = 1 / (1 + math.exp(-max(-30, min(30, z)))) - y
                for x in contexts(c, k, 0):
                    self.w[x] = self.w.get(x, 0.0) - lr * g
        return self

    def logit_all(self, code, kind):
        uk, inv = np.unique(np.stack([code, kind], 1), axis=0, return_inverse=True)
        z = np.array([sum(self.w.get(x, 0.0) for x in contexts(int(c), int(k), 0)) for c, k in uk])
        return z[inv.reshape(-1)]


class Dense:
    """Logistic regression or an MLP of 2 x 64 on arms.features (the protocol's references)."""

    def __init__(self, kind, seed=SEED):
        self.kind = kind; self.rng = np.random.default_rng(seed)

    def fit(self, X, y, g, epochs=3, lr=0.05):
        import arms
        w = arms.weights(y, g); X = X.astype(np.float32); n, F = X.shape
        if self.kind == 'logreg':
            self.P = [np.zeros(F), np.zeros(1)]
        else:
            self.P = [self.rng.normal(0, .05, (F, 64)), np.zeros(64), self.rng.normal(0, .1, (64, 64)), np.zeros(64),
                      self.rng.normal(0, .1, 64), np.zeros(1)]
        idx = np.arange(n)
        for _ in range(epochs):
            self.rng.shuffle(idx)
            for s in range(0, n, 512):
                j = idx[s:s + 512]; xb = X[j]; yb = y[j]; wb = w[j] / len(j)
                if self.kind == 'logreg':
                    z = xb @ self.P[0] + self.P[1][0]; p = 1 / (1 + np.exp(-np.clip(z, -30, 30))); gz = (p - yb) * wb
                    self.P[0] -= lr * (xb.T @ gz); self.P[1] -= lr * gz.sum()
                else:
                    W0, b0, W1, b1, W2, b2 = self.P
                    h1 = np.maximum(xb @ W0 + b0, 0); h2 = np.maximum(h1 @ W1 + b1, 0)
                    z = h2 @ W2 + b2[0]; p = 1 / (1 + np.exp(-np.clip(z, -30, 30))); gz = (p - yb) * wb
                    gh2 = np.outer(gz, W2) * (h2 > 0); gh1 = gh2 @ W1.T * (h1 > 0)
                    for P_, g_ in ((W2, h2.T @ gz), (b2, np.array([gz.sum()])), (W1, h1.T @ gh2), (b1, gh2.sum(0)),
                                   (W0, xb.T @ gh1), (b0, gh1.sum(0))):
                        P_ -= lr * g_
        return self

    def score(self, X):
        X = X.astype(np.float32)
        if self.kind == 'logreg':
            return X @ self.P[0] + self.P[1][0]
        W0, b0, W1, b1, W2, b2 = self.P
        return np.maximum(np.maximum(X @ W0 + b0, 0) @ W1 + b1, 0) @ W2 + b2[0]


def tree_prefix(tr, n):
    import copy
    t = copy.copy(tr); t.trees = list(tr.trees[:n]); return t


# ---- scoring all candidates of a record for one target -----------------------------------------------------------------
FIXED_ARMS = ('FREQ', 'RANDOM', 'PRE', 'SOFT', 'TREE1', 'TREE2', 'MB-random', 'MB-learned', 'MB-none', 'MB-dense',
              'LOGREG', 'MLP')
USES_REL = {'SOFT', 'SOFT+TASK', 'TREE1', 'TREE2', 'MB-random', 'MB-learned', 'MB-none', 'MB-dense', 'LOGREG', 'MLP'}
NO_FEATURES = {'TODAY', 'UNIFORM', 'G2', 'RANDOM', 'FREQ'}


def score_arm(arm, M, rec, tf, rng, chunk=40_000, rows=None):
    """Raw scores of the record's candidates for this target (higher is better): all of them, or `rows` only."""
    import arms
    names = rec.names
    ops, args = (rec.op, rec.args) if rows is None else (rec.op[rows], rec.args[rows])
    m = len(ops)
    if arm == 'FREQ':
        fr = np.array([math.log1p(M['FREQ'].get(n, 0)) for n in names]); return fr[ops]
    if arm == 'RANDOM':
        return rng.random(m)
    if arm == 'PRE':
        return M['PRE'].score_all(names, ops, args, tf.code, tf.kind)
    out = np.zeros(m)
    desc = np.array([M['descs'].get(n, np.zeros(M['ddim'], np.uint8)) for n in names])
    for c0 in range(0, m, chunk):
        sl = slice(c0, min(m, c0 + chunk)); A = args[sl]
        T, D = tf.TD(A)
        if arm == 'SOFT':
            out[sl] = M['SOFT'].score(T, D, [names[i] for i in ops[sl]]); continue
        F = arms.features(tf.X(A), T, D, desc[ops[sl]])
        if arm in ('TREE1', 'TREE2'):
            out[sl] = M['TREE'][arm].score(F)
        elif arm.startswith('MB-'):
            out[sl] = M['MB'][arm[3:]].score(F)
        else:
            out[sl] = M[arm].score(F)
    return out


def keys_for(arm, z, mult, form, rec, M, vocab, bonus=None):
    """level - mult * z, or path keys with step = max(0, log Z_level - mult * z) (constant log Z per level, arm,
    multiplier and vocabulary, estimated on train), summed along derivations by replay.path_keys."""
    import replay as RP
    if form == 'level':
        return rec.level - mult * z
    lz = M['logZ'].get((arm, mult, vocab), {})
    L = np.array([lz.get(int(l), 0.0) for l in range(int(rec.level.max()) + 1)])
    step = np.maximum(0.0, L[rec.level] - mult * z)
    return RP.path_keys(rec, step, bonus)


def g2_keys(rec, M):
    """REI's old context table (engine/exnihilo/guidance.py): step = own operator cost + Σ adj(op, slot, root of child),
    own cost = level - Σ vlevel(args); summed through the children by replay.path_keys."""
    import replay as RP
    adj, unused = M['G2']
    m = len(rec.res); step = np.zeros(m)
    roots = [p[0] if isinstance(p, list) and p and isinstance(p[0], str) else 'input' for p in rec.programs]
    for i in range(m):
        op = rec.names[rec.op[i]]; a_sum = 0; vl = 0
        for s, b in enumerate(rec.args[i]):
            if b >= 0:
                vl += int(rec.vlevel[b]); a_sum += adj.get((op, s, roots[b]), unused)
        step[i] = max(0, int(rec.level[i]) - vl) + a_sum
    return RP.path_keys(rec, step)


# ---- in-task arms: a heap with changing scores -------------------------------------------------------------------------
def heap_replay(rec, target, key_fn, on_checkpoint=None):
    """Best-first over the record with keys from key_fn(rows) (smaller first, ties by today's order). At LIVE_CHECKPOINTS
    picks, on_checkpoint(new_values, taken_rows, available_rows) may change key_fn; the queue is re-keyed. Returns
    (taken, scored, built values, reached), as replay.replay."""
    m = len(rec.res); n = rec.n
    built = rec.vlevel == 0
    A = rec.args; users = collections.defaultdict(list); need = np.zeros(m, np.int64)
    for i in range(m):
        args = {int(a) for a in A[i] if a >= 0 and not built[a]}
        need[i] = len(args)
        for a in args:
            users[a].append(i)
    if built[target]:
        return 0, 0, int(built.sum()), True
    avail = [int(i) for i in np.flatnonzero(need == 0)]; scored = len(avail)
    heap = []

    def push(rows):
        if len(rows):
            for k, i in zip(key_fn(np.asarray(rows)), rows):
                heapq.heappush(heap, (float(k), int(i)))
    push(avail)
    taken = 0; done = np.zeros(m, bool); taken_rows = []; new_values = []; cps = list(LIVE_CHECKPOINTS) if on_checkpoint else []
    pending = set(avail)
    while heap:
        _, i = heapq.heappop(heap)
        if done[i]:
            continue
        done[i] = True; taken += 1; taken_rows.append(i); pending.discard(i)
        b = int(rec.res[i])
        if not built[b]:
            built[b] = True; new_values.append(b)
            newly = []
            for u in users.get(b, ()):
                need[u] -= 1
                if need[u] == 0:
                    newly.append(u)
            scored += len(newly)                       # scored when available, also those the target itself releases
            if b == target:
                return taken, scored, int(built.sum()), True
            pending.update(newly); push(newly)
        if cps and taken >= cps[0]:
            cps.pop(0)
            on_checkpoint(list(new_values), list(taken_rows), sorted(pending)); new_values = []
            heap = []; push(sorted(pending))
    return m, m, n, False


class LiveArm:
    """LIVE (PRE's model fitted from zero in the task), PRE+LIVE (descriptive: started from PRE) and SOFT+TASK (cards plus
    in-task observations, as shares of the examples). At each checkpoint only values built since the last one are used;
    their right steps are their EXECUTED producers, their wrong steps entries AVAILABLE so far at that level. Checkpoint
    time (features in Python, fitting, re-scoring) is fixed time, charged at its Python duration."""

    def __init__(self, kind, M, rec, enc, tf, target, mult, weight=20.0, start=None):
        self.kind, self.M, self.rec, self.enc, self.tf, self.t, self.mult, self.weight = kind, M, rec, enc, tf, target, mult, weight
        self.fixed_s = 0.0; self.rng = random.Random(SEED + target)
        self.table = start if start is not None else (PreTable(M['descs']) if kind in ('LIVE', 'PRE+LIVE') else None)
        self.soft = M['SOFT'].copy() if kind == 'SOFT+TASK' else None
        self.untimed_s = 0.0; self.scores = self._raw()      # initial scores: per-target fixed time + us_per_choice

    def _raw(self, rows=None):
        rec = self.rec
        if self.kind in ('LIVE', 'PRE+LIVE'):
            ops, args = (rec.op, rec.args) if rows is None else (rec.op[rows], rec.args[rows])
            raw = self.table.score_all(rec.names, ops, args, self.tf.code, self.tf.kind); mu, sd = self.M['zscale']['PRE']
        else:
            raw = score_arm('SOFT', {**self.M, 'SOFT': self.soft}, rec, self.tf, self.rng, rows=rows); mu, sd = self.M['zscale']['SOFT']
        return (raw - mu) / sd

    def _rescore(self, avail=None):
        """Charged: re-scoring the rows available now (timed by the caller). Rows that become available later are charged
        through us_per_choice, so the whole record is then re-scored untimed (same values) to serve them."""
        if avail is not None and len(avail):
            self.scores[avail] = self._raw(avail)
        t0 = time.perf_counter(); full = self._raw(); self.untimed_s += time.perf_counter() - t0
        if avail is not None and len(avail):
            full[avail] = self.scores[avail]
        self.scores = full

    def key(self, rows):
        return self.rec.level[rows] - self.mult * self.scores[rows]

    def checkpoint(self, new_values, taken_rows, avail_rows):
        import featk
        t0 = time.perf_counter(); rec = self.rec; nex = self.enc['nex']
        avail = np.asarray(avail_rows, np.int64)
        by_level = {int(L): avail[rec.level[avail] == L] for L in np.unique(rec.level[avail])} if len(avail) else {}
        prod = collections.defaultdict(list)
        for i in taken_rows:
            prod[int(rec.res[i])].append(int(i))
        decs = []
        for v in self.rng.sample(new_values, min(100, len(new_values))):
            right = prod.get(v, [])[:8]
            if not right:
                continue
            lvl = int(rec.level[right[0]])
            cand = by_level.get(lvl, avail[:0]); pool = cand[rec.res[cand] != v].tolist()
            rows = right + self.rng.sample(pool, min(32, len(pool)))
            vals = sorted({int(a) for i in rows for a in rec.args[i] if a >= 0})
            ref = featk.python_features(rec.keys, rec.keys[v], self.kind == 'SOFT+TASK', vals)
            if self.kind == 'SOFT+TASK':
                i = right[0]; T = np.zeros((3, 41)); D = np.zeros((3, 41))
                for s, a in enumerate(rec.args[i]):
                    if a >= 0:
                        T[s] = ref[int(a)][2] / nex; D[s] = ref[int(a)][3] / nex       # shares of the examples
                op = rec.names[rec.op[i]]
                if op in self.soft.t:
                    self.soft.observe(op, T, D, weight=self.weight)
            else:
                decs.append({'op': [rec.names[rec.op[i]] for i in rows],
                             'ck': [[(ref[int(a)][0], ref[int(a)][1]) if a >= 0 else (-1, -1) for a in rec.args[i]] for i in rows],
                             'y': [1] * len(right) + [0] * (len(rows) - len(right))})
        if decs:
            if self.kind == 'LIVE':
                self.table = PreTable(self.M['descs'])
            self.table.fit(decs, epochs=2)
        self.fixed_s += time.perf_counter() - t0
        t1 = time.perf_counter(); u0 = self.untimed_s
        self._rescore(avail)
        self.fixed_s += (time.perf_counter() - t1) - (self.untimed_s - u0)


# ---- records ----------------------------------------------------------------------------------------------------------
_REI = [None]


def _init():
    from rei import backend, solver
    backend.apply_default()
    _REI[0] = solver.Rei(mode='single-shot')


def _record_one(job):
    w, xs, vocab, out, salt, smoke = job
    try:
        import replay as RP
        import featk
        t0 = time.perf_counter()
        with vocabulary(_REI[0], vocab):
            rec = RP.record(xs, **VOCABS[vocab])
        secs = time.perf_counter() - t0
        targets, top = choose_targets(rec, w, vocab, random.Random(_hint(salt, 'targets', w)), smoke)
        data = {'rec': rec, 'enc': featk.encode(rec.keys), 'targets': targets, 'world': w, 'vocab': vocab, 'top': top,
                'secs': secs, 'xs': xs}
        with gzip.open(Path(out) / f'w{w}.pkl.gz', 'wb') as fh:
            pickle.dump(data, fh)
        return {'world': w, 'vocab': vocab, 'm': int(len(rec.res)), 'levels': np.bincount(rec.level).tolist(), 'top': top,
                'growth': RP.growth(rec), 'secs': secs, 'flagged': int(data['enc']['flag'].sum()), 'values': int(rec.n),
                'targets': dict(collections.Counter(t['part'] for t in targets))}
    except Exception as e:  # noqa: BLE001
        import traceback
        return {'world': w, 'error': f'{type(e).__name__}: {e} | {traceback.format_exc()[-300:]}'}


def load(out, w, sub='records'):
    with gzip.open(Path(out) / sub / f'w{w}.pkl.gz', 'rb') as fh:
        return pickle.load(fh)


def worlds_in(out, sub='records'):
    return sorted(int(Path(f).name.split('.')[0][1:]) for f in glob.glob(str(Path(out) / sub / 'w*.pkl.gz')))


def g_of(rows):
    """Growth into each record's last completed level, geometric mean, per vocabulary (protocol v4: reported only)."""
    by = collections.defaultdict(list)
    for r in rows:
        lv = r['levels']; top = r['top']
        if top >= 2 and len(lv) > top and lv[top - 1] > 0:
            by[r['vocab']].append(lv[top] / lv[top - 1])
    return {v: {'g': float(np.exp(np.mean(np.log(x)))), 'records': len(x)} for v, x in by.items()}


def cmd_records(a, salt=SALT, n=None, sub='records'):
    out = Path(a.out) / sub; out.mkdir(parents=True, exist_ok=True)
    n = n or N_WORLDS
    vocab_of = (lambda w: ('base', 'taught')[w % 2]) if salt == SMOKE_SALT else (lambda w: world_vocab(w, salt))   # smoke: both
    jobs = [(w, world_inputs(w, salt), vocab_of(w), str(out), salt, sub == 'smoke') for w in range(n)]
    with get_context('spawn').Pool(a.workers, initializer=_init) as pool:
        res = pool.map(_record_one, jobs, chunksize=1)
    errs = [r for r in res if 'error' in r]
    ok = [r for r in res if 'error' not in r]
    tot = collections.Counter()
    for r in ok:
        tot.update(r['targets'])
    info = {'worlds': len(res), 'errors': len(errs), 'first_error': errs[:1], 'g_by_vocab': g_of(ok), 'targets': dict(tot),
            'top_levels': dict(collections.Counter(f"{r['vocab']}:{r['top']}" for r in ok)),
            'flagged_share': sum(r['flagged'] for r in ok) / max(1, sum(r['values'] for r in ok)),
            'python_s_per_candidate': sum(r['secs'] for r in ok) / max(1, sum(r['m'] for r in ok))}
    (Path(a.out) / f'{sub}.json').write_text(json.dumps({'info': info, 'records': ok}, indent=1, default=str), encoding='utf-8')
    print(json.dumps(info, default=str))
    if errs:
        sys.exit('record errors: stop')
    return info


def cmd_realism(a):
    """REI's hidden-valid TEACH solutions, tasks regenerated with families.make_task; taught vocabulary; at most
    REALISM_MAX solutions with at least 3 operators (seeded). Counted, not used: CONST-1 literals, exact taught entries,
    small programs; targets below depth 3, on an incomplete level, constant, or missing from the record."""
    import ast
    sys.path.insert(0, str(ROOT / 'experiments' / 'TEACH'))
    import families as TF
    import split
    from exnihilo.cosmos import dump
    rows = []
    for f in sorted(glob.glob(str(ROOT / 'experiments' / 'TEACH' / 'results' / '2026-12-21' / 'solve' / 'rows-w*.jsonl'))):
        for l in Path(f).read_text(encoding='utf-8').splitlines():
            if l.strip():
                r = json.loads(l)
                if r.get('hidden_valid') and r.get('program'):
                    rows.append(r)
    taught = {dump(e['body']) for e in taught_store()['entries']}
    cnt = collections.Counter(); keep = []
    for r in sorted(rows, key=lambda r: r['id']):
        p = ast.literal_eval(r['program']) if isinstance(r['program'], str) else r['program']
        if 'c_' in json.dumps(p):
            cnt['literal'] += 1; continue
        if dump(p) in taught:
            cnt['taught_entry'] += 1; continue
        if len(split.ops(p)) < 3:
            cnt['fewer_than_3_operators'] += 1; continue
        keep.append((r, p))
    random.Random(SEED).shuffle(keep); keep = keep[:REALISM_MAX]
    out = Path(a.out) / 'realism'; out.mkdir(parents=True, exist_ok=True)
    jobs = []
    for k, (r, p) in enumerate(keep):
        _, fam, seed, inst = r['id'].split(':')
        t = TF.make_task(fam, int(inst), int(seed))
        if t is not None:
            jobs.append((100_000 + k, [c['input'] for c in t['cases']], p, str(out)))
    with get_context('spawn').Pool(a.workers, initializer=_init) as pool:
        res = pool.map(_realism_one, jobs, chunksize=1)
    info = {'solutions': len(rows), 'skipped': dict(cnt), 'sampled': len(jobs),
            'used': sum(bool(r.get('used')) for r in res),
            'not_used': dict(collections.Counter(r.get('why') for r in res if not r.get('used'))),
            'errors': [r['error'] for r in res if 'error' in r][:3]}
    (Path(a.out) / 'realism.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info))
    if info['errors']:
        sys.exit('realism errors: stop')


def _realism_one(job):
    w, xs, prog, out = job
    try:
        import replay as RP
        import featk
        from exnihilo import search
        from exnihilo.cosmos import dump
        with vocabulary(_REI[0], 'taught'):
            rec = RP.record(xs, **VOCABS['taught'])
            key = dump(search.outputs(prog, xs))           # the enumerator's own key (errors become undefined values)
        if key not in rec.keys:
            return {'world': w, 'used': False, 'why': 'not in record'}
        v = rec.keys.index(key); top = completed_level(rec, VOCABS['taught']['cap'])
        if rec.vlevel[v] < MIN_DEPTH or rec.vlevel[v] > top or constant_value(key):
            return {'world': w, 'used': False, 'why': 'depth, incomplete level or constant'}
        data = {'rec': rec, 'enc': featk.encode(rec.keys), 'targets': [{'value': v, 'part': 'realism', 'depth': int(rec.vlevel[v])}],
                'world': w, 'vocab': 'taught', 'top': top, 'program': prog, 'xs': xs}
        with gzip.open(Path(out) / f'w{w}.pkl.gz', 'wb') as fh:
            pickle.dump(data, fh)
        return {'world': w, 'used': True}
    except Exception as e:  # noqa: BLE001
        return {'world': w, 'used': False, 'why': 'error', 'error': f'{type(e).__name__}: {e}'}


def cmd_cards(a):
    import cards as C
    from exnihilo import cosmos
    _init(); out = {}
    with vocabulary(_REI[0], 'taught'):
        for name, (ins, o, fn) in sorted(cosmos.OPS.items()):
            if any(k not in ('list', 'number', 'bool') for k in ins) or o not in ('list', 'number'):
                out[name] = C.mine(lambda *x: None, ['other'], 'other', name); continue
            out[name] = C.mine(fn, list(ins), o, name)
        for name in sorted(cosmos.HIGHER):
            out[name] = C.mine(lambda *x: None, ['other'], 'other', name)
    (Path(a.out) / 'cards.json').write_text(json.dumps(out), encoding='utf-8')
    print(json.dumps({'cards': len(out), 'with_facts': sum(any(c['slots']) for c in out.values())}))


# ---- training ---------------------------------------------------------------------------------------------------------
def decisions_of(data, part, drop, rng):
    """protocol decisions: replay.decision (right = new at that level and on a derivation; rebuilds left out; held-out
    operators dropped for train and val), at most MAX_RIGHT right and MAX_WRONG wrong per decision."""
    import replay as RP
    rec, enc = data['rec'], data['enc']; out = []
    for tg in [t for t in data['targets'] if t['part'] == part]:
        t = tg['value']; tf = TargetFeats(enc, rec.keys[t])
        onpath = sorted(set(int(r) for r in rec.res[RP.right(rec, t)]))
        for lvl in range(1, tg['depth'] + 1):
            rows, y = RP.decision(rec, t, lvl, drop_ops=drop)
            if not y.any():
                continue
            pos = [int(r) for r, yy in zip(rows, y) if yy]; neg = [int(r) for r, yy in zip(rows, y) if not yy]
            pos = rng.sample(pos, min(MAX_RIGHT, len(pos))); neg = rng.sample(neg, min(MAX_WRONG, len(neg)))
            sel = np.array(pos + neg); A = rec.args[sel]
            T, D = tf.TD(A)
            out.append({'vocab': data['vocab'], 'level': lvl, 'op': [rec.names[i] for i in rec.op[sel]],
                        'ck': [[(int(tf.code[a]), int(tf.kind[a])) if a >= 0 else (-1, -1) for a in A[j]] for j in range(len(sel))],
                        'X': tf.X(A), 'T': T.astype(np.uint8), 'D': D.astype(np.uint8),
                        'y': [1] * len(pos) + [0] * len(neg), 'n_level': int((rec.level == lvl).sum()),
                        'vpos': [(int(tf.code[v]), int(tf.kind[v])) for v in onpath[:MAX_RIGHT]],
                        'vneg': [(int(tf.code[v]), int(tf.kind[v])) for v in rng.sample(range(rec.n), min(MAX_WRONG, rec.n)) if v not in onpath]})
    return out


def dense_inputs(decs, M):
    import arms
    X = np.concatenate([d['X'] for d in decs]); T = np.concatenate([d['T'] for d in decs]).astype(float)
    D = np.concatenate([d['D'] for d in decs]).astype(float)
    ops = [o for d in decs for o in d['op']]
    desc = np.array([M['descs'].get(o, np.zeros(M['ddim'], np.uint8)) for o in ops])
    y = np.concatenate([np.array(d['y']) for d in decs]); g = np.concatenate([np.full(len(d['y']), k) for k, d in enumerate(decs)])
    return arms.features(X, T, D, desc), T, D, ops, y, g


def cmd_train(a):
    import arms
    from exnihilo import guidance
    out = Path(a.out); t0 = time.perf_counter()
    cards = json.loads((out / 'cards.json').read_text(encoding='utf-8'))
    descs = {n: arms.descriptor(c) for n, c in cards.items()}
    M = {'descs': descs, 'ddim': len(next(iter(descs.values()))), 'train_s': {}}
    drop = held_ops(); decs, vdecs, progs = [], [], []
    for w in worlds_in(out):
        data = load(out, w); rng = random.Random(_hint(SALT, 'decisions', w))
        decs += decisions_of(data, 'train', drop, rng); vdecs += decisions_of(data, 'val', drop, rng)
        progs += [data['rec'].programs[t['value']] for t in data['targets'] if t['part'] == 'train']
    if not decs:
        sys.exit('no training decisions: stop')
    if len(decs) > MAX_DECISIONS:
        decs = random.Random(SEED).sample(decs, MAX_DECISIONS)
    if len(vdecs) > MAX_DECISIONS:
        vdecs = random.Random(SEED + 1).sample(vdecs, MAX_DECISIONS)
    M['n_decisions'] = len(decs); M['train_programs'] = progs; M['t_decisions_s'] = time.perf_counter() - t0

    def timed(name, f):
        tt = time.perf_counter(); r = f(); M['train_s'][name] = time.perf_counter() - tt; return r
    M['PRE'] = timed('PRE', lambda: PreTable(descs).fit(decs))
    M['VALUE'] = timed('VALUE', lambda: ValueTable().fit([(c, 1.0) for d in decs for c in d['vpos']] + [(c, 0.0) for d in decs for c in d['vneg']]))
    M['FREQ'] = collections.Counter(o for d in decs for o, y in zip(d['op'], d['y']) if y)
    M['G2'] = (guidance.fit_context(progs), 2)
    F, T, D, ops, y, g = dense_inputs(decs, M)
    M['LOGREG'] = timed('LOGREG', lambda: Dense('logreg').fit(F, y, g)); M['MLP'] = timed('MLP', lambda: Dense('mlp').fit(F, y, g))
    tr1 = timed('TREE1', lambda: arms.Trees(200).fit(F, y, g))
    s1 = tr1.score(F); top = np.zeros(len(y), bool)
    for k in np.unique(g):
        j = np.flatnonzero(g == k); top[j[np.argsort(-s1[j], kind='stable')[:10]]] = True
    keep = top | (y > 0)
    tr2 = timed('TREE2', lambda: arms.Trees(200).fit(F[keep], y[keep], g[keep]))
    Fv, yv, gv = (None, None, None)
    if vdecs:
        Fv, _, _, _, yv, gv = dense_inputs(vdecs, M)

    def top10(tr):
        if Fv is None:
            return 0.0
        sc = tr.score(Fv); hit = 0
        for k in np.unique(gv):
            j = np.flatnonzero(gv == k); hit += yv[j[np.argsort(-sc[j], kind='stable')[:10]]].any()
        return hit / len(np.unique(gv))
    M['tree_n'] = {}; M['TREE'] = {}
    for name, tr in (('TREE1', tr1), ('TREE2', tr2)):
        n = max((50, 100, 200), key=lambda n: (top10(tree_prefix(tr, n)), -n)); M['tree_n'][name] = n
        M['TREE'][name] = tree_prefix(tr, n)
    M['MB'] = {}
    for mode in ('random', 'learned', 'none', 'dense'):
        def fit_mb(mode=mode):
            mb = arms.Mushroom(mode); ks = np.unique(g)
            j = np.isin(g, ks[:600]); mb.partial_fit(F[j], y[j], g[j])     # a first batch of 600 decisions (learned expansion)
            for k in ks[600:]:
                j = g == k; mb.partial_fit(F[j], y[j], g[j])
            return mb
        M['MB'][mode] = timed(f'MB-{mode}', fit_mb)
    M['SOFT'] = arms.SoftCards(cards)
    # z-scales: mean and standard deviation of each arm's scores over training candidates
    pre_s = np.concatenate([M['PRE'].score_rows(d['op'], d['ck']) for d in decs])
    sc = {'FREQ': np.array([math.log1p(M['FREQ'].get(o, 0)) for o in ops]), 'PRE': pre_s,
          'SOFT': M['SOFT'].score(T, D, ops), 'LOGREG': M['LOGREG'].score(F), 'MLP': M['MLP'].score(F),
          'TREE1': M['TREE']['TREE1'].score(F), 'TREE2': M['TREE']['TREE2'].score(F),
          **{f'MB-{k}': v.score(F) for k, v in M['MB'].items()}, 'RANDOM': np.random.default_rng(SEED).random(len(y))}
    M['zscale'] = {k: (float(np.mean(v)), float(np.std(v)) or 1.0) for k, v in sc.items()}
    # constant log Z per level, arm, multiplier and vocabulary: log mean N_level + log mean exp(mult * z) over WRONG rows
    lvl = np.concatenate([np.full(len(d['y']), d['level']) for d in decs]); voc = np.array([d['vocab'] for d in decs for _ in d['y']])
    nlev = collections.defaultdict(list)
    for d in decs:
        nlev[(d['vocab'], d['level'])].append(d['n_level'])
    M['logZ'] = {}
    for arm, v in sc.items():
        z = (v - M['zscale'][arm][0]) / M['zscale'][arm][1]
        for mult in MULTS:
            for vc in VOCABS:
                tab = {}
                for L in range(1, 5):
                    j = (lvl == L) & (voc == vc) & (y == 0)
                    if j.any() and nlev.get((vc, L)):
                        e = mult * z[j]
                        tab[L] = float(math.log(np.mean(nlev[(vc, L)])) + e.max() + math.log(np.mean(np.exp(e - e.max()))))
                M['logZ'][(arm, mult, vc)] = tab
    with open(out / 'models.pkl', 'wb') as fh:
        pickle.dump(M, fh)
    (out / 'tree_n.json').write_text(json.dumps(M['tree_n']), encoding='utf-8')
    print(json.dumps({'decisions': len(decs), 'val_decisions': len(vdecs), 'rows': int(len(y)), 'right': int(y.sum()),
                      'train_s': M['train_s'], 'tree_n': M['tree_n']}))


# ---- constants (measured before any choice on val) ---------------------------------------------------------------------
def _median3(f):
    ts = []
    for _ in range(3):
        t0 = time.perf_counter(); n = f(); ts.append((time.perf_counter() - t0) / max(1, n))
    return float(np.median(ts))


def _time3(f):
    """Median of 3 wall times of f()."""
    ts = []
    for _ in range(3):
        t0 = time.perf_counter(); f(); ts.append(time.perf_counter() - t0)
    return float(np.median(ts))


def _constants_one(job):
    """One process's measurements (all processes run at once, so the load matches the replay's: protocol v3)."""
    out, k = job
    from rei import backend, solver, work as W
    import featk
    out = Path(out)
    backend.apply('native3')
    from rei.native_enum import NativeEnumerator
    res = {}; ws = worlds_in(out); datas = [load(out, w) for w in ws[:6]]

    def tnative():                     # only e.run is timed; the constructor and the warm-up run(0.0) are not
        secs = ex = gen = 0
        with solver.language(), solver.ab_ctx():
            for d in datas:
                xs = d['xs']
                e = NativeEnumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0)
                m = W.Meter()
                with W.work_mode(m):
                    t0 = time.perf_counter(); e.run(2.0, max_level=3); secs += time.perf_counter() - t0
                ex += int(m.c.get('executed', 0)); gen += int(m.c.get('generated', 0))
        return secs, ex, gen
    tn = [tnative() for _ in range(3)]
    res['t_native_us'] = float(np.median([s / max(1, e) for s, e, _ in tn])) * 1e6          # per executed candidate
    res['t_native_generated_us'] = float(np.median([s / max(1, g) for s, _, g in tn])) * 1e6  # per generated (reported)
    subs = []
    for d in datas:                    # the kernel's cost on the values it encodes (flagged ones are charged at Python time)
        if len(subs) == 2:
            break
        keys = [kk for kk, fl in zip(d['rec'].keys, d['enc']['flag']) if not fl]
        t = next((tg['value'] for tg in d['targets'] if not target_flagged(d['enc'], d['rec'].keys[tg['value']])), None)
        if t is not None and keys:
            subs.append((featk.encode(keys), d['rec'].keys[t], len(keys)))
    if not subs:
        raise RuntimeError('no record among the six has a target the kernel can encode: kernel cost cannot be measured')
    if not featk.load():
        raise RuntimeError('native feature kernel not built')

    def kern(want_rel):
        def f():
            n = 0
            for enc, tkey, nk in subs:
                featk.features(enc, tkey, want_rel, native=True); n += nk
            return n
        return f
    res['us_per_value_bits'] = _median3(kern(False)) * 1e6
    res['us_per_value_all'] = _median3(kern(True)) * 1e6
    d0 = next(d for d in datas if any(not target_flagged(d['enc'], d['rec'].keys[tg['value']]) for tg in d['targets']))
    t0v = next(tg['value'] for tg in d0['targets'] if not target_flagged(d0['enc'], d0['rec'].keys[tg['value']]))
    ks = d0['rec'].keys[:2000]
    res['encode_us_per_value'] = _median3(lambda: (featk.encode(ks), len(ks))[1]) * 1e6   # descriptive: JSON to kernel arrays
    res['python_us_per_value_bits'] = _median3(lambda: (featk.python_features(ks, d0['rec'].keys[t0v], False), len(ks))[1]) * 1e6
    res['python_us_per_value_all'] = _median3(lambda: (featk.python_features(ks, d0['rec'].keys[t0v], True), len(ks))[1]) * 1e6
    M = pickle.loads((out / 'models.pkl').read_bytes())
    tf = TargetFeats(d0['enc'], d0['rec'].keys[t0v])
    m = len(d0['rec'].res); one = np.array([0]); big = np.arange(m)
    res['us_per_choice'] = {}; res['fixed_us_per_target'] = {}
    for arm in FIXED_ARMS:             # intercept (1 row) = per-target fixed time; slope over the record = per choice
        rng = np.random.default_rng(SEED)
        t1 = _time3(lambda arm=arm: score_arm(arm, M, d0['rec'], tf, rng, rows=one))
        tN = _time3(lambda arm=arm: score_arm(arm, M, d0['rec'], tf, rng, rows=big))
        res['fixed_us_per_target'][arm] = t1 * 1e6
        res['us_per_choice'][arm] = max(0.0, tN - t1) / max(1, m - 1) * 1e6
    for kk, v in (('SOFT+TASK', 'SOFT'), ('LIVE', 'PRE'), ('PRE+LIVE', 'PRE')):
        res['us_per_choice'][kk] = res['us_per_choice'][v]; res['fixed_us_per_target'][kk] = res['fixed_us_per_target'][v]
    res['record_rows'] = m
    return res


def cmd_constants(a):
    """t_native (REI's native enumerator, per EXECUTED candidate, only e.run timed; per generated reported), the kernel's
    and Python's cost per value, and each arm's scoring cost as a per-target intercept plus a per-choice slope. Measured in
    W processes at once (the replay's load), each a median of 3; the median over processes is kept."""
    out = Path(a.out); W_ = max(1, a.workers)
    with get_context('spawn').Pool(W_, initializer=_init) as pool:
        runs = pool.map(_constants_one, [(str(out), k) for k in range(W_)], chunksize=1)
    res = {}
    for key in runs[0]:
        v = runs[0][key]
        if isinstance(v, dict):
            res[key] = {kk: float(np.median([r[key][kk] for r in runs])) for kk in v}
        else:
            res[key] = float(np.median([r[key] for r in runs]))
    res['processes'] = W_
    bad = [k for k in ('t_native_us', 'us_per_value_bits', 'us_per_value_all') if not res[k] > 0]
    if bad:
        sys.exit(f'constants not above 0: {bad}: stop')
    res['t_python_us'] = json.loads((out / 'records.json').read_text(encoding='utf-8'))['info']['python_s_per_candidate'] * 1e6
    res['note'] = ('gate: native kernel per encodable value, Python per flagged value, numpy scoring as intercept per target '
                   'plus slope per choice, in-task time as measured, over t_native per executed candidate; all measured with '
                   'W processes at once. Descriptive: Python per value, t_python, encode_us_per_value.')
    (out / 'constants.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res))


# ---- replay -----------------------------------------------------------------------------------------------------------
def variants(arm):
    if arm in ('PRE', 'SOFT', 'TREE1', 'TREE2', 'MB-random', 'MB-learned', 'MB-none', 'MB-dense', 'FREQ', 'LOGREG', 'MLP'):
        v = [(arm, f, m, False) for f in KEYS for m in MULTS]
        if arm == 'PRE':
            v += [('PRE', 'path', m, True) for m in MULTS]              # restarts: a value bonus on path keys
        return v
    if arm == 'LIVE':
        return [('LIVE', 'level', m, False) for m in MULTS]
    if arm == 'SOFT+TASK':
        return [('SOFT+TASK', 'level', m, w) for w in (5.0, 20.0, 80.0) for m in (1, 4)]
    if arm == 'RANDOM':
        return [('RANDOM', 'level', 1, False)]
    if arm == 'PRE+LIVE':
        return [('PRE+LIVE', 'level', 4, False)]
    return [(arm, None, None, None)]


CANDIDATES = {'PRE': ['PRE'], 'LIVE': ['LIVE'], 'SOFT': ['SOFT', 'SOFT+TASK'], 'TREE': ['TREE1', 'TREE2'],
              'MB': ['MB-random', 'MB-learned']}
TUNED_REFS = ('FREQ', 'LOGREG', 'MLP', 'MB-none', 'MB-dense')


def run_variant(v, data, M, tf, t, scores):
    import replay as RP
    arm, form, mult, extra = v; rec = data['rec']; vocab = data['vocab']; fixed_s = 0.0
    if arm == 'TODAY':
        taken, scored, values, ok = RP.replay(rec, t, rec.level.astype(float))
    elif arm == 'UNIFORM':
        taken, scored, values, ok = RP.replay(rec, t, RP.path_keys(rec, np.ones(len(rec.res))))
    elif arm == 'G2':
        taken, scored, values, ok = RP.replay(rec, t, g2_keys(rec, M))
    elif arm in ('LIVE', 'SOFT+TASK', 'PRE+LIVE'):
        start = pickle.loads(pickle.dumps(M['PRE'])) if arm == 'PRE+LIVE' else None
        la = LiveArm(arm, M, rec, data['enc'], tf, t, mult, weight=extra if arm == 'SOFT+TASK' else 20.0, start=start)
        taken, scored, values, ok = heap_replay(rec, t, la.key, la.checkpoint)
        fixed_s = la.fixed_s
    else:
        mu, sd = M['zscale'][arm]; z = (scores[arm] - mu) / sd
        bonus = None
        if arm == 'PRE' and extra is True:                 # the restart bonus: charged as fixed time
            tb = time.perf_counter(); bonus = np.maximum(0.0, M['VALUE'].logit_all(tf.code, tf.kind)); fixed_s += time.perf_counter() - tb
        taken, scored, values, ok = RP.replay(rec, t, keys_for(arm, z, mult, form, rec, M, vocab, bonus))
    return {'taken': int(taken), 'scored': int(scored), 'values': int(values), 'built': bool(ok), 'fixed_s': fixed_s}


def charge(r, arm, C, mode='gate'):
    """Work in candidates. gate: taken + (scored x us per choice + built values x us per value + the arm's per-target
    scoring time + fixed Python time) / t_native, where us per value is the native kernel's for encodable values and
    Python's for the flagged share (all values when the target itself cannot be encoded). us per choice and the
    per-target time are the slope and intercept of the arm's scoring time over rows. picks: taken only. python_native / python_python: Python per value, over t_native /
    over t_python (descriptive)."""
    if arm == 'TODAY' or mode == 'picks':
        return float(r['taken'])
    rel = arm in USES_REL
    choice = 0.0 if arm in ('UNIFORM', 'G2') else C['us_per_choice'].get(arm, 0.0)
    if mode in ('gate', 'gate_encode'):
        f = r.get('flag_share', 0.0)
        val = ((1 - f) * (C['us_per_value_all'] if rel else C['us_per_value_bits'])
               + f * (C['python_us_per_value_all'] if rel else C['python_us_per_value_bits']))
        unit = C['t_native_us']
    else:
        val = C['python_us_per_value_all'] if rel else C['python_us_per_value_bits']
        unit = C['t_native_us'] if mode == 'python_native' else C['t_python_us']
    if arm in NO_FEATURES:
        val = 0.0
    per_target = 0.0 if arm in ('UNIFORM', 'G2') else C.get('fixed_us_per_target', {}).get(arm, 0.0)
    if mode == 'gate_encode' and arm not in NO_FEATURES:
        val += C.get('encode_us_per_value', 0.0)             # descriptive: the JSON-to-kernel encoding charged too
    return r['taken'] + (r['scored'] * choice + r['values'] * val + per_target + r['fixed_s'] * 1e6) / unit


def m1(rec, t, score):
    """Rank of the best right candidate at the target's own level (replay.decision labels), ties by today's order."""
    import replay as RP
    rows, y = RP.decision(rec, t, int(rec.vlevel[t]))
    if not y.any():
        return None
    s = score[rows]; best = s[y > 0].max(); j = int(np.flatnonzero((y > 0) & (s == best))[0])
    return int((s > best).sum() + (s[:j] == best).sum() + 1)


def _replay_world(job):
    out, w, part, sub, arm_list = job
    try:
        data = load(out, w, sub); M = pickle.loads((Path(out) / 'models.pkl').read_bytes())
        C = json.loads((Path(out) / 'constants.json').read_text(encoding='utf-8'))
        rec = data['rec']; rows = []
        for tg in [tg for tg in data['targets'] if tg['part'] == part]:
            t = tg['value']; tt0 = time.perf_counter()
            tf = TargetFeats(data['enc'], rec.keys[t]); rng = np.random.default_rng(_hint(SALT, 'random', w, t))
            # values the kernel cannot encode (kind 3) are computed and charged at Python time; the replay returns a count
            # of built values, not the set, so the charge uses their share among values kept up to the target's level
            upto = rec.vlevel <= tg['depth']; flag_share = float(data['enc']['flag'][upto].mean()) if upto.any() else 0.0
            if target_flagged(data['enc'], rec.keys[t]):
                flag_share = 1.0                           # features() then computes every value in Python
            scores, score_s = {}, {}
            base_s = time.perf_counter() - tt0                 # features, charged to the TODAY row's secs for the projection
            for arm in sorted({v[0] for v in arm_list if v[0] in FIXED_ARMS}):
                ts = time.perf_counter(); scores[arm] = score_arm(arm, M, rec, tf, rng); score_s[arm] = time.perf_counter() - ts
            nvar = collections.Counter(v[0] for v in arm_list)
            today = run_variant(('TODAY', None, None, None), data, M, tf, t, scores)
            for v in arm_list:
                ts = time.perf_counter()
                r = today if v[0] == 'TODAY' else run_variant(v, data, M, tf, t, scores)
                r = {**r, 'secs': time.perf_counter() - ts + score_s.get(v[0], 0.0) / nvar[v[0]] + (base_s if v[0] == 'TODAY' else 0.0)}
                row = {'world': w, 'target': t, 'depth': tg['depth'], 'vocab': data['vocab'], 'part': part,
                       'arm': v[0], 'form': v[1], 'mult': v[2], 'extra': str(v[3]), **r, 'today': today['taken'],
                       'flag_share': flag_share}
                for mode in ('gate', 'gate_encode', 'picks', 'python_native', 'python_python'):
                    row[f'work_{mode}'] = charge(r, v[0], C, mode)
                if v[0] in scores:
                    row['m1'] = m1(rec, t, scores[v[0]])
                elif v[0] == 'TODAY':
                    row['m1'] = m1(rec, t, -np.arange(len(rec.res), dtype=float))
                rows.append(row)
        return rows, None
    except Exception as e:  # noqa: BLE001
        import traceback
        return [], f'{type(e).__name__}: {e} | {traceback.format_exc()[-500:]}'


def arm_list_for(part, out):
    if part == 'val':
        names = [a for c in CANDIDATES.values() for a in c] + ['UNIFORM', 'G2', 'RANDOM'] + list(TUNED_REFS) + ['PRE+LIVE']
        return [('TODAY', None, None, None)] + [v for a in names for v in variants(a)]
    ch = json.loads((Path(out) / 'choice.json').read_text(encoding='utf-8'))['chosen']
    return ([('TODAY', None, None, None), ('UNIFORM', None, None, None), ('G2', None, None, None), ('RANDOM', 'level', 1, False)]
            + [tuple(v) for v in ch.values()] + [('PRE+LIVE', 'level', 4, False)])


def overlap_for(out, part, sub='records'):
    import replay as RP
    M = pickle.loads((Path(out) / 'models.pkl').read_bytes())
    test = []
    for w in worlds_in(out, sub):
        d = load(out, w, sub)
        test += [d['rec'].programs[t['value']] for t in d['targets'] if t['part'] == part]
    return RP.overlap(M['train_programs'], test)


def cmd_replay(a):
    out = Path(a.out); sub = 'realism' if a.part == 'realism' else 'records'
    ws = worlds_in(out, sub); al = arm_list_for('val' if a.part == 'val' else 'test', out)
    jobs = [(str(out), w, a.part, sub, al) for w in ws]
    with get_context('spawn').Pool(a.workers, initializer=_init) as pool:
        res = pool.map(_replay_world, jobs, chunksize=1)
    errors = [e for _, e in res if e]
    rows = [r for rs, _ in res for r in rs]
    with open(out / f'replay-{a.part}.jsonl', 'w', encoding='utf-8') as fh:
        for r in rows:
            fh.write(json.dumps(r) + '\n')
    ov = overlap_for(out, a.part, sub)
    (out / f'overlap-{a.part}.json').write_text(json.dumps(ov, indent=1), encoding='utf-8')
    cpu = collections.defaultdict(float)
    for r in rows:
        cpu[r['arm']] += r['secs']
    print(json.dumps({'part': a.part, 'worlds': len(jobs), 'rows': len(rows), 'targets': len({(r['world'], r['target']) for r in rows}),
                      'errors': len(errors), 'overlap': ov, 'cpu_s': round(sum(cpu.values()), 1),
                      'cpu_s_by_arm': {k: round(v, 1) for k, v in sorted(cpu.items())}}))
    if errors:
        print(errors[0]); sys.exit('replay errors: stop')
    if a.part in ('val', 'test') and (ov['same_program'] or ov['same_up_to_constants'] or ov['same_family']):
        sys.exit(f'overlap on {a.part} is not 0: the split is broken and the result does not count')


def factor_table(rows, mode='gate'):
    import replay as RP
    by = collections.defaultdict(list)
    for r in rows:
        by[(r['arm'], r['form'], r['mult'], r['extra'])].append(r)
    res = {}
    for k, rs in by.items():
        g = [{'work': max(1.0, r[f'work_{mode}']), 'built': r['built']} for r in rs]
        td = [{'work': max(1.0, r['today'])} for r in rs]
        s = RP.summary(g, td, [r['world'] for r in rs])
        m1s = [r['m1'] for r in rs if r.get('m1') is not None]
        s.update(M1_top10=(sum(x <= 10 for x in m1s) / len(m1s)) if m1s else None,
                 M1_top100=(sum(x <= 100 for x in m1s) / len(m1s)) if m1s else None)
        res['|'.join(map(str, k))] = s
    return res


def vkey(v):
    return '|'.join(map(str, (v[0], v[1], v[2], str(v[3]))))


def cmd_choose(a):
    out = Path(a.out)
    rows = [json.loads(l) for l in (out / 'replay-val.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    tab = factor_table(rows, 'gate'); chosen = {}

    def best(arms_):
        cands = [(v, tab.get(vkey(v), {}).get('factor', 0)) for a_ in arms_ for v in variants(a_)]
        return max(cands, key=lambda x: x[1])[0]
    for cand, arms_ in CANDIDATES.items():
        chosen[cand] = best(arms_)
    for ref in TUNED_REFS:
        chosen['_ref_' + ref] = best([ref])
    (out / 'choice.json').write_text(json.dumps({'chosen': chosen, 'val_gate': tab}, indent=1, default=str), encoding='utf-8')
    print(json.dumps({'chosen': chosen}, default=str))


def cmd_summary(a):
    out = Path(a.out)
    rows = [json.loads(l) for l in (out / 'replay-test.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    ch = json.loads((out / 'choice.json').read_text(encoding='utf-8'))['chosen']
    tabs = {m: factor_table(rows, m) for m in ('gate', 'gate_encode', 'picks', 'python_native', 'python_python')}
    rec = json.loads((out / 'records.json').read_text(encoding='utf-8'))['info']
    g2 = tabs['gate'].get(vkey(('G2', None, None, None)), {}).get('factor', 0)
    fr = tabs['gate'].get(vkey(ch['_ref_FREQ']), {}).get('factor', 0)
    verdicts = {}
    for cand in CANDIDATES:
        k = vkey(ch[cand]); s = tabs['gate'].get(k, {}); f = s.get('factor'); p = tabs['picks'].get(k, {}).get('factor')
        verdicts[cand] = {'variant': ch[cand], 'factor': f, 'interval': [s.get('low'), s.get('high')], 'G2': g2, 'FREQ': fr,
                          'picks_only': p, 'factor_with_encode': tabs['gate_encode'].get(k, {}).get('factor'), 'fails_on': None if (f or 0) >= BAR else ('ranking (picks only below 5)' if (p or 0) < BAR else 'cost (picks pass, charge fails)'),
                          'exceeds_g': {v: (f or 0) > x['g'] for v, x in rec['g_by_vocab'].items()},
                          'interval_tells_5_from_3': bool(s.get('low') and s['high'] / s['low'] < 5 / 3),
                          'passes': bool(f is not None and f >= BAR and f > g2 and f > fr)}
    extra = {}
    for part in ('new_ops', 'realism'):
        f = out / f'replay-{part}.jsonl'
        if f.exists():
            pr = [json.loads(l) for l in f.read_text(encoding='utf-8').splitlines() if l.strip()]
            extra[part] = {m: factor_table(pr, m) for m in ('gate', 'picks')}
            extra[part]['overlap'] = json.loads((out / f'overlap-{part}.json').read_text(encoding='utf-8'))
    s = {'bar': BAR, 'g_by_vocab': rec['g_by_vocab'], 'constants': json.loads((out / 'constants.json').read_text(encoding='utf-8')),
         'test': tabs, 'by_depth': {d: factor_table([r for r in rows if r['depth'] == d], 'gate') for d in sorted({r['depth'] for r in rows})},
         'by_vocab': {v: factor_table([r for r in rows if r['vocab'] == v], 'gate') for v in VOCABS},
         'overlap_test': json.loads((out / 'overlap-test.json').read_text(encoding='utf-8')), 'verdicts': verdicts, 'extra': extra,
         'ceiling_note': 'ASK-RETRY: 15 of 410 failed dev592 tasks opened at 6 times the work (not 5), real tasks, unchanged order',
         'verdict': ('GO (' + ', '.join(c for c, v in verdicts.items() if v['passes']) + ')') if any(v['passes'] for v in verdicts.values()) else 'NO-GO: stop and report'}
    (out / 'offline.json').write_text(json.dumps(s, indent=1, default=str), encoding='utf-8')
    print(json.dumps({'verdict': s['verdict'], 'verdicts': verdicts}, default=str))


# ---- smoke (separate salt; never val/test worlds; no M3 printed) ---------------------------------------------------------
def cmd_smoke(a):
    import replay as RP
    info = cmd_records(a, salt=SMOKE_SALT, n=int(os.environ.get('GUIDE2B_SMOKE_WORLDS', 6)), sub='smoke')
    out = Path(a.out); lines = []; progs = []
    for w in worlds_in(out, 'smoke'):
        d = load(out, w, 'smoke'); rec = d['rec']; rights = []
        progs += [rec.programs[t['value']] for t in d['targets']]
        for tg in d['targets'][:3]:
            for lvl in range(1, tg['depth'] + 1):
                rows, y = RP.decision(rec, tg['value'], lvl, drop_ops=held_ops())
                rights.append(int(y.sum()))
        import dataclasses
        rng = np.random.default_rng(w); same = True
        cases = [(rec, tg['value']) for tg in d['targets'][:2]]
        if d['targets']:                              # unreachable: the same record without the target's producers
            t0 = d['targets'][0]['value']; cut = rec.res != t0
            cases.append((dataclasses.replace(rec, op=rec.op[cut], args=rec.args[cut], res=rec.res[cut], level=rec.level[cut]), t0))
        for r, t in cases:
            keyz = rng.random(len(r.res)) * 3 + r.level
            r1 = RP.replay(r, t, keyz); r2 = heap_replay(r, t, lambda rows: keyz[rows])
            same &= tuple(map(int, r1[:3])) + (bool(r1[3]),) == tuple(map(int, r2[:3])) + (bool(r2[3]),)
        lines.append({'world': w, 'vocab': d['vocab'], 'levels': np.bincount(rec.level).tolist(), 'top': d['top'],
                      'growth': RP.growth(rec), 'targets': len(d['targets']),
                      'right_per_decision': {'median': float(np.median(rights)) if rights else None, 'max': max(rights) if rights else None},
                      'heap_equals_replay': bool(same)})
    half = len(progs) // 2
    s = {'records': info, 'worlds': lines, 'overlap_first_half_vs_second_half': RP.overlap(progs[:half], progs[half:])}
    (out / 'smoke.json').write_text(json.dumps(s, indent=1, default=str), encoding='utf-8'); print(json.dumps(s, default=str))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('records', 'realism', 'cards', 'train', 'constants', 'replay', 'choose', 'summary', 'smoke'))
    ap.add_argument('--out', required=True); ap.add_argument('--workers', type=int, default=2); ap.add_argument('--part', default='val')
    a = ap.parse_args(argv)
    {'records': cmd_records, 'realism': cmd_realism, 'cards': cmd_cards, 'train': cmd_train, 'constants': cmd_constants,
     'replay': cmd_replay, 'choose': cmd_choose, 'summary': cmd_summary, 'smoke': cmd_smoke}[a.cmd](a)


if __name__ == '__main__':
    import guide2b              # run as the module, so pickled models name guide2b.PreTable, not __main__.PreTable
    guide2b.main(sys.argv[1:])
