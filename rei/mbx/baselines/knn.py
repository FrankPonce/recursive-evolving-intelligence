"""B3, episodic kNN over the same observation vectors.

Stores up to `knn_capacity` (vector, utility target) episodes, FIFO. Prediction: mean target of the k episodes with
the smallest L1 distance (ties: older first). Exact integers throughout. Cost: one unit per compared dimension.
"""
from rei.mbx.baselines.base import Scorer
from rei.mbx.fixedpoint import rhaz


class KNNScorer(Scorer):
    name = 'knn'

    @classmethod
    def initial_state(cls, config):
        return {'episodes': [], 'updates': 0}

    def score(self, ctx, x, ledger, counters=None):
        eps = self.st['episodes']
        if not eps:
            return 0, 0, 0, list(x)
        nz = [d for d, v in enumerate(x) if v]
        dists = []
        for i, (sv, target) in enumerate(eps):
            sd = dict(sv)
            dims = set(nz) | set(sd)
            dists.append((sum(abs(x[d] - sd.get(d, 0)) for d in dims), i, target))
            ledger.charge('mbx_score', len(dims))
        dists.sort(key=lambda t: (t[0], t[1]))
        top = dists[:self.config.knn_k]
        ledger.charge('mbx_rank', len(dists))
        return rhaz(sum(t[2] for t in top), len(top)), 0, len(top), list(x)

    def learn(self, ctx, aux, targets, ledger, x=None):
        if targets.get('util') is None:
            return
        sv = [[d, v] for d, v in enumerate(aux) if v]
        self.st['episodes'].append([sv, targets['util']])
        if len(self.st['episodes']) > self.config.knn_capacity:
            del self.st['episodes'][0]
        self.st['updates'] += 1
        ledger.charge('mbx_learn', len(sv))
