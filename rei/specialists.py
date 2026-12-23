"""Specialists for the shared reasoning scheduler (rei/scheduler.py).

A specialist: `name`, `share` (fraction of the ORIGINAL task budget it may use, reserved from the baseline's tail),
`propose(task, snapshot, budget, cancel)` yielding scheduler.Candidate objects, and `fits(program, cases)` (its checker,
in the context its programs run in).

Registered here (REI_SPECIALISTS=name,...):
  cond   COND (sm0, rei/induce_cond.py): deduce with conditional bodies (d_ifn guard splits) as body synthesis, run as its
         own allocation after ordinary reasoning fails instead of inside deduce's share (where it displaced deduce solves)
  poly   POLY (lang-str, claude/typed-synth): provided by rei.poly.specialist() when that module is present; an error
         otherwise (the migration is lang-str's)
"""
from __future__ import annotations

from rei import scheduler as SCH


def _size(p):
    return 1 + sum(_size(c) for c in p[1:]) if isinstance(p, list) and p and isinstance(p[0], str) else 1


def _calls(p, names):
    out = set()
    if isinstance(p, list) and p and isinstance(p[0], str):
        if p[0] in names: out.add(p[0])
        for c in p[1:]: out |= _calls(c, names)
    return out


class Specialist:
    name = 'specialist'
    share = 0.1

    def __init__(self, share=None):
        if share is not None:
            self.share = share

    def propose(self, task, snapshot, budget, cancel):          # pragma: no cover  (interface)
        return iter(())

    def fits(self, program, cases):
        from rei import solver as S
        with S.ab_ctx():
            return S._fits(program, cases)

    def candidate(self, program, task, snapshot, budget):
        """a Candidate with the common fields filled in (signature on the visible inputs, nodes, work, library calls)"""
        from rei import solver as S
        from exnihilo import cosmos
        sig = None
        try:
            with S.ab_ctx():
                sig = tuple(cosmos.dump(cosmos.execute(program, c['input'], {})) for c in task['cases'])
        except Exception:                                      # noqa: BLE001  (a record field only)
            sig = None
        names = {e[0] for e in snapshot.get('lib') or [] if isinstance(e, list) and e and isinstance(e[0], str)}
        return SCH.Candidate(program, self.name, signature=sig, complexity=_size(program), work=budget.spent(),
                             deps=tuple(sorted(_calls(program, names))), uncertainty=None)


class Cond(Specialist):
    """COND as a specialist: deduce with rei.induce_cond's conditional body synthesis, on its own allocation"""
    name = 'cond'
    share = 0.10

    def propose(self, task, snapshot, budget, cancel):
        from rei import solver as S, deduce as D, induce_cond
        if cancel.cancelled or budget.left() <= 0:
            return
        with S.ab_ctx(), induce_cond.installed():
            try:
                p = D.deduce({'cases': task['cases']}, snapshot['lib'], budget.left())
            except S.ERR:
                p = None
        if p is not None:
            yield self.candidate(p, task, snapshot, budget)


def _poly():
    try:
        from rei import poly
    except ImportError as e:
        raise ValueError('specialist poly needs rei.poly (lang-str, claude/typed-synth) on this branch') from e
    return poly.specialist()


SCH.SPECIALIST_FACTORIES.update(cond=Cond, poly=_poly)
