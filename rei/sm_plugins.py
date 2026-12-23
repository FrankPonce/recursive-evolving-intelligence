"""cross1 plugins for the state-machine track (experiments/EXT-3/cross1.py contract): `module:callable` returning a
context manager that switches the mechanism on inside it, plus `stats()` read after each task.

    --plugin SM=rei.sm_plugins:sm             SM-1's Stage B arm on top of the base: I1 + SM hypotheses (SMInducer SM2) and
                                              the A' rebalance (deduce 0.2, taken from decompose) when the base is the new
                                              default's DECOMPOSE schedule
    --plugin PLAN=rei.sm_plugins:planning     + planning over LEARNED transition programs (SM3 + e_bfs; rei/sm_plan.py)
    --plugin COND=rei.sm_plugins:conditional  + conditional bodies (rei/induce_cond.py) in every body synthesis
    --plugin COVER=rei.sm_plugins:cover       + COND-1 then COVER (rei/cover.py, EUSolver-style term covers + decision tree)
    --plugin ALL=rei.sm_plugins:all_sm        SM + planning + COND-1 + COVER
Options (query string): i1=true|false, rebalance=true|false, plan=..., cond=... (the named callables preset them).

Planning reads what the solving REI has acquired. cross1 does not pass the REI object to plugins, so the plugin binds
each REI as it solves (a scoped wrapper around Rei.solve that calls induce_sm.bind_rei(self) first). Every switch is
undone on exit.
"""
from __future__ import annotations

import contextlib

DECOMPOSE_PLAN = (('macfac-v1', 0.1), ('conceptgraph-v1', 0.1), ('decompose-v1', 0.8))
REBALANCED_PLAN = (('macfac-v1', 7 / 60), ('conceptgraph-v1', 7 / 60), ('decompose-v1', 46 / 60))


class SMPlugin:
    def __init__(self, i1=True, rebalance=True, plan=False, cond=False, cover=False):
        self.i1, self.rebalance, self.plan, self.cond = bool(i1), bool(rebalance), bool(plan), bool(cond)
        self.cover = bool(cover)
        self._st = None
        self._ind = None
        self.info = {}

    def __enter__(self):
        from rei import deduce, induce_sm, solver
        st = contextlib.ExitStack()
        level = 'SM3' if self.plan else 'SM2'
        # a FRESH inducer per solve (no memo carries between tasks), via the solve wrapper below
        real_solve = solver.Rei.solve
        plugin = self

        def solve(rei, task, seconds, *a, **k):
            if plugin.plan:
                induce_sm.bind_rei(rei)
            plugin._ind = induce_sm.SMInducer(level, i1=plugin.i1)
            old = deduce.INDUCE
            deduce.INDUCE = plugin._ind
            try:
                return real_solve(rei, task, seconds, *a, **k)
            finally:
                deduce.INDUCE = old
                plugin._collect()
        solver.Rei.solve = solve
        st.callback(setattr, solver.Rei, 'solve', real_solve)
        st.callback(setattr, induce_sm, 'ACQUIRED', None)
        if self.plan:
            from rei import sm_plan
            st.enter_context(sm_plan.installed())
        if self.cover:                                # COVER (with cond: COND-1 then COVER, combined)
            from rei import cover as CV, induce_cond
            st.enter_context(CV.installed('combined' if self.cond else 'cover'))
            for k in CV.STATS:
                CV.STATS[k] = 0
            for k in induce_cond.STATS:
                induce_cond.STATS[k] = 0
        elif self.cond:
            from rei import induce_cond
            st.enter_context(induce_cond.installed())
            for k in induce_cond.STATS:
                induce_cond.STATS[k] = 0
        if self.rebalance:
            plan = solver.REIBEST.get('BESTD', (None,))[0]
            if solver.DEDUCE == 0.1 and tuple(plan or ()) == DECOMPOSE_PLAN:
                for attr, val in (('DEDUCE', 0.2), ('REIBEST', {**solver.REIBEST, 'BESTD': (REBALANCED_PLAN, False)})):
                    st.callback(setattr, solver, attr, getattr(solver, attr)); setattr(solver, attr, val)
                self.info['rebalanced'] = True
            else:
                self.info['rebalanced'] = False       # the base is not the new default's DECOMPOSE schedule: left alone
        self.counts = {'solves': 0, 'sm_programs_yielded': 0, 'plan_consistent': 0, 'plan_calls': 0}
        self._st = st
        return self

    def _collect(self):
        ind = self._ind
        if ind is None:
            return
        self.counts['solves'] += 1
        self.counts['sm_programs_yielded'] += len(ind.sm_yielded)
        for e in getattr(ind, 'plan_log', []):
            self.counts['plan_calls'] += 1
            self.counts['plan_consistent'] += e[1] == 'consistent'

    def __exit__(self, *exc):
        self._st.close()
        return False

    def stats(self):
        out = dict(self.counts, **self.info, i1=self.i1, plan=self.plan, cond=self.cond, cover=self.cover)
        if self.cover:
            from rei import cover as CV
            out['cover'] = dict(CV.STATS)
        if self.cond:
            from rei import induce_cond
            out['cond'] = dict(induce_cond.STATS)
        return out


def sm(**opts):
    return SMPlugin(**opts)


def planning(**opts):
    return SMPlugin(**{'plan': True, **opts})


def conditional(**opts):
    return SMPlugin(**{'cond': True, **opts})


def cover(**opts):
    """COVER (EUSolver-style) combined with COND-1, with the SM hypotheses."""
    return SMPlugin(**{'cover': True, 'cond': True, **opts})


def all_sm(**opts):
    """SM hypotheses + conditional bodies + planning together."""
    return SMPlugin(**{'plan': True, 'cond': True, 'cover': True, **opts})
