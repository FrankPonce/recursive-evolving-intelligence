"""MBX-S (reserved): reasoning-strategy selection: predefined schedules first (MBX-S1), resumable slices later (MBX-S2); gated on A1 and the S0 headroom diagnostic."""
from rei.mbx.compartments import ReservedCompartment


class StrategyCompartment(ReservedCompartment):
    NAME = 'S'
    RESPONSIBILITY = 'reasoning-strategy selection: predefined schedules first (MBX-S1), resumable slices later (MBX-S2); gated on A1 and the S0 headroom diagnostic'
