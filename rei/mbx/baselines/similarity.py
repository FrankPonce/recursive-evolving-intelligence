"""B0, historical ACT: the learned score is always 0, so the decision is CTX's own fourth-ranked memory."""
from rei.mbx.baselines.base import Scorer


class SimilarityScorer(Scorer):
    name = 'act'
    needs_features = False


class RandomSlotScorer(Scorer):
    """B1, matched random slot: the controller selects uniformly over the same eligible pool in learning mode (and by
    a digest-seeded, read-only draw in exams). The scorer itself contributes nothing."""
    name = 'random'
    needs_features = False
