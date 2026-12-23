"""B5, dense associative learner: the same heads and prediction-error rule, linear on the 256 features with no sparse
expansion (isolates the contribution of the expansion; the FlyHash lesson).

q = clamp(rhaz(sum_d w_d x_d, 4096), -1, 1). Normalized LMS update: w_d += rhaz(eta_num * delta * x_d * 4096,
eta_den * sum_d x_d^2), which moves the prediction by eta * delta, as the sparse head's mean readout does. Weights are
clipped to [-8, 8]. V(task) uses the task-only dimensions. Exact integers.
"""
from rei.mbx.baselines.base import TASK_DIMS, Scorer
from rei.mbx.fixedpoint import Q, clamp, rhaz
from rei.mbx.plasticity import Q24

W_DENSE = 8 * Q


def _predict(w, x, dims=None):
    idx = range(len(x)) if dims is None else dims
    return clamp(rhaz(sum(w[d] * x[d] for d in idx), Q), -Q, Q)


def _update(w, x, target, eta, dims=None):
    idx = [d for d in (range(len(x)) if dims is None else dims) if x[d]]
    s2 = sum(x[d] * x[d] for d in idx)
    if not s2:
        return 0
    delta = clamp(target, -Q, Q) - _predict(w, x, dims)
    for d in idx:
        w[d] = clamp(w[d] + rhaz(eta[0] * delta * x[d] * Q, eta[1] * s2), -W_DENSE, W_DENSE)
    return delta


def contrastive_dense(w, xs, sel, adv, eta):
    """delta_w = eta * adv * d / |d|^2 with d = x_sel - mean_a x_a (exact), weights in Q24, so the selected candidate's
    score relative to the decision mean moves by eta * adv. Zero expected update under uniform selection and
    action-independent reward."""
    from fractions import Fraction
    M = len(xs)
    if M < 2 or not adv:
        return 0
    d = [Fraction(xs[sel][i]) - Fraction(sum(x[i] for x in xs), M) for i in range(len(xs[0]))]
    s2 = sum(v * v for v in d)
    if not s2:
        return 0
    n = 0
    for i, v in enumerate(d):
        if v:
            f = Fraction(eta[0] * adv * Q24, eta[1]) * v / s2
            w[i] = clamp(w[i] + rhaz(f.numerator, f.denominator), -W_DENSE * (Q24 // Q), W_DENSE * (Q24 // Q))
            n += 1
    return n


class DenseScorer(Scorer):
    name = 'dense'
    supports_adv = True

    @classmethod
    def initial_state(cls, config):
        return {'w_util': [0] * config.n_in, 'w_use': [0] * config.n_in, 'w_value': [0] * config.n_in, 'updates': 0,
                'w_ctr': [0] * config.n_in, 'ctr_updates': 0}

    def prepare(self, x_shared, ledger):
        return {'x_task': [x_shared[d] if d in set(TASK_DIMS) else 0 for d in range(len(x_shared))]}

    def score(self, ctx, x, ledger, counters=None):
        ledger.charge('mbx_score', 2 * len(x))
        if self.config.rule == 'contrastive':
            q = clamp(rhaz(sum(a * b for a, b in zip(self.st['w_ctr'], x)), Q24), -Q, Q)
            return q, _predict(self.st['w_use'], x), self.st['ctr_updates'], list(x)
        return _predict(self.st['w_util'], x), _predict(self.st['w_use'], x), self.st['updates'], list(x)

    def learn_contrastive(self, codes_all, sel, adv, ledger):
        n = contrastive_dense(self.st['w_ctr'], codes_all, sel, adv, self.config.eta)
        self.st['ctr_updates'] += 1
        ledger.charge('mbx_learn', n)

    def value(self, ctx):
        return _predict(self.st['w_value'], ctx['x_task'])

    def learn(self, ctx, aux, targets, ledger, x=None):
        eta = self.config.eta
        if targets.get('util') is not None:
            _update(self.st['w_util'], aux, targets['util'], eta)
        if targets.get('use') is not None:
            _update(self.st['w_use'], aux, targets['use'], eta)
        if targets.get('value') is not None:
            _update(self.st['w_value'], ctx['x_task'], targets['value'], eta)
        self.st['updates'] += 1
        ledger.charge('mbx_learn', 3 * len(aux))
