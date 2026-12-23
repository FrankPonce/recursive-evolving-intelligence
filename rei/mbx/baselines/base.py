"""The scorer interface shared by MBX-A and every baseline.

The controller (controller.py) owns everything that must be identical across arms: the shortlist, anchors, baseline
prior, support gate, exploration, decision records, exactly-once resolution and work accounting. A scorer only maps
an observation vector to (q_util, q_use, support) and learns from targets. `prepare` and `score` must not mutate the
scorer's state (exams call them); only `learn` may, and the controller calls it only for executed learned decisions.
Scorer state lives in the dict `self.st`, which is part of MBXState (serializable lists and ints only).
"""
from __future__ import annotations

from rei.mbx.sparse import CANDIDATE, SITUATION

# Shared by all candidates of a decision (task, context and their validity bits) vs candidate-specific (memory,
# relation and their validity bits). Gate 2 review fix: relation validity bits 242 and 244-246 had fallen into neither.
SHARED_DIMS = SITUATION
TASK_DIMS = SITUATION
CAND_DIMS = CANDIDATE


class Scorer:
    name = 'base'
    supports_adv = False
    needs_features = True          # False: the controller skips feature extraction on the deployment path

    def __init__(self, config, st: dict):
        self.config, self.st = config, st

    @classmethod
    def initial_state(cls, config) -> dict:
        return {}

    def checksum(self) -> str:
        return 'none'

    def prepare(self, x_shared, ledger):
        """Per-decision shared computation (pure). Returns a serializable context."""
        return None

    def score(self, ctx, x, ledger, counters=None):
        """(q_util, q_use, support, aux) for one candidate vector x (pure). aux must be serializable."""
        return 0, 0, 0, None

    def persist_ctx(self, ctx):
        """The part of the decision context `learn` needs, kept in the pending record (serializable)."""
        return ctx

    def score_all(self, ctx, xs, ledger, counters_list):
        """Score every eligible candidate (default: one by one). Returns [(q_util, q_use, support, aux), ...]."""
        return [self.score(ctx, x, ledger, c) for x, c in zip(xs, counters_list)]

    def value(self, ctx) -> int:
        return 0

    def learn(self, ctx, aux, targets: dict, ledger, x=None):
        pass
