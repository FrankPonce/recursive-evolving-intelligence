"""MBX II: a continually learning cognitive controller for REI (Gate 2 reference learner; ISOLATED).

Design: docs/research/mbx-ii-proposal.md, mbx-ii-learning-contract.md, mbx-ii-feature-schema.md,
mbx-ii-experiment-roadmap.md. Approved for isolated implementation by the advisor's review of 2026-12-19.

Isolation: nothing in rei/solver.py or rei/context.py imports this package. MBX is not active in the living solver,
and the living lineage is untouched. Every quantity the learner stores or compares is an exact integer (Q12 fixed
point, `fixedpoint.py`); randomness comes only from versioned SplitMix64 streams (`rng.py`). Learning happens only
through `MBXController.observe` in learning mode; exams are read-only.

Compartments: only activation (MBX-A) has an implementation. Strategy, context, novelty, study and valuation are
reserved interfaces that cannot influence behavior.
"""
from rei.mbx.config import ARCHITECTURE_VERSION, MBXConfig  # noqa: F401
from rei.mbx.controller import MBXController  # noqa: F401
