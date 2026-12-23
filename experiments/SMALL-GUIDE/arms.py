"""The ranker arms GUIDE-2's offline step lacks (protocol v2). numpy only, deterministic, no REI import, never run here.

Common input. A decision = one candidate set; g[i] is the decision of row i and y[i] = 1 if the candidate is right.
  X[n, F]   binary features of the candidates (uint8) = features(...): argument bits, card bits, their matches; no operator name
  T, D      only for SoftCards: [n, slots, R] how many examples the relation held on / was defined on, R = cards.RELATIONS
  op[n]     operator name per row (SoftCards only)
Every arm: fit(...) on training decisions, score(...) -> higher is better. Ties go to today's order (stable sort).

  SOFT, SOFT+TASK     SoftCards; +TASK also counts the steps already taken inside the task (observe)
  TREE                Trees on X; `rounds=2` retrains on decisions replayed with round 1
  MB-RANDOM           Mushroom('random'): sparse random expansion, top 5 % of cells active, ridge readout
  MB-LEARNED          Mushroom('learned'): the same layer with trained input weights, same width, sparsity and readout
  MB-NONE (control)   Mushroom('none'): the same ridge readout on X itself, no expansion
  MB-DENSE (control)  Mushroom('dense'): dense random expansion with the same number of multiplications as MB-RANDOM
"Equal total cost" needs no padding: M3 charges the guide's own time, so MB-NONE gets the time it saves back as search.
The mushroom arm counts as ONE arm. Its headline is MB-RANDOM or MB-LEARNED, whichever wins on validation; a gain is
credited to the sparse layer only if that one beats MB-NONE and MB-DENSE on test.
"""
import numpy as np

import cards as C

M_CELLS, K_IN, ACTIVE, RIDGE, SEED = 1024, 6, 0.05, 1.0, 0


def _sig(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))


def weights(y, g):
    """Each decision counts the same; inside it, right and wrong candidates share the weight equally."""
    _, g = np.unique(g, return_inverse=True); y = np.asarray(y) > 0
    pos = np.bincount(g, y); neg = np.bincount(g, ~y)
    w = np.where(y, .5 / np.maximum(pos[g], 1), .5 / np.maximum(neg[g], 1))
    return w * len(w) / w.sum()


# ---- soft cards -----------------------------------------------------------------------------------------------------------
class SoftCards:
    """Naive Bayes over the counts behind the cards: how much likelier are the relations seen between this argument and the
    target under this operator than under operators in general? Needs no training; a new operator needs only its card."""

    def __init__(self, cards, slots=3):
        self.R = {r: i for i, r in enumerate(C.RELATIONS)}; self.slots = slots
        self.t, self.d = {}, {}
        for name, c in cards.items():
            self.add(name, c)

    def add(self, name, card):
        t = np.zeros((self.slots, len(self.R))); d = t.copy()
        for s, cnt in enumerate(card['counts'][:self.slots]):
            for r, (a, b) in cnt.items():
                t[s, self.R[r]] = a; d[s, self.R[r]] = b
        self.t[name], self.d[name] = t, d; self._bg = None

    def observe(self, name, T, D, weight=20.0):
        """In-task learning: a value just built is a solved task; T, D [slots, R] = its relations to its own arguments,
        as SHARES of the examples (divide the counts by the number of examples).
        `weight`: how many mined runs one observed step is worth (chosen on validation). Work on a copy() per task."""
        self.t[name] = self.t[name] + weight * T; self.d[name] = self.d[name] + weight * D; self._bg = None

    def copy(self):
        o = SoftCards({}, self.slots); o.t, o.d = dict(self.t), dict(self.d); return o

    def _background(self):
        if getattr(self, '_bg', None) is None:
            p = [np.where(self.d[n] > 0, self.t[n] / np.maximum(self.d[n], 1), np.nan) for n in self.t]
            with np.errstate(all='ignore'):
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore', RuntimeWarning); m = np.nanmean(np.array(p), axis=0)
            self._bg = np.clip(np.nan_to_num(m, nan=.5), .02, .98)
        return self._bg

    def score(self, T, D, op):
        q = self._background(); out = np.zeros(len(op)); op = np.asarray(op)
        for name in np.unique(op):
            i = op == name
            if name not in self.t:
                continue                                        # unknown operator: neutral
            p = np.clip((self.t[name] + 1) / (self.d[name] + 2), .002, .998)
            a = np.where(self.d[name] > 0, np.log(p / q), 0.0); b = np.where(self.d[name] > 0, np.log((1 - p) / (1 - q)), 0.0)
            Dn = np.maximum(D[i], 1)
            out[i] = ((T[i] * a + (D[i] - T[i]) * b) / Dn).sum(axis=(1, 2)) / np.maximum((D[i] > 0).sum(axis=(1, 2)), 1)
        return out


def descriptor(card, slots=3):
    """An operator described by its facts instead of its name: bits for slot facts, joint facts and image facts."""
    v = [r in (card['slots'][s] if s < len(card['slots']) else ()) for s in range(slots) for r in C.RELATIONS]
    return np.array(v + [j in card['joint'] for j in C.JOINT] + [i in card['image'] for i in C.IMAGE], dtype=np.uint8)


def features(X, T, D, desc):
    """Shared input of EVERY arm on X (trees, mushroom and its controls, logistic regression, MLP). X alone describes only the
    arguments, so all operators applied to the same arguments would tie. desc[n, *] = descriptor(card) of each row's operator.
    Added: the descriptor, and per slot and relation "the card requires it and it holds" / "... and it is violated"."""
    n = len(X); f = np.asarray(desc)[:, :T.shape[1] * T.shape[2]].astype(bool); T, D = T.reshape(n, -1), D.reshape(n, -1)
    return np.hstack([X, desc, f & (D > 0) & (T == D), f & (T < D)]).astype(np.uint8)


# ---- boosted trees on binary features -----------------------------------------------------------------------------------------
class Trees:
    """Gradient boosting, logistic loss, second-order leaves, depth-limited trees over binary features."""

    def __init__(self, n=100, depth=3, lr=0.15, lam=1.0, min_child=5.0):
        self.n, self.depth, self.lr, self.lam, self.mc = n, depth, lr, lam, min_child

    def _grow(self, X, gr, h, idx, depth):
        G, H = gr[idx].sum(), h[idx].sum(); leaf = -G / (H + self.lam)
        if depth == 0 or H < 2 * self.mc:
            return float(leaf)
        A = X[idx]; G1 = gr[idx] @ A; H1 = h[idx] @ A; G0, H0 = G - G1, H - H1
        gain = G1 ** 2 / (H1 + self.lam) + G0 ** 2 / (H0 + self.lam) - G ** 2 / (H + self.lam)
        gain[(H1 < self.mc) | (H0 < self.mc)] = -1; f = int(np.argmax(gain))
        if gain[f] <= 1e-9:
            return float(leaf)
        on = A[:, f] > .5
        return [f, self._grow(X, gr, h, idx[~on], depth - 1), self._grow(X, gr, h, idx[on], depth - 1)]

    def _apply(self, tree, X):
        out = np.zeros(len(X)); stack = [(tree, np.arange(len(X)))]
        while stack:
            t, i = stack.pop()
            if not isinstance(t, list):
                out[i] = t; continue
            on = X[i, t[0]] > 0; stack += [(t[1], i[~on]), (t[2], i[on])]
        return out

    def fit(self, X, y, g):
        X = np.asarray(X, dtype=np.float32); y = np.asarray(y, float); w = weights(y, g); z = np.zeros(len(y)); self.trees = []
        for _ in range(self.n):
            p = _sig(z); t = self._grow(X, w * (p - y), w * p * (1 - p), np.arange(len(y)), self.depth)
            self.trees.append(t); z += self.lr * self._apply(t, X)
        return self

    def score(self, X):
        return sum(self.lr * self._apply(t, X) for t in self.trees)


# ---- the mushroom arm and its two controls ----------------------------------------------------------------------------------------
class Mushroom:
    """Expansion + ridge readout. The readout keeps its normal equations, so it is updated exactly after every solved task
    (partial_fit) and equals a batch fit on everything seen so far. No input centering that drifts: features are used as
    they are, plus a constant. The learned expansion is trained once, on the first call, and then stays fixed."""

    def __init__(self, mode='random', cells=M_CELLS, k=K_IN, active=ACTIVE, ridge=RIDGE, seed=SEED):
        assert mode in ('random', 'learned', 'none', 'dense')
        self.mode, self.cells, self.k, self.active, self.ridge, self.seed = mode, cells, k, active, ridge, seed; self.W = None

    def _init(self, F):
        r = np.random.default_rng(self.seed)
        if self.mode in ('random', 'learned'):
            self.W = np.zeros((F, self.cells), np.float32)
            for c in range(self.cells):
                self.W[r.choice(F, min(self.k, F), replace=False), c] = 1.0
            self.W += self.W * r.uniform(-.05, .05, self.W.shape).astype(np.float32)       # breaks ties between cells
        elif self.mode == 'dense':
            m = max(8, self.cells * min(self.k, F) // F)                                    # same multiplications
            self.W = (r.standard_normal((F, m)) / np.sqrt(F)).astype(np.float32); self.b = r.uniform(-.5, .5, m).astype(np.float32)

    def _top(self, A):
        k = max(1, int(self.active * self.cells)); cut = np.partition(A, -k, axis=1)[:, -k][:, None]
        return (A >= cut) & (A > 0)

    def expand(self, X):
        X = np.asarray(X, np.float32)
        if self.mode == 'none':
            Z = X
        elif self.mode == 'dense':
            Z = np.maximum(X @ self.W + self.b, 0)
        else:
            A = X @ self.W; Z = self._top(A).astype(np.float32) if self.mode == 'random' else A * self._top(A)
        return np.hstack([Z, np.ones((len(X), 1), np.float32)])

    def _train_expansion(self, X, y, w, epochs=5, batch=256, lr=0.05):
        """Logistic loss through the active cells only; the mask of nonzero input weights stays fixed (same cost)."""
        r = np.random.default_rng(self.seed + 1); mask = self.W != 0; v = np.zeros(self.cells, np.float32); c = 0.0
        X = np.asarray(X, np.float32)
        for _ in range(epochs):
            for i in np.array_split(r.permutation(len(X)), max(1, len(X) // batch)):
                A = X[i] @ self.W; S = self._top(A); Z = A * S; e = (w[i] * (_sig(Z @ v + c) - y[i]) / len(i)).astype(np.float32)
                gW = X[i].T @ (e[:, None] * v[None] * S); v -= lr * (Z.T @ e); c -= lr * float(e.sum()); self.W -= lr * gW * mask
        self.W = self.W.astype(np.float32)

    def partial_fit(self, X, y, g):
        y = np.asarray(y, float); w = weights(y, g)
        if not hasattr(self, 'A'):
            if self.W is None:
                self._init(np.asarray(X).shape[1])
            if self.mode == 'learned':
                self._train_expansion(X, y, w)
            m = self.expand(np.asarray(X)[:1]).shape[1]; self.A = self.ridge * np.eye(m); self.A[-1, -1] = 1e-6; self.c = np.zeros(m)
        Z = self.expand(X).astype(float); self.A += Z.T @ (w[:, None] * Z); self.c += Z.T @ (w * (2 * y - 1)); self.w = None
        return self

    fit = partial_fit

    def score(self, X):
        if self.w is None:
            self.w = np.linalg.solve(self.A, self.c)
        return self.expand(X) @ self.w
