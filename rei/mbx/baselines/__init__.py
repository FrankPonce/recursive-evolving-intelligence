"""Baselines under the shared scorer interface (specification §16).

B0 similarity (historical ACT: CTX's rank-3 memory), B1 random slot, B2 frequency (historical utility), B3 episodic
kNN, B4 LinUCB, B5 dense associative learner (no sparse expansion). All read the same 256-dimension observation and
receive the same events through the same controller; their operations are charged in the same counters.
"""
from rei.mbx.baselines.base import Scorer  # noqa: F401
