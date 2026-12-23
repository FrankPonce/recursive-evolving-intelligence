"""Decision and learning telemetry (bookkeeping only; never part of the learned state, never read by a decision)."""
from __future__ import annotations


class Telemetry:
    def __init__(self, sink=None, keep=0):
        self.sink, self.keep, self.records = sink, keep, []

    def emit(self, kind, **fields):
        rec = {'kind': kind, **fields}
        if self.sink is not None:
            self.sink(rec)
        if self.keep:
            self.records.append(rec)
            if len(self.records) > self.keep:
                del self.records[0]
