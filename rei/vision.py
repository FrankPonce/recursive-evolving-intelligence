"""REI's visual learner (environment-independent): predicts the outcome of acting on a region of an image.

encoder   a region of a frame -> a vector: the crop resampled to a fixed grid (CW x CH cells, colour), each channel
          standardized within the crop (so brightness and contrast changes between views matter less)
head      logistic regression on the encoding, refit on all visual memories after every outcome (L2, deterministic)
memories  (encoding, outcome, frame id, timestamp) of every region REI acted on; novelty = distance to the nearest one
Nothing here knows what is in the images: no detector, no label, only frames, regions and observed outcomes.
"""
import math

import numpy as np

from rei.perception import pixels

CW, CH = 2, 4             # encoding cells (columns, rows) over the region's interior
BINS = 8                  # edge orientations per cell (0..180 degrees)
L2, STEPS, LR = 0.01, 400, 0.5
NOVEL = 0.35              # mean squared distance at which a region counts as entirely new
DIM = CW * CH * BINS + CH * 3


def encode(obs, box):
    """A region's interior -> local edge-orientation histograms per cell (a generic early-vision code: what directions
    the edges inside run in, little affected by smooth shading or small misalignment) + its mean colour per row band."""
    img = pixels(obs).astype(np.float32) / 255.0
    H, W = img.shape[:2]
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0                                      # the region's interior: its outline and the
    x0, x1, y0, y1 = x0 + 0.22 * w, x1 - 0.22 * w, y0 + 0.06 * h, y1 - 0.04 * h   # background around it are left out
    S = 4                                                        # samples per cell side
    xs = np.clip(np.linspace(x0, x1, CW * S), 0, W - 1).astype(int)
    ys = np.clip(np.linspace(y0, y1, CH * S), 0, H - 1).astype(int)
    crop = img[np.ix_(ys, xs)]                                   # (CH*S, CW*S, 3)
    g = crop.mean(axis=2)
    gy, gx = np.gradient(g)
    mag = np.hypot(gx, gy); ang = (np.arctan2(gy, gx) % np.pi) / np.pi * BINS
    hog = np.zeros((CH, CW, BINS))
    bins = np.minimum(ang.astype(int), BINS - 1)
    for i in range(CH * S):
        for j in range(CW * S):
            hog[i // S, j // S, bins[i, j]] += mag[i, j]
    hog = hog.reshape(-1); hog = hog / (np.linalg.norm(hog) + 1e-3) * 4
    col = crop.reshape(CH, S, CW * S, 3).mean(axis=(1, 2))      # mean colour per row band
    col = (col - col.mean()) / (col.std() + 1e-3) * 0.5
    return np.concatenate([hog, col.reshape(-1)])


def encode_full(obs, box):
    """The same code as `encode` (orientation histograms per cell, colour per row band, same length) but computed from
    EVERY pixel of the region's interior, not from 8 x 16 sample points: a sharper frame or a closer look adds detail.
    Orientations are shared between the two nearest bins, so a slight slant is not rounded away. Only a region smaller than
    the sample grid is interpolated up to it. Only the crop is converted, so the cost follows the object, not the frame."""
    img = pixels(obs); H, W = img.shape[:2]
    x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    x0, x1, y0, y1 = x0 + 0.22 * w, x1 - 0.22 * w, y0 + 0.06 * h, y1 - 0.04 * h
    nx, ny = max(CW * 4, int(round(x1 - x0))), max(CH * 4, int(round(y1 - y0)))
    xs = np.clip(x0 + (np.arange(nx) + 0.5) * (x1 - x0) / nx - 0.5, 0, W - 1)
    ys = np.clip(y0 + (np.arange(ny) + 0.5) * (y1 - y0) / ny - 0.5, 0, H - 1)
    i0, j0 = ys.astype(int), xs.astype(int); i1, j1 = np.minimum(i0 + 1, H - 1), np.minimum(j0 + 1, W - 1)
    fy, fx = (ys - i0)[:, None, None], (xs - j0)[None, :, None]
    part = img[i0[0]:i1[-1] + 1, j0[0]:j1[-1] + 1].astype(np.float32) / 255.0
    i0, i1, j0, j1 = i0 - i0[0], i1 - i0[0], j0 - j0[0], j1 - j0[0]
    crop = (part[np.ix_(i0, j0)] * (1 - fy) + part[np.ix_(i1, j0)] * fy) * (1 - fx) + \
        (part[np.ix_(i0, j1)] * (1 - fy) + part[np.ix_(i1, j1)] * fy) * fx
    gy, gx = np.gradient(crop.mean(axis=2))
    mag = np.hypot(gx, gy); ang = (np.arctan2(gy, gx) % np.pi) / np.pi * BINS
    lo = np.floor(ang).astype(int); part_hi = ang - lo
    cell = (np.arange(ny) * CH // ny)[:, None] * CW + (np.arange(nx) * CW // nx)[None, :]
    hog = np.zeros(CH * CW * BINS)
    for b, m in ((lo % BINS, mag * (1 - part_hi)), ((lo + 1) % BINS, mag * part_hi)):
        hog += np.bincount((cell * BINS + b).ravel(), weights=m.ravel(), minlength=hog.size)
    hog = hog / (np.linalg.norm(hog) + 1e-3) * 4
    col = np.array([crop[np.arange(ny) * CH // ny == k].mean(axis=(0, 1)) for k in range(CH)])
    col = (col - col.mean()) / (col.std() + 1e-3) * 0.5
    return np.concatenate([hog, col.reshape(-1)])


ENCODERS = {'sampled': encode, 'full': encode_full}


class VisualLearner:
    def __init__(self, encoder='sampled'):
        self.encoder = encoder                       # weights and memories only mean something with their own encoder
        self.w = np.zeros(DIM); self.b = 0.0
        self.memories = []        # {'z': list, 'y': 0/1, 'frame': id, 'timestamp': t, 'region': token}

    def encode(self, obs, box):
        return ENCODERS[self.encoder](obs, box)

    def predict(self, z):
        return float(1.0 / (1.0 + math.exp(-(float(z @ self.w) + self.b)))) if self.memories else 0.5

    def novelty(self, z):
        if not self.memories:
            return 1.0
        d = min(float(np.mean((np.asarray(m['z']) - z) ** 2)) for m in self.memories)
        return min(1.0, d / NOVEL)

    def learn(self, z, y, frame=None, timestamp=None, region=None):
        self.memories.append({'z': [round(float(v), 4) for v in z], 'y': int(y), 'frame': frame, 'timestamp': timestamp,
                              'region': region})
        X = np.asarray([m['z'] for m in self.memories]); Y = np.asarray([m['y'] for m in self.memories], dtype=float)
        w, b = np.zeros(X.shape[1]), 0.0
        for _ in range(STEPS):                                    # full-batch gradient descent: deterministic
            p = 1.0 / (1.0 + np.exp(-(X @ w + b)))
            g = p - Y
            w -= LR * (X.T @ g / len(Y) + L2 * w); b -= LR * float(g.mean())
        self.w, self.b = w, b

    def to_state(self):
        return {'w': [float(v) for v in self.w], 'b': self.b, 'memories': self.memories, 'grid': [CW, CH, BINS], 'encoder': self.encoder}

    @classmethod
    def from_state(cls, s):
        v = cls(s.get('encoder', 'sampled')); v.w = np.asarray(s['w'], dtype=float); v.b = float(s['b'])
        v.memories = [dict(m, z=list(m['z'])) for m in s['memories']]; return v


class IncrementalLearner:
    """The same predictor with a bounded cost per outcome (EDEN-3D item 3d), for a lifetime of examples.

    update    warm-started gradient descent on a bounded replay buffer (the new example included): with fewer examples
              than the buffer holds it equals a refit on everything seen; afterwards each update costs the same
    replay    per outcome a reservoir of CAP examples (seeded, deterministic), so a rare outcome keeps every example it
              has up to CAP instead of being drowned by the common one
    novelty   a bounded index of distinct looks: a new encoding joins it only if no stored look is within NOVEL / 4
    journal   every labeled example (encoding, outcome, frame, timestamp, region) in an append-only episodic record that
              no update reads
    The interface is VisualLearner's: predict, novelty, learn, to_state, from_state.
    """
    CAP, PROTOS, STEPS_INC = 64, 512, 150

    def __init__(self, seed=0, encoder='sampled'):
        import random
        self.encoder = encoder
        self.w = np.zeros(DIM); self.b = 0.0
        self.buffer = {0: [], 1: []}; self.seen = {0: 0, 1: 0}
        self.protos = []; self.journal = []; self.rng = random.Random(seed)

    encode = VisualLearner.encode

    @property
    def memories(self):                       # the episodic record (what VisualLearner called memories)
        return self.journal

    def predict(self, z):
        if not self.journal:
            return 0.5
        return float(1.0 / (1.0 + math.exp(-(float(np.asarray(z) @ self.w) + self.b))))

    def novelty(self, z):
        if not self.protos:
            return 1.0
        P = np.asarray(self.protos)
        return min(1.0, float(np.min(np.mean((P - np.asarray(z)) ** 2, axis=1))) / NOVEL)

    def learn(self, z, y, frame=None, timestamp=None, region=None):
        z = np.asarray(z, dtype=float); y = int(y); zl = [round(float(v), 4) for v in z]
        self.journal.append({'z': zl, 'y': y, 'frame': frame, 'timestamp': timestamp, 'region': region})
        self.seen[y] += 1; buf = self.buffer[y]
        if len(buf) < self.CAP:
            buf.append(zl)
        else:                                  # reservoir: every example of this outcome equally likely to stay
            j = self.rng.randrange(self.seen[y])
            if j < self.CAP:
                buf[j] = zl
        if self.novelty(z) * NOVEL > NOVEL / 4 and len(self.protos) < self.PROTOS:
            self.protos.append(zl)
        X = np.asarray(self.buffer[0] + self.buffer[1]); Y = np.asarray([0.0] * len(self.buffer[0]) + [1.0] * len(self.buffer[1]))
        n_seen = self.seen[0] + self.seen[1]
        steps = STEPS if n_seen <= 2 * self.CAP else self.STEPS_INC   # a refit while everything fits; then warm updates
        w, b = (np.zeros(DIM), 0.0) if n_seen <= 2 * self.CAP else (self.w, self.b)
        for _ in range(steps):
            p = 1.0 / (1.0 + np.exp(-(X @ w + b)))
            g = p - Y
            w = w - LR * (X.T @ g / len(Y) + L2 * w); b -= LR * float(g.mean())
        self.w, self.b = w, b

    def to_state(self):
        return {'kind': 'incremental', 'encoder': self.encoder, 'w': [float(v) for v in self.w], 'b': self.b, 'buffer': {str(k): v for k, v in self.buffer.items()},
                'seen': {str(k): v for k, v in self.seen.items()}, 'protos': self.protos, 'journal': self.journal,
                'rng': list(self.rng.getstate()[1]) + [self.rng.getstate()[2]], 'grid': [CW, CH, BINS]}

    @classmethod
    def from_state(cls, s):
        v = cls(encoder=s.get('encoder', 'sampled')); v.w = np.asarray(s['w'], dtype=float); v.b = float(s['b'])
        v.buffer = {int(k): [list(z) for z in b] for k, b in s['buffer'].items()}; v.seen = {int(k): n for k, n in s['seen'].items()}
        v.protos = [list(z) for z in s['protos']]; v.journal = [dict(m, z=list(m['z'])) for m in s['journal']]
        v.rng.setstate((3, tuple(s['rng'][:-1]), s['rng'][-1]))
        return v


def learner(kind='full', seed=0, encoder='sampled'):
    return IncrementalLearner(seed, encoder) if kind == 'incremental' else VisualLearner(encoder)


def learner_from_state(s):
    return IncrementalLearner.from_state(s) if s.get('kind') == 'incremental' else VisualLearner.from_state(s)
