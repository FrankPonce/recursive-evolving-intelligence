"""Kenyon-cell-like sparse expansion (learning contract §4) and the development encoder ablations M0-M3.

M0 (reference; the Gate 2 encoder): one population of 4096 cells, each with 12 distinct inputs drawn uniformly from all
256 dimensions with fixed signs, top-128 positive cells (ties: ascending cell index).

Development-only ablations (Astra's Gate 2 review, item 1); every one keeps 4096 cells and 128 active cells:
  M1 balanced connectivity: every cell takes 4 inputs from the situation group (task + context), 4 from the candidate
     memory group and 4 from the relation group; top-128.
  M2 compartmentalized populations: 1024 situation cells (12 situation inputs, top-32), 1024 action cells (12 memory
     inputs, top-32), 2048 interaction cells (4/4/4 like M1, top-64). Cell ids: situation 0-1023, action 1024-2047,
     interaction 2048-4095. Situation cells carry the task-level part of a prediction; action and interaction cells
     carry the action-specific part (compartments/activation.py).
  M3 centered drive: M0's projection, but each candidate's drive minus the elementwise mean drive of all eligible
     candidates of the decision (rhaz), then top-128 positive. By linearity this equals driving the candidate-relative
     input x_a - mean_b x_b. An engineering ablation, not a biological claim; it makes a code depend on the pool.

Group partition of the 256 dimensions: SITUATION = task 0-63, context 192-223 and their validity bits (224-231, 240,
241, 243, 247-255); MEMORY = 64-127 and bits 232-235; RELATION = 128-191 and bits 236-239, 242, 244-246.

The drive is linear, so situation contributions are computed once per decision and shared by all candidates. Every
drive and selection is preflighted with its exact operation count (budget.py) before it runs.
"""
from __future__ import annotations

import hashlib

from rei.mbx.budget import topk_units
from rei.mbx.config import PROJECTION_VERSION
from rei.mbx.fixedpoint import rhaz
from rei.mbx.rng import RNG_VERSION, SplitMix64, derive_seed

SITUATION = tuple(list(range(0, 64)) + list(range(192, 224)) + list(range(224, 232)) + [240, 241, 243] + list(range(247, 256)))
MEMORY = tuple(list(range(64, 128)) + list(range(232, 236)))
RELATION = tuple(list(range(128, 192)) + list(range(236, 240)) + [242, 244, 245, 246])
CANDIDATE = tuple(sorted(MEMORY + RELATION))
ALL = tuple(range(256))
assert sorted(SITUATION + MEMORY + RELATION) == list(ALL)


class Projection:
    """Fixed signed random projection. `groups`: ((dims, fan_in), ...) applied to every cell: each cell draws fan_in
    distinct inputs from each group's dims (in group order), then one sign per connection."""

    def __init__(self, n_cells=4096, groups=((ALL, 12),), seed=0, signed=True, n_in=256, offset=0):
        self.n_in, self.n_cells, self.seed, self.signed, self.offset = n_in, n_cells, seed, signed, offset
        self.groups = tuple((tuple(d), f) for d, f in groups)
        rng = SplitMix64(seed)
        idx, sgn = [], []
        for _ in range(n_cells):
            picked = []
            for dims, fan in self.groups:
                mine = []
                while len(mine) < fan:
                    d = dims[rng.uniform(len(dims))]
                    if d not in mine:
                        mine.append(d)
                picked += mine
            signs = [(1 if rng.next_u64() >> 63 else -1) if signed else 1 for _ in picked]
            idx.append(tuple(picked)); sgn.append(tuple(signs))
        self.idx, self.sign = tuple(idx), tuple(sgn)
        inv = [[] for _ in range(n_in)]
        for j in range(n_cells):
            for d, s in zip(self.idx[j], self.sign[j]):
                inv[d].append((j, s))
        self.inv = tuple(tuple(v) for v in inv)
        h = hashlib.sha256(f'{PROJECTION_VERSION}|{RNG_VERSION}|{n_in}|{n_cells}|{self.groups}|{seed}|{int(signed)}|{offset}|'.encode())
        for j in range(n_cells):
            h.update(bytes(self.idx[j])); h.update(bytes(1 if s > 0 else 0 for s in self.sign[j]))
        self.checksum = h.hexdigest()

    @property
    def fan_in(self):
        return sum(f for _, f in self.groups)

    def drive_cost(self, x, dims=None):
        return sum(len(self.inv[d]) for d in (range(self.n_in) if dims is None else dims) if x[d])

    def drive(self, x, dims=None, base=None):
        """h = base + sum over d in dims (default: all) with x[d] != 0 of sign * x[d]. Returns (h, units)."""
        h = list(base) if base is not None else [0] * self.n_cells
        units = 0
        for d in (range(self.n_in) if dims is None else dims):
            v = x[d]
            if v:
                for j, s in self.inv[d]:
                    h[j] += s * v
                units += len(self.inv[d])
        return h, units


def code(h, k, mode='topk'):
    """Active cells (ascending cell ids) and `mbx_select` units (budget.topk_units). topk: the k largest positive
    drives, ties by ascending index. threshold: all cells with h >= theta, theta the smallest positive drive value
    keeping at most k active (if even the maximum is shared by more than k cells, the k lowest-index of them). dense:
    every positive cell."""
    pos = [(v, j) for j, v in enumerate(h) if v > 0]
    units = topk_units(len(h), len(pos), k)
    if not pos:
        return (), units
    if mode == 'dense':
        return tuple(j for _, j in pos), len(h)
    if mode == 'topk':
        pos.sort(key=lambda t: (-t[0], t[1]))
        return tuple(sorted(j for _, j in pos[:k])), units
    if mode == 'threshold':
        vals = sorted({v for v, _ in pos})
        for theta in vals:
            act = [j for v, j in pos if v >= theta]
            if len(act) <= k:
                return tuple(act), units
        top = vals[-1]
        return tuple(sorted(j for v, j in pos if v == top)[:k]), units
    raise ValueError(mode)


def _select(ledger, h, k, mode, offset=0):
    n_pos = sum(1 for v in h if v > 0)
    ledger.preflight('mbx_select', topk_units(len(h), n_pos, k))
    K, units = code(h, k, mode)
    ledger.charge('mbx_select', units)
    return tuple(j + offset for j in K)


def _drive(ledger, proj, x, dims, base=None):
    ledger.preflight('mbx_project', proj.drive_cost(x, dims))
    h, units = proj.drive(x, dims, base)
    ledger.charge('mbx_project', units)
    return h


class Encoder:
    """encode(x_shared, xs, ledger) -> {'K_task': situation code, 'K_sit': situation cells that enter every
    prediction (M2 only, else ()), 'codes': per-candidate action-specific codes}. Pure: no state."""
    name = 'M?'
    n_cells = 4096

    def checksum(self):
        return hashlib.sha256('|'.join(p.checksum for p in self.projections).encode()).hexdigest()


class EncoderM0(Encoder):
    name = 'M0'

    def __init__(self, cfg, groups=None):
        self.cfg, self.n_cells = cfg, cfg.n_cells
        self.proj = Projection(cfg.n_cells, groups or ((ALL, cfg.fan_in),), cfg.projection_seed, cfg.signed)
        self.projections = (self.proj,)

    def encode(self, x_shared, xs, ledger):
        cfg = self.cfg
        base = _drive(ledger, self.proj, x_shared, SITUATION)
        K_task = _select(ledger, base, cfg.k_active, cfg.code_mode)
        codes = [_select(ledger, _drive(ledger, self.proj, x, CANDIDATE, base), cfg.k_active, cfg.code_mode) for x in xs]
        return {'K_task': K_task, 'K_sit': (), 'codes': codes}


class EncoderM1(EncoderM0):
    name = 'M1'

    def __init__(self, cfg):
        f = cfg.fan_in // 3
        super().__init__(cfg, ((SITUATION, f), (MEMORY, f), (RELATION, cfg.fan_in - 2 * f)))


class EncoderM2(Encoder):
    name = 'M2'

    def __init__(self, cfg):
        self.cfg, self.n_cells = cfg, cfg.n_cells
        n, f = cfg.n_cells, cfg.fan_in
        self.n_s, self.n_a = n // 4, n // 4
        self.n_i = n - self.n_s - self.n_a
        self.k_s, self.k_a = cfg.k_active // 4, cfg.k_active // 4
        self.k_i = cfg.k_active - self.k_s - self.k_a
        s = cfg.projection_seed
        self.ps = Projection(self.n_s, ((SITUATION, f),), derive_seed(s, 'M2-situation'), cfg.signed)
        self.pa = Projection(self.n_a, ((MEMORY, f),), derive_seed(s, 'M2-action'), cfg.signed, offset=self.n_s)
        g = f // 3
        self.pi = Projection(self.n_i, ((SITUATION, g), (MEMORY, g), (RELATION, f - 2 * g)),
                             derive_seed(s, 'M2-interaction'), cfg.signed, offset=self.n_s + self.n_a)
        self.projections = (self.ps, self.pa, self.pi)

    def encode(self, x_shared, xs, ledger):
        mode = self.cfg.code_mode
        hs = _drive(ledger, self.ps, x_shared, SITUATION)
        K_s = _select(ledger, hs, self.k_s, mode)
        base_i = _drive(ledger, self.pi, x_shared, SITUATION)
        codes = []
        for x in xs:
            K_a = _select(ledger, _drive(ledger, self.pa, x, MEMORY), self.k_a, mode, self.pa.offset)
            K_i = _select(ledger, _drive(ledger, self.pi, x, CANDIDATE, base_i), self.k_i, mode, self.pi.offset)
            codes.append(tuple(sorted(K_a + K_i)))
        return {'K_task': K_s, 'K_sit': K_s, 'codes': codes}


class EncoderM3(EncoderM0):
    name = 'M3'

    def encode(self, x_shared, xs, ledger):
        cfg = self.cfg
        base = _drive(ledger, self.proj, x_shared, SITUATION)
        K_task = _select(ledger, base, cfg.k_active, cfg.code_mode)
        hs = [_drive(ledger, self.proj, x, CANDIDATE, base) for x in xs]
        m = len(hs)
        ledger.spend('mbx_project', self.n_cells * (m + 1))          # mean drive and subtraction
        mean = [rhaz(sum(h[j] for h in hs), m) for j in range(self.n_cells)]
        codes = [_select(ledger, [h[j] - mean[j] for j in range(self.n_cells)], cfg.k_active, cfg.code_mode) for h in hs]
        return {'K_task': K_task, 'K_sit': (), 'codes': codes}


ENCODERS = {'M0': EncoderM0, 'M1': EncoderM1, 'M2': EncoderM2, 'M3': EncoderM3}
