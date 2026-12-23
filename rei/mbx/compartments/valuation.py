"""MBX-V (reserved): long-term knowledge valuation: shadow predictions only, never admission, retention or deletion."""
from rei.mbx.compartments import ReservedCompartment


class ValuationCompartment(ReservedCompartment):
    NAME = 'V'
    RESPONSIBILITY = 'long-term knowledge valuation: shadow predictions only, never admission, retention or deletion'
