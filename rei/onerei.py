"""ONE REI (audit O3, experiments/ONE-REI/PLAN.md): today's single-shot search inside AB-2's learning loop.

REI solves each task with the single-shot profile, unchanged. With learning on she also keeps what she solved and turns
it into library entries after each level. With learning off she runs the same solver and keeps nothing. Pieces reused,
not rewritten:
  storage     Rei.solutions + Rei.consolidate(K): AB-2's recursive library rule (subtrees of her own solutions ranked by
              recurrence x (size - 1), K = 12 new entries per consolidation, entries may call earlier ones). In addition,
              every verified WHOLE solution of a level-0 or level-1 task becomes a named entry: ORACLE-2's gain came from
              having the concept itself as one callable, and recurrence x size need not keep a whole solution. Programs
              go through STORE-1's exact translation (rei/translate.py) first. Only her own visible fits are stored: no
              hidden case, witness or answer reaches storage. Semantic memories are NOT written, so the offer below
              governs everything she acquires here.
  the offer   which learned entries a solve sees, in ONE phase with the whole allowance (no split: PHASE-ACCOUNTING lost
              98 solves holding a first phase to 60 %, and nearly every solve would be eligible). The protection is in
              WHICH entries are offered (interference comes from junk entries; ORACLE-2's useful entries hardly diluted
              L0 or the controls):
                eligible   runs without error on at least one visible input
                ranked     evidence on THIS task first (how many of: runs on every visible input, output kind equals the
                           task's output kind, output not constant across the visible inputs, output differs from the
                           input), then prior use, then size
                grouped    eligible entries with identical outputs on every visible input (failures included) are one
                           behaviour on this task; only the group's best (prior use, then smallest, then name) is offered,
                           so copies of one function cannot fill the cap
                capped     at most CAP = 8 behaviours (about 6 concepts per family; L3 needs several at once)
                demoted    offered DEMOTE_AFTER times without ever being used: offered again only when too few others are
                           eligible (LIB-BOUND's rule)
              Offering goes through Rei.archived (an entry not offered is archived for that solve); the base vocabulary and
              TEACH's entries are never touched. With no eligible entry the solve is exactly the learning-off solve.
Every solve runs in its own Rei.exam() in both arms (the caller's job), so the engine's witness statistics, LIB-BOUND
state and META1V2's bank never carry across tasks; only the knowledge kept here does.
"""
from __future__ import annotations

import os

CAP = 8
# ONE+MEMORY (rei/onerei_memory.py, experiments/ONE-MEM): LL's procedural memory inside this loop. MEMORY is the default for a
# Learner that a caller builds (experiment runners: off unless REI_ONE_MEMORY=1). The LIFELONG DEFAULT's own Learner takes
# rei.defaults.lifelong_memory() instead: on since 2026-12-23 (ONE-MEM adopted), off with REI_ONE_MEMORY=0.
MEMORY = os.environ.get('REI_ONE_MEMORY', '0') == '1'
DEMOTE_AFTER = 3
WHOLE_LEVELS = (0, 1)


def _kind(v):
    return 'bool' if type(v) is bool else 'int' if type(v) is int else 'list' if isinstance(v, list) else 'other'


class Learner:
    """One family's learning state: which library entries she acquired here, when, and how they fared."""

    def __init__(self, rei, on=True, k=None):
        self.rei, self.on = rei, on
        rei._onerei_driven = True  # a caller's Learner drives this REI: the lifelong default must not add its own (rei/lifelong_one.py)
        self.k = k
        self.items = {}            # name -> {'level', 'kind', 'offers', 'uses'}
        self.stored = 0; self.translated = 0
        self.level_solutions = []  # this level's kept programs (whole-solution entries)
        self.memories = []         # ONE+MEMORY: dependency-complete procedures (only with memory on)
        self.memory = MEMORY       # this Learner's memory switch (the lifelong default sets it from defaults.lifelong_memory())
        self._sig = {}             # name -> outputs on the current task's visible inputs (set by evidence())
        self._archive_all()

    # ---- storage ---------------------------------------------------------------------------------------------------
    def learn(self, task, program):
        """keep one of her own visible fits (never called with anything else)"""
        if not self.on or program is None:
            return
        from rei import translate as T
        t = T.translate(program)
        p = t if t is not None else program
        self.translated += t is not None and t != program
        self.rei.note_textbook(p)
        self.rei.solutions.append(p); self.level_solutions.append(p); self.stored += 1
        if self.__dict__.get('memory', MEMORY):
            from rei import onerei_memory
            onerei_memory.store(self, task, p)

    def _whole_entries(self, programs):
        """whole solutions that can be library entries (list -> list, within limits, not already there)"""
        from exnihilo.cosmos import dump, infer, IDENT
        from rei.solver import ab_ctx, within_limits, ERR
        have = {dump(b) for b in self.rei.library}; out = []
        with ab_ctx(), self.rei._named():
            for p in programs:
                if p == IDENT or dump(p) in have or not within_limits(p):
                    continue
                try:
                    if infer(p, 'list', {}) == 'list':
                        out.append(p); have.add(dump(p))
                except ERR:
                    pass
        return out

    def consolidate(self, level):
        """after a level: AB-2's recursive library rule over everything she solved so far, plus (levels 0 and 1) every
        whole solution of this level as a named entry"""
        if not self.on:
            return []
        from rei.solver import lib_name, K
        new = list(self.rei.consolidate(self.k or K))
        for e in new:
            self.items.setdefault(lib_name(e), {'level': level, 'kind': 'subtree', 'offers': 0, 'uses': 0})
        if level in WHOLE_LEVELS:
            whole = self._whole_entries(self.level_solutions)
            self.rei.library += whole
            for e in whole:
                self.items.setdefault(lib_name(e), {'level': level, 'kind': 'whole', 'offers': 0, 'uses': 0})
            new += whole
        self.level_solutions = []
        self._archive_all()
        return [lib_name(e) for e in new]

    # ---- the offer -------------------------------------------------------------------------------------------------
    def _archive_all(self):
        self.rei.archived = sorted(self.items)

    def evidence(self, task):
        """eligible learned entries -> evidence score on this task's visible inputs (0..4); ineligible ones absent"""
        from exnihilo import cosmos
        from exnihilo.cosmos import dump
        from rei.solver import ab_ctx
        names = self.rei.names(); out = {}; self._sig = {}
        ys = [c['output'] for c in task['cases']]
        yk = {_kind(y) for y in ys}
        with ab_ctx(), self.rei._named():
            for n in sorted(self.items):
                body = names.get(n)
                if body is None:
                    continue
                outs = []; sig = []
                for c in task['cases']:
                    try:
                        o = cosmos.execute(body, c['input'], {}); outs.append((c['input'], o)); sig.append(dump(o))
                    except Exception:  # noqa: BLE001  (any failure: not runnable on this input)
                        sig.append('err')
                if not outs:
                    continue
                self._sig[n] = tuple(sig)
                score = (len(outs) == len(task['cases'])) \
                    + (len(yk) == 1 and all(_kind(o) in yk for _, o in outs)) \
                    + (len(outs) < 2 or len({dump(o) for _, o in outs}) > 1) \
                    + any(dump(o) != dump(x) for x, o in outs)
                out[n] = int(score)
        return out

    def eligible(self, task):
        return sorted(self.evidence(task))

    def groups(self, evidence):
        """eligible entries grouped by behaviour on this task (identical outputs on every visible input); an entry
        without a recorded signature is its own group"""
        g = {}
        for n in evidence:
            g.setdefault(self._sig.get(n, ('only', n)), []).append(n)
        return list(g.values())

    def choose(self, evidence, info=None):
        """evidence: name -> score; the at most CAP entries offered, one per behaviour group"""
        names = self.rei.names()            # built ONCE per call (was once per entry: ranking grew with the library's square)
        size = lambda n: len(str(names.get(n)))
        demoted_ = lambda n: self.items[n]['uses'] == 0 and self.items[n]['offers'] >= DEMOTE_AFTER   # LIB-BOUND's demotion
        best = [sorted(grp, key=lambda n: (demoted_(n), -self.items[n]['uses'], size(n), n))[0] for grp in self.groups(evidence)]
        rank = lambda n: (-evidence[n], -self.items[n]['uses'], size(n), n)
        fresh = sorted([n for n in best if not demoted_(n)], key=rank)
        demoted = sorted([n for n in best if demoted_(n)], key=rank)
        if info is not None:
            info.update(eligible=len(evidence), groups=len(best), cut=max(0, len(best) - CAP))
        return (fresh + demoted)[:CAP]

    def solve(self, task, seconds):
        """the single-shot solve with the bounded offer; with MEMORY on, first recall (charged inside the allowance, capped)
        and, unless a memory fits exactly, at most R eligible memories as operators in four stages (rei/onerei_memory.py)"""
        if not (self.__dict__.get('memory', MEMORY) and self.on):
            return self._solve_offer(task, seconds)
        from rei import onerei_memory as OM, work as W
        from rei.solver import calls
        mems_all = self.__dict__.setdefault('memories', [])
        if not mems_all:
            r, rec = self._solve_offer(task, seconds)
            rec.update(store=0, recall_units=0, recall_cap_hit=False, exact_recall=False, activated=[], stage_units={})
            return r, rec
        exact, mems, mrec = OM.recall(self, task, round(seconds * W.SCALE))
        if exact is not None:
            from rei.solver import ab_ctx

            def ok_recall(cases, m=exact):
                try:
                    with ab_ctx():
                        return all(OM._dump(OM.run(m, c['input'])) == OM._dump(c['output']) for c in cases)
                except Exception:  # noqa: BLE001
                    return False
            rec = {'offered': [], 'used': [], 'used_levels': [], 'used_kinds': [], 'eligible': 0, 'groups': 0, 'cut': 0,
                   **mrec, 'activated': [], 'stage_units': {}, 'used_memory_tags': [exact['tag']]}
            return {'program': exact['program'], 'via': 'recall', 'ok': ok_recall}, rec
        inner = max(0.0, seconds - mrec['recall_units'] / W.SCALE)       # recall is charged inside the allowance
        stage_units = {}
        with OM.staged(self.rei, mems, stage_units):
            r, rec = self._solve_offer(task, inner)
        names = {OM.op_name(m): m for m in mems}
        used = sorted(calls(r['program']) & set(names)) if r.get('program') is not None else []
        if mems and r.get('program') is not None:
            r = dict(r, ok=OM.with_ops(r['ok'], mems))
        rec.update(mrec, activated=sorted(names), stage_units=stage_units, used_memories=used,
                   used_memory_tags=[names[n]['tag'] for n in used])
        return r, rec

    def _solve_offer(self, task, seconds):
        """the single-shot solve with the bounded offer, one phase, the whole allowance; returns (result, record)"""
        from rei.solver import calls
        rec = {'offered': [], 'used': [], 'used_levels': [], 'used_kinds': [], 'eligible': 0, 'groups': 0, 'cut': 0}
        ev = self.evidence(task) if (self.on and self.items) else {}
        if not ev:
            self._archive_all()
            return self.rei.solve(task, seconds), rec
        chosen = self.choose(ev, rec)
        keep = self.rei.closure(chosen)
        rec['offered'] = chosen
        try:
            self.rei.archived = sorted(n for n in self.items if n not in keep)
            r = self.rei.solve(task, seconds)
            for n in chosen:
                self.items[n]['offers'] += 1
            if r.get('program') is not None:
                used = sorted(calls(r['program']) & keep)
                for n in used:
                    if n in self.items:
                        self.items[n]['uses'] += 1
                rec.update(used=used, used_levels=sorted({self.items[n]['level'] for n in used if n in self.items}, key=str),
                           used_kinds=sorted({self.items[n]['kind'] for n in used if n in self.items}))
            return r, rec
        finally:
            self._archive_all()
