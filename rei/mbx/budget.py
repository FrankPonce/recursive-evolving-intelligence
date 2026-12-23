"""Controller work accounting (learning contract §12).

Every controller operation is counted in implementation-independent units under versioned counter names. When the
active REI work meter (rei/work.py) defines a counter of the same name (after the accounting migration that follows
Gate 0), the units are charged there too, inside the task allowance; until then they are only recorded here. Nothing
in rei/work.py is changed by this module.

Preflight: an expensive step first calls `preflight(counter, n)` with its exact operation count, computed cheaply in
advance. If the step would exceed the controller limit, or the remaining task allowance of the active meter (when that
meter prices the counter), `ControllerBudgetExceeded` is raised BEFORE the work is done, and the controller falls back
to ACT's choice. `charge` after the step books exactly the preflighted count.
"""
from __future__ import annotations

import math

COUNTERS = ('mbx_features', 'mbx_project', 'mbx_select', 'mbx_score', 'mbx_rank')
RECORDED = ('mbx_learn',)
BUDGET_VERSION = 'mbx-budget-2'


class ControllerBudgetExceeded(Exception):
    pass


def _meter():
    try:
        from rei import work
        return work.active()
    except Exception:  # noqa: BLE001  (work mode unavailable: record only)
        return None


class Ledger:
    def __init__(self, limit=None):
        self.units = dict.fromkeys(COUNTERS + RECORDED, 0)
        self.limit = limit

    def preflight(self, k, n):
        if n <= 0 or k not in COUNTERS:
            return
        if self.limit is not None and self.total() + n > self.limit:
            raise ControllerBudgetExceeded(f'{k}: controller limit')
        m = _meter()
        rate = getattr(m, 'units_rate', {}).get(k) if m is not None else None
        if m is not None and rate is not None and m.limit is not None and m.units() + rate * n > m.limit:
            raise ControllerBudgetExceeded(f'{k}: task allowance')

    def charge(self, k, n):
        if n <= 0:
            return
        self.units[k] += n
        m = _meter()
        if m is not None and k in m.c:
            m.charge(k, n)
        if self.limit is not None and k in COUNTERS and self.total() > self.limit:
            raise ControllerBudgetExceeded(k)

    def spend(self, k, n):
        """preflight + charge, for steps whose work happens after this call."""
        self.preflight(k, n)
        self.charge(k, n)

    def total(self):
        return sum(self.units[k] for k in COUNTERS)

    def items(self):
        return tuple((k, v) for k, v in self.units.items() if v)


def clog2(n: int) -> int:
    return max(1, math.ceil(math.log2(max(n, 2))))


def topk_units(n_cells: int, n_pos: int, k: int) -> int:
    """Calibrated COST PROXY for top-k selection, not an exact operation count: it models bounded-heap selection (a scan
    of every cell, about log2(k) comparisons per positive cell through a heap of size k, a final sort of the k
    winners), while `sparse.code` actually sorts all positive cells. Deterministic and implementation-independent, and
    priced by calibration against measured time like every other counter; determinism is not exactness."""
    kk = min(k, n_pos)
    return n_cells + n_pos * clog2(k) + kk * clog2(kk)
