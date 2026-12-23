"""Compartments: separate output heads over one shared sparse code. Only `activation` (MBX-A) is implemented and
enabled. The others are reserved interfaces (specification §§18-22): they hold no state, take no decision, and
raise if asked to, so an inactive compartment cannot influence REI's behavior."""


class ReservedCompartment:
    NAME = 'reserved'
    ACTIVE = False
    RESPONSIBILITY = ''

    def __init__(self, *a, **k):
        raise NotImplementedError(f'MBX-{self.NAME} is reserved: {self.RESPONSIBILITY}')
