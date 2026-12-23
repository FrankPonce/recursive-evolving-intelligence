"""B4, LinUCB with a shared linear model over the same observation (Li et al. 2010, ridge form).

Dimensions: every non-reserved registry index, values x/4096 in [-1, 1]. A^-1 is maintained by Sherman-Morrison in
IEEE double precision with a fixed operation order (deterministic across processes on one platform; this baseline is
not part of the bit-exact native contract). Score = theta.x + alpha * sqrt(x' A^-1 x) in learning mode; theta.x alone in exams (the bonus is exploration, and exams
are greedy). Converted to Q12 exactly.
Cost: d^2 units per score and per update.
"""
import math

from rei.mbx import features as F
from rei.mbx.baselines.base import Scorer
from rei.mbx.fixedpoint import Q, clamp, q12_float

DIMS = tuple(s.idx for s in F.REGISTRY if s.norm != 'reserved')


class LinUCBScorer(Scorer):
    name = 'linucb'

    @classmethod
    def initial_state(cls, config):
        d = len(DIMS)
        lam = float(config.linucb_lambda)
        return {'Ainv': [[(1.0 / lam if i == j else 0.0) for j in range(d)] for i in range(d)], 'b': [0.0] * d,
                'updates': 0}

    def _vec(self, x):
        return [x[i] / Q for i in DIMS]

    def score(self, ctx, x, ledger, counters=None):
        v = self._vec(x)
        A, b = self.st['Ainv'], self.st['b']
        d = len(v)
        Av = [sum(A[i][j] * v[j] for j in range(d)) for i in range(d)]
        theta = [sum(A[i][j] * b[j] for j in range(d)) for i in range(d)]
        mean = sum(t * u for t, u in zip(theta, v))
        bonus = math.sqrt(max(0.0, sum(u * w for u, w in zip(v, Av))))
        alpha = self.config.linucb_alpha[0] / self.config.linucb_alpha[1]
        ledger.charge('mbx_score', 2 * d * d)
        if getattr(self, 'mode', 'learn') == 'exam':
            bonus = 0.0
        q = clamp(q12_float(mean + alpha * bonus), -2 * Q, 2 * Q)
        return q, 0, self.st['updates'], v

    def learn(self, ctx, aux, targets, ledger, x=None):
        if targets.get('util') is None:
            return
        v = aux
        A, b = self.st['Ainv'], self.st['b']
        d = len(v)
        Av = [sum(A[i][j] * v[j] for j in range(d)) for i in range(d)]
        denom = 1.0 + sum(u * w for u, w in zip(v, Av))
        for i in range(d):
            ai = Av[i] / denom
            row = A[i]
            for j in range(d):
                row[j] -= ai * Av[j]
        r = targets['util'] / Q
        for i in range(d):
            b[i] += r * v[i]
        self.st['updates'] += 1
        ledger.charge('mbx_learn', d * d)
