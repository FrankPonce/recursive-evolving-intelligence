"""B2, historical utility: per-memory smoothed use rate (use + 1) / (act + 2), mapped to [-1, 1]; an unseen memory
sits exactly at the neutral prior 0 (rate 1/2). Counts come from the controller's observable per-memory counters,
which every arm keeps identically. Support = times the memory filled the learned slot."""
from rei.mbx.baselines.base import Scorer
from rei.mbx.fixedpoint import Q, rhaz


class FrequencyScorer(Scorer):
    name = 'frequency'
    needs_features = False

    def score(self, ctx, x, ledger, counters=None):
        act, use = (counters or (0, 0))[:2]
        ledger.charge('mbx_score', 1)
        q = rhaz(2 * Q * (use + 1), act + 2) - Q
        return q, 0, act, None
