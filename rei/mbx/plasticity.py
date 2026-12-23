"""Local prediction-error plasticity at KC -> output synapses (learning contract §5, §7).

q = clamp(rhaz(sum of w over the active cells, |K|), -1, 1);  delta = target - q;
every active weight moves by rhaz(eta_num * delta, eta_den), clipped to [-2, 2]. With the mean readout this moves the
unclipped prediction by eta * delta whatever |K| is. Inactive weights never change. The bias is fixed at 0.
A signed prediction error is a computational learning signal, not a claim about dopamine neurons.
"""
from __future__ import annotations

from rei.mbx.fixedpoint import Q, W_MAX, clamp, rhaz


class Head:
    __slots__ = ('name', 'w')

    def __init__(self, name, n_cells, w=None):
        self.name = name
        self.w = list(w) if w is not None else [0] * n_cells

    def predict(self, K) -> int:
        if not K:
            return 0
        return clamp(rhaz(sum(self.w[j] for j in K), len(K)), -Q, Q)

    def update(self, K, target: int, eta=(1, 20)) -> int:
        """Apply one update for code K toward target (Q12). Returns delta (computed before the change)."""
        if not K:
            return 0
        delta = clamp(target, -Q, Q) - self.predict(K)
        step = rhaz(eta[0] * delta, eta[1])
        for j in sorted(K):
            self.w[j] = clamp(self.w[j] + step, -W_MAX, W_MAX)
        return delta


def support(counts, K) -> int:
    """Mean update count over the active cells (0 for an empty code)."""
    return rhaz(sum(counts[j] for j in K), len(K)) if K else 0


def bump(counts, K, cap=(1 << 31) - 1):
    for j in K:
        if counts[j] < cap:
            counts[j] += 1


# ---- contrastive plasticity (development-only; learning contract §18) ------------------------------------------------
# Weights of a contrastive head are kept at Q24 (2^24 = 1.0) so that the small shared-cell corrections of a contrastive
# update are not rounded away; predictions are read back in Q12. Scale: the update is multiplied by s = k_active, so a
# selected candidate whose cells no other candidate uses moves by about eta * (r - b) * (1 - 1/M), comparable to the
# delta rule's eta * delta.
Q24 = 1 << 24
W24_MAX = 2 * Q24


def predict24(w, K) -> int:
    """Q12 prediction from Q24 weights: clamp(mean of w over K, -1, 1)."""
    if not K:
        return 0
    return clamp(rhaz(sum(w[j] for j in K), len(K) * (Q24 // Q)), -Q, Q)


def contrastive_sparse(w, codes, sel, adv, eta=(1, 20), scale=128):
    """delta_w = eta * scale * adv * d_sel, with z_a = 1/|K_a| on K_a, d_sel = z_sel - mean_a z_a (exact rationals),
    adv = reward - baseline in Q12 (action-independent baseline computed before the outcome). Weights in Q24.
    Under uniform selection and action-independent reward the expected update is exactly zero. Returns cells written."""
    from fractions import Fraction
    M = len(codes)
    if M < 2 or not adv:
        return 0
    cells = sorted(set().union(*map(set, codes)))
    sets = [set(K) for K in codes]
    n = 0
    for j in cells:
        z_mean = sum((Fraction(1, len(codes[a])) for a in range(M) if j in sets[a]), Fraction(0)) / M
        d = (Fraction(1, len(codes[sel])) if j in sets[sel] else Fraction(0)) - z_mean
        if d:
            num = eta[0] * scale * adv * (Q24 // Q) * d.numerator
            w[j] = clamp(w[j] + rhaz(num, eta[1] * d.denominator), -W24_MAX, W24_MAX)
            n += 1
    return n
