"""MBX-N (reserved): novelty and uncertainty: separate familiarity, decision uncertainty, expected success, prediction error and difficulty."""
from rei.mbx.compartments import ReservedCompartment


class NoveltyCompartment(ReservedCompartment):
    NAME = 'N'
    RESPONSIBILITY = 'novelty and uncertainty: separate familiarity, decision uncertainty, expected success, prediction error and difficulty'
