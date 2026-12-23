"""MBX-C (reserved): context recognition: revisable prototypes over sparse codes, with the session boundary supplied and identity hidden."""
from rei.mbx.compartments import ReservedCompartment


class ContextCompartment(ReservedCompartment):
    NAME = 'C'
    RESPONSIBILITY = 'context recognition: revisable prototypes over sparse codes, with the session boundary supplied and identity hidden'
