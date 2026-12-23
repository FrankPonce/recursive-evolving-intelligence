"""MBX-L (reserved): studying and curiosity: allocation of a separately bounded study allowance, rewarded only for downstream use."""
from rei.mbx.compartments import ReservedCompartment


class StudyCompartment(ReservedCompartment):
    NAME = 'L'
    RESPONSIBILITY = 'studying and curiosity: allocation of a separately bounded study allowance, rewarded only for downstream use'
