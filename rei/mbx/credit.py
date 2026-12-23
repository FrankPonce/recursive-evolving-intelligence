"""Credit assignment (learning contract §7; specification §11).

Participation is not causal necessity: the use target records that the learned-slot memory's operator appears in the
accepted visible-valid program (directly or through a dependency closure), nothing more. The utility reward favors
accepted programs and, secondarily, less work. Hidden validity never enters.
"""
from __future__ import annotations

from fractions import Fraction

from rei.mbx.fixedpoint import Q, clamp, q12


def use_target(op_name: str, outcome) -> int:
    return Q if op_name in outcome.solution_dependencies else 0


def raw_reward(outcome, penalty=(1, 10)) -> Fraction:
    """success - penalty * min(1, work / allowance)."""
    work = Fraction(outcome.work_consumed)
    allowance = Fraction(outcome.allowance)
    cost = min(Fraction(1), work / allowance) if allowance > 0 else Fraction(1)
    return Fraction(int(bool(outcome.accepted))) - Fraction(*penalty) * cost


def to_target(v: Fraction) -> int:
    return clamp(q12(v), -Q, Q)


class DelayedCredit:
    """Reserved (MBX-A3): decaying credit through memory dependencies, bounded per outcome, at most once per
    historical event. Not active in A1."""
    ACTIVE = False

    def __init__(self, *a, **k):
        raise NotImplementedError('delayed credit is reserved for MBX-A3')
