"""LIB-BOUND: a bounded ACTIVE vocabulary per solve over REI's persistent archive (Astra, 2026-12-20; P0).

REI keeps everything it acquires: procedural memories (rei/context.py store, with their original experience) and
library entries (the context registry). There is ONE store and ONE index (recall's behavioural ranking, the registry);
nothing here duplicates them. What LIB-BOUND changes is what a single solve is OFFERED:

  caps per solve       at most 8 retrieved procedures (memories), 4 activated abstractions (library entries), 4
                       structural schemas (slot reserved for LANG-STR's shared types; none exist yet)
  gating               compatibility (recall's behavioural rank for memories; rei.select's relevance for library entries),
                       prior utility (times an item contributed to a solution), cost (program size), redundancy (items with
                       identical outputs on the task's visible inputs: the cheaper one is kept)
  probation            items that never contributed may take at most PROBATION slots per kind; proven items take the rest
  demotion             an item offered DEMOTE_AFTER times without ever contributing is demoted: not offered while enough
                       other candidates exist; never deleted (the archive keeps it)
  reserve              a fixed share RESERVE of each solve's remaining allowance goes to the incumbent solver (the full
                       context vocabulary and activation, as without LIB-BOUND) if the bounded phase finds nothing, so
                       retrieval can never monopolize a solve. v2 (2026-12-21, experiments/LIB-1/CONFIRM-V2.md): the
                       split happens only when the bound actually removed something; when the bounded selection already
                       contains the whole context vocabulary and the default activation, the solve is ONE phase with the
                       whole allowance (v1 always split: experiments/LIB-1/RESULT-CONFIRM.md, cause 2). version=1 keeps v1

State (per item: uses, misses, demoted) lives in rei.ctx['libbound'], so it is checkpointed with REI.
Switch: rei.context.LIB_BOUND (None by default: REI unchanged); set it to a Config() to enable.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

# Item 1 (phase accounting, 2026-12-22; measured as their own arms before any default change):
#   PHASE_METER     the bounded phase's work is bounded at the meter by its share (scheduler.metered_phase), so it cannot
#                   run the whole allowance and the reserve phase always gets its share (VOCAB-P7's home phase ran to 10 s)
#   PHASE_ELIGIBLE  split only when something the bound removed could serve this task: a removed library entry or memory
#                   that runs on at least one visible input (VOCAB-P7 split every solve with zero eligible entries, cutting
#                   deduce's cap 1.84 -> 1.27 s); otherwise ONE phase with the whole allowance
PHASE_METER = os.environ.get('REI_PHASE_METER', '0') == '1'
PHASE_ELIGIBLE = os.environ.get('REI_PHASE_ELIGIBLE', '0') == '1'


@dataclass
class Config:
    caps: dict = field(default_factory=lambda: {'procedures': 8, 'abstractions': 4, 'schemas': 4})
    probation: dict = field(default_factory=lambda: {'procedures': 2, 'abstractions': 1})
    reserve: float = 0.4
    demote_after: int = 3
    structural: bool = False      # RELATE-1 structural retrieval: rank by recall order blended with relational similarity
    version: int = 2              # 2: split only when something was cut; 1: always split (the LIB-1 / confirmation runs)


def cut_nothing(lib_a, acts_a, offer, acts):
    """True when the bounded selection already holds everything the reserve phase would offer: every context vocabulary
    entry and every default-activated memory (so a second phase could only repeat the first)."""
    return set(offer) <= set(lib_a) and {e['id'] for e in acts} <= {e['id'] for e in acts_a}


def usable_removed(rei, task, lib_a, acts_a, offer, acts):
    """the removed items (reserve-phase knowledge the bounded phase does not offer) that run on at least one of the task's
    visible inputs; [] means a split could not help this task"""
    from rei import context as CX
    from rei.solver import ab_ctx
    xs = [c['input'] for c in task['cases']]
    out = []
    removed_lib = sorted(set(offer) - set(lib_a))
    have = {e['id'] for e in acts_a}
    removed_mem = [e for e in acts if e['id'] not in have]
    with ab_ctx(), rei._named(offer), CX.activated(rei, acts):
        for n in removed_lib:
            p = [n, ['input']]
            for x in xs:
                try:
                    CX.run(rei, p, x, CX.deps_of(rei, p)); out.append('l:' + n); break
                except Exception:  # noqa: BLE001
                    continue
        for e in removed_mem:
            for x in xs:
                try:
                    CX.run(rei, e['program'], x, e['deps']); out.append('m:' + e['id']); break
                except Exception:  # noqa: BLE001
                    continue
    return out


def state(rei):
    return rei.ctx.setdefault('libbound', {'version': 1, 'items': {}, 'solves': {'bounded': 0, 'reserve': 0, 'none': 0}})


def _item(st, key):
    return st['items'].setdefault(key, {'uses': 0, 'misses': 0, 'demoted': False})


def _size(p):
    return 1 + sum(_size(c) for c in p[1:] if isinstance(c, list)) if isinstance(p, list) else 0


def select_procedures(rei, task, ranked, cfg):
    """Memories for the bounded phase: recall's ranking, redundancy-filtered, demotion and probation applied."""
    from exnihilo.cosmos import dump
    from rei import context as CX
    from rei.solver import ab_ctx
    st = state(rei); cap = cfg.caps['procedures']; prob_cap = cfg.probation['procedures']
    xs = [c['input'] for c in task['cases']]
    live = [e for e in ranked if not _item(st, 'm:' + e['id'])['demoted']]
    pool = live if len(live) >= cap else live + [e for e in ranked if e not in live]
    outs = {}
    with ab_ctx():
        for e in pool:
            try:
                outs[e['id']] = [CX.run(rei, e['program'], x, e['deps']) for x in xs]
            except Exception:  # noqa: BLE001
                pass
    if cfg.structural and pool:                       # RELATE-1: heuristic ranking only (nothing is excluded here)
        from rei import relate
        tsig = relate.signature(xs, [c['output'] for c in task['cases']])
        n = len(pool)
        key = {e['id']: -(i / n) + relate.similarity(tsig, relate.signature(xs, outs[e['id']])) if e['id'] in outs else -9
               for i, e in enumerate(pool)}
        pool = sorted(pool, key=lambda e: -key[e['id']])
    chosen, seen, n_prob = [], {}, 0
    with ab_ctx():
        for e in pool:
            if len(chosen) >= cap:
                break
            it = _item(st, 'm:' + e['id'])
            probationary = it['uses'] == 0
            if probationary and n_prob >= prob_cap:
                continue
            if e['id'] not in outs:
                continue
            sig = dump(outs[e['id']])
            if sig in seen:                                   # redundant: keep the cheaper of the two
                j = seen[sig]
                if _size(e['program']) < _size(chosen[j]['program']):
                    chosen[j] = e
                continue
            seen[sig] = len(chosen); chosen.append(e); n_prob += probationary
    return chosen


LAST_CUT = {}   # bookkeeping of the latest select_abstractions call (what the bound cut); read by solve() into the stats


def select_abstractions(rei, task, vocab, cfg):
    """Library entries for the bounded phase: relevance (rei.select) over non-demoted entries, probation applied.
    KNOWN (dream1, 2026-12-22; not changed here): rei.select returns a SET, which is sorted by name (a content hash)
    before the proven / probation entries are taken, so the relevance order does not decide which 4 are kept.
    LAST_CUT (bookkeeping only: no effect on the selection, the state or charged work) receives what was cut."""
    st = state(rei); cap = cfg.caps['abstractions']; prob_cap = cfg.probation['abstractions']
    vocab = sorted(vocab)
    live = [n for n in vocab if not _item(st, 'l:' + n)['demoted']]
    pool = live if len(live) >= cap else vocab
    if len(pool) > cap:
        saved = rei.topk; rei.topk = 3 * cap
        try:
            ranked = sorted(rei.select(task, pool=pool))
        finally:
            rei.topk = saved
    else:
        ranked = pool
    proven = [n for n in ranked if _item(st, 'l:' + n)['uses'] > 0]
    prob = [n for n in ranked if _item(st, 'l:' + n)['uses'] == 0][:prob_cap]
    kept = set((proven + prob)[:cap])
    cut = sorted(set(ranked) - kept)
    LAST_CUT.clear(); LAST_CUT.update(pool=len(pool), selected=len(ranked), kept=sorted(kept), cut=cut,
                   cut_proven=[n for n in cut if _item(st, 'l:' + n)['uses'] > 0], not_selected=len(pool) - len(ranked))
    return kept


def record(rei, cfg, program, offered_names, acts, names_of_acts):
    """Credit contributing items, charge misses to the rest, demote persistent non-contributors (never delete)."""
    from rei.solver import calls
    st = state(rei); used = set(calls(program)) if program is not None else set()
    for n in offered_names:
        it = _item(st, 'l:' + n)
        if n in used:
            it['uses'] += 1
        else:
            it['misses'] += 1
    for e, n in zip(acts, names_of_acts):
        it = _item(st, 'm:' + e['id'])
        if n in used:
            it['uses'] += 1
        else:
            it['misses'] += 1
    for it in st['items'].values():
        it['demoted'] = it['uses'] == 0 and it['misses'] >= cfg.demote_after


def solve(rei, task, left, offer, acts, ranked, stat):
    """The bounded phase, then (if it finds nothing) the incumbent reserve. Returns {'program', 'via', 'ok'}."""
    from rei import context as CX, solver
    cfg = CX.LIB_BOUND
    t0 = solver.time.perf_counter()
    LAST_CUT.clear()
    lib_a = select_abstractions(rei, task, offer, cfg)
    cutlog = dict(LAST_CUT)
    acts_a = select_procedures(rei, task, ranked, cfg)
    stat.update(libbound_vocab=len(lib_a), libbound_activated=[e['id'] for e in acts_a], libbound_cut=cutlog)
    single = getattr(cfg, 'version', 1) >= 2 and cut_nothing(lib_a, acts_a, offer, acts)
    if not single and PHASE_ELIGIBLE:
        usable = usable_removed(rei, task, lib_a, acts_a, offer, acts)
        stat['libbound_usable_removed'] = len(usable)
        single = not usable                        # nothing removed could serve this task: one phase
    share = left * (1.0 if single else 1.0 - cfg.reserve)
    from rei import scheduler as SCH
    with rei._named(lib_a), CX.activated(rei, acts_a) as names_a:
        rei._last_offer = set(lib_a) | set(names_a)
        r = None
        with SCH.metered_phase(share, PHASE_METER and not single) as ph:
            r = rei._solve(task, share, rei._last_offer)
        if r is None:                              # the phase's own work share ran out: nothing found in it
            r = {'program': None, 'via': None, 'ok': lambda cases: False}
        stat['libbound_phase_exhausted'] = ph['exhausted']
        record(rei, cfg, r.get('program'), lib_a, acts_a, names_a)
    st = state(rei)
    if single:                                   # v2: nothing was cut, so there is no reserve phase to run
        st['solves'].setdefault('single', 0); st['solves']['single'] += 1
        stat['libbound_phase'] = 'single'
        ok = r['ok']

        def ok_s(cases):
            with rei._named(lib_a), CX.activated(rei, acts_a):
                return ok(cases)
        return dict(r, ok=ok_s)
    if r.get('program') is not None:
        st['solves']['bounded'] += 1; stat['libbound_phase'] = 'bounded'
        ok = r['ok']

        def ok_a(cases):
            with rei._named(lib_a), CX.activated(rei, acts_a):
                return ok(cases)
        return dict(r, ok=ok_a)
    remaining = max(0.0, left - (solver.time.perf_counter() - t0))
    stat['libbound_reserve_started'] = True       # records only: the promised fallback ran
    with rei._named(offer), CX.activated(rei, acts) as names:
        rei._last_offer = set(offer) | set(names)
        r = rei._solve(task, remaining, rei._last_offer)
    st['solves']['reserve' if r.get('program') is not None else 'none'] += 1
    stat['libbound_phase'] = 'reserve' if r.get('program') is not None else 'none'
    ok = r['ok']

    def ok_b(cases):
        with rei._named(offer), CX.activated(rei, acts):
            return ok(cases)
    return dict(r, ok=ok_b)
