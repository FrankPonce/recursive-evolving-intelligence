"""Learning one taught step (LESSONS-3, experiments/LESSONS-3/PLAN.md). THE LESSON PROCEDURE is `learn_step`: SEEDED+H
with the piece-first stage (SEEDED+H+PIECES), ON by default since COMPONENT-2 (GO, 2026-12-23; see PIECES below for the
switches back to SEEDED+H). Mechanisms A and B are development, each OFF unless its caller asks for it.

A. LESSON SEARCH, `lesson_search`: on a taught step, before the ordinary solver, a forward enumeration over REI's full
   operator table with the step's own pieces visible and seeded at level 0 (library pieces and learned procedures whose
   declared input type is the step's input type; rei/seeds.py), for a fixed share (A_FRACTION) of the step's work. It runs
   only on steps that have own pieces; others keep today's behaviour. The first program
   that fits the visible cases is returned; otherwise the ordinary solver gets the rest of the step's work. The rest of
   the store stays hidden from it (only the step's own procedures enter the table).

B. COUNTEREXAMPLE RETRY, `learn_with_retry`: when the gate rejects a program, the gate's failing cases join the visible
   cases and the step is searched again; each round is gated on NEW cases never shown. At most ROUNDS retries, all inside
   the step's own total work (the same total the plain gate allows: the first solve plus one relearn). If less than
   MIN_ROUND seconds are left, no further round is tried. Teacher answers (gate cases and counterexamples) are counted.

H. HELPERS STAY VISIBLE, `helpers_closure`: a kept library piece (list -> list, visible to every stage) may call a learned
   procedure. While rei/relevant.py hides the store and rei.taught.visible offers only the step's own procedures, that
   helper is hidden, so the library piece fails ("unknown operator") one step after it was kept (found by sm0,
   tests/test_compound.py on claude/compound-1). H adds every procedure that a visible piece calls, directly or through
   other pieces, to the offered set. Same semantics as COMPOUND-1's `procedure.called` (sm0). Since LESSONS-3 it is
   rei/taught.py's default inside the hidden stage (taught.HELPERS); this module re-exports the same functions.

Both are charged as ordinary work under work budgets (rei/work.py meters; the enumeration's candidates through
Enumerator._try).
"""
from __future__ import annotations

import contextlib
import os
import re

A_FRACTION = 0.5       # share of the search's work for the lesson search (5 of a 10 s step; see PLAN.md for why)
ROUNDS = 3             # counterexample retries at most
MIN_ROUND = 0.5        # a retry needs at least this much work left


# H lives in rei/taught.py since LESSONS-3 (on by default inside the hidden procedure stage); the same functions here.
from rei.taught import helpers_closure, visible_helpers  # noqa: E402,F401


@contextlib.contextmanager
def _store_hidden_except(procs):
    """Only `procs` of the learned-procedure store enter the operator table (as inside rei/relevant.py's stage with
    rei.taught.visible); restored on exit."""
    from rei import taught
    old = taught.HIDDEN[0]; taught.HIDDEN[0] = True
    try:
        with taught.visible(procs):
            yield
    finally:
        taught.HIDDEN[0] = old


def program_result(rei, p):
    """A solver-style result for a program found outside the solver (its pieces installed when it is checked)."""
    from rei import solver

    def ok(cases):
        with solver.ab_ctx(), rei._named():
            return solver._fits(p, cases)
    return {'program': p, 'ok': ok, 'via': 'lesson-search'}


def lesson_search(rei, cases, procs, libs, secs, a_seed=None):
    """A: forward enumeration over the full table, the step's pieces seeded. Call inside rei.solver.language().
    procs: the procedures visible to it (own pieces and, with H, their helpers); a_seed: the procedures to seed (default
    procs). Returns (program or None, work spent in reference seconds, seeds kept)."""
    from rei import seeds, seqtypes as ST, solver, work as W
    from exnihilo import search
    xs = [c['input'] for c in cases]
    try:
        ti = ST.fmt_type(ST.infer_types(cases)[0])
    except Exception:  # noqa: BLE001
        ti = None
    m = W.Meter(); p = None; kept = 0
    with W.work_mode(m), solver.ab_ctx(), _store_hidden_except(procs), rei._named():
        sl = [(n, ['input']) for n in sorted(libs)]                            # list -> list pieces fit a list input
        sl = [s for s in sl if ti is not None and ti.startswith('Seq')]
        seedp = a_seed if a_seed is not None else procs
        sl += [(n, ['input']) for n in sorted(seedp) if ti is not None and rei.learned_procedures[n]['types']['in'] == ti]
        with seeds.seeded(sl):
            e = search.Enumerator({'t': {'train': xs, 'probe': xs}})
            kept = seeds.apply(e)
        e.run(0.0); e.run(secs)
        p = next((t['program'] for t in e.trials if solver._fits(t['program'], cases)), None)
    return p, m.units() / W.SCALE, kept


def first_solve(rei, S, cases, secs, a=None):
    """The step's first search: with A, the lesson search for A_FRACTION of secs and then the ordinary solver on the
    rest; without A, the ordinary solver (stones.solve) as today. Returns (result, spent, stats)."""
    st = {'a_found': False, 'a_spent': 0.0, 'a_seeds': 0}
    spent = 0.0
    if a is not None:
        p, sa, k = lesson_search(rei, cases, a['procs'], a['libs'], A_FRACTION * secs, a.get('seed_procs'))
        st.update(a_spent=round(sa, 3), a_seeds=k); spent += sa
        if p is not None:
            st['a_found'] = True
            return program_result(rei, p), spent, st
    r, s = S.solve(rei, cases, max(0.0, secs - spent))
    return r, spent + s, st


def learn_with_retry(rei, S, vis, hid, gates, secs, relearn, a=None, retry=False):
    """One taught step: the first search (with A if given), then the gate. Without `retry`: exactly the kill test's gate
    (one relearn at `relearn` with the mismatches added, then the second gate). With `retry` (B): up to ROUNDS rounds,
    each adding the failing gate cases and searching again within what is left of secs + relearn, each gated on the
    next gate set (never shown). Returns (program kept or None, record, work spent, cases learned from)."""
    rec = {'relearned': False, 'rounds': 0, 'answers': 0}
    r, spent, st = first_solve(rei, S, vis, secs, a)
    rec.update(st)
    cases = list(vis)
    rec['found'] = r.get('program') is not None
    passed = False
    if not retry:
        g1, g2 = gates[0], gates[1]
        rec['answers'] += len(g1)
        passed = S.ok(r, g1)
        if rec['found'] and not passed:
            bad = [c for c in g1 if not S.ok(r, [c])]
            cases = vis + bad; rec['relearned'] = True; rec['rounds'] = 1
            r, s2 = S.solve(rei, cases, relearn); spent += s2
            rec['answers'] += len(g2)
            passed = S.ok(r, g2)
    else:
        total = secs + relearn
        for k, g in enumerate(gates):
            if r.get('program') is None:
                break
            rec['answers'] += len(g)
            passed = S.ok(r, g)
            if passed:
                break
            left = total - spent; rounds_left = min(ROUNDS - rec['rounds'], len(gates) - 1 - k)
            if rounds_left <= 0 or left < MIN_ROUND:
                break
            bad = [c for c in g if not S.ok(r, [c])]
            cases = cases + bad; rec['relearned'] = True; rec['rounds'] += 1
            r, s2, st2 = first_solve(rei, S, cases, left / rounds_left, a)
            spent += s2; rec['a_found'] = rec['a_found'] or st2['a_found']
            passed = False
    found = r.get('program') is not None
    rec['gate_pass'] = bool(found and passed)
    rec['hidden_exact'] = bool(found and S.ok(r, hid))
    rec['fits_visible'] = bool(found and S.ok(r, cases))
    rec['wrong_bench'] = bool(found and rec['fits_visible'] and hid and not rec['hidden_exact'])
    return (r.get('program') if rec['gate_pass'] else None), rec, spent, cases


def keep_step(rei, p, cases):
    """killtest.keep_step (frozen with the kill test) with one change: the procedure's types come from
    rei.taught.store_types, which falls back to a type variable where seqtypes finds no single input type, so an exact
    step on rows of mixed position types is kept instead of failing with TypeErr. Future runners use this one.
    Returns (label, name or None)."""
    from rei import const1, seqtypes as ST, solver, taught
    from exnihilo.cosmos import dump
    body = const1.expand(p) if const1.literals_in(p) else p
    if all(isinstance(c['input'], list) and isinstance(c['output'], list) for c in cases):
        if body not in rei.library:
            rei.library.append(body)
        return 'library', solver.lib_name(body)
    name = None
    try:
        ti, to, fallback = taught.store_types(cases)
        from rei.lessons import _library_helpers
        rec = {'program': body, 'helpers': _library_helpers(rei, body), 'kind': ST.kernel_kind(to),
               'types': {'scheme': ST.SCHEME, 'in': ST.fmt_type(ti), 'out': ST.fmt_type(to)}, 'source': 'lessons',
               'types_fallback': fallback}
        name = taught.store(rei, rec)
        st = rei.learned_procedures[name]
        if all(dump(taught.run(st['program'], c['input'], st['helpers'])) == dump(c['output']) for c in cases):
            return 'procedure', name
        label = 'not kept (procedure runs differently)'
    except Exception as e:  # noqa: BLE001
        label = f'not kept (procedure: {type(e).__name__})'
    if name is not None:
        (getattr(rei, 'learned_procedures', None) or {}).pop(name, None); (getattr(rei, 'procedures', None) or {}).pop(name, None)
    return label, None


def _library_helpers(rei, body):
    """The library entries a body calls, transitively, as procedure helpers (killtest.library_helpers)."""
    from rei import solver
    lib = {solver.lib_name(e): e for e in (getattr(rei, 'library', None) or [])}

    def ops(q):
        if not isinstance(q, list) or not q or not isinstance(q[0], str):
            return set()
        return {q[0]}.union(*(ops(c) for c in q[1:]))
    out, todo = {}, [body]
    while todo:
        for n in ops(todo.pop()) & set(lib) - set(out):
            out[n] = {'program': lib[n], 'kind': 'list', 'in': 'list'}; todo.append(lib[n])
    return out


# ---- case selection (CASES-1, experiments/CASES-1/PLAN.md; OFF by default) ---------------------------------------------
CASE_SELECTION = [False]     # when on, a lesson runner shows each taught step N_CASES cases chosen from the teacher's pool
N_CASES = 8                  # fixed before CASES-1 (LESSONS-3 diagnosis 5: 8 chosen cases built 6 of 22 steps, 16 built 5)


def teacher_cases(pool, n=N_CASES):
    """n lesson cases chosen from the teacher's own pool (never from gate or hidden cases): the empty input if present,
    then for yes/no outputs alternate the two answers, otherwise prefer new outputs; ties broken by new lengths, then by
    the largest number. Deterministic. The same choice as LESSONS-3's diagnosis 5."""
    from exnihilo.cosmos import dump

    def flat(v):
        if isinstance(v, list):
            for e in v:
                yield from flat(e)
        else:
            yield v
    left = sorted(pool, key=lambda c: dump(c['input'])); out = []
    seen_out, seen_len = set(), set()
    empties = [c for c in left if c['input'] == []]
    if empties:
        out.append(empties[0]); left.remove(empties[0]); seen_out.add(dump(empties[0]['output']))
    boolean = bool(pool) and all(isinstance(c['output'], bool) for c in pool)
    while left and len(out) < n:
        want = None
        if boolean:
            t = sum(1 for c in out if c['output'] is True); want = t <= len(out) - t

        def score(c):
            ln = len(c['input']) if isinstance(c['input'], list) else -1
            ns = [x for x in flat(c['input']) if isinstance(x, (int, float)) and not isinstance(x, bool)]
            return ((want is not None and c['output'] is want), dump(c['output']) not in seen_out, ln not in seen_len,
                    max([abs(x) for x in ns], default=0))
        best = max(left, key=score)
        out.append(best); left.remove(best)
        seen_out.add(dump(best['output'])); seen_len.add(len(best['input']) if isinstance(best['input'], list) else -1)
    return out


# ---- piece-first search (COMPONENT-1, experiments/COMPONENT-1/PLAN.md; OFF unless a runner asks) ------------------------
PIECES_CAP = 5.0          # reference s of work for the piece-first stage; sizes up to PIECES_ALWAYS run regardless
PIECES_ALWAYS = 3         # operator nodes enumerated in full whatever the cap
PIECES_MAX = 4            # operator nodes at most (the 4th only while the cap lasts)
LEVEL3_CAP = 2.0          # reference s for the open level-3 search on steps without pieces (LESSONS-3 COMPONENT.md:
                          # a full level 3 measured 1.71 s for a list input, 0.42 s for a number input)


def _compositions(total, parts):
    if parts == 1:
        yield (total,); return
    for k in range(total + 1):
        for rest in _compositions(total - k, parts - 1):
            yield (k,) + rest


def piece_first(cases, pieces, ops, meter, cap=PIECES_CAP, always=PIECES_ALWAYS, max_ops=PIECES_MAX, scale=None, higher=None,
                need=None):
    """Typed bottom-up search over programs that call EVERY name in `pieces` (the step's own kept pieces; that every one
    is needed is help the lesson's structure gives). Leaves: the input. Nodes: `ops` ({name: (input kinds, output kind,
    function)}, the live first-order table plus the pieces). Terms are kept apart by (values on the visible cases, set of
    pieces used); a candidate is returned when it uses every piece and gives every visible output. Smallest first, then
    operator name order. A piece may also be called as the whole body of a higher-order operator in `higher`
    ({name: (body input kind, body output kind, argument kinds, output kind, run)}): [op, [piece, input], args...], two
    operator nodes plus its arguments; no other bodies are built. Each candidate is charged like an enumerator candidate
    (generated, executed, one visit per case).
    Sizes up to `always` run in full; larger ones only while the meter's work is under `cap` reference s.
    need=(lo, hi) (CARRY-0; None, the default, is COMPONENT-1's rule exactly): a candidate is returned when it calls at
    least lo and at most hi distinct names of `pieces`; terms calling more than hi are dropped.
    Returns (program or None, the size reached: the program's size if found, else the largest size completed,
    candidates)."""
    from exnihilo.cosmos import bounded, dump, kind
    from rei import work as W
    scale = scale or W.SCALE
    xs = [c['input'] for c in cases]; goal = [dump(c['output']) for c in cases]; n = len(xs)
    bit = {p: 1 << i for i, p in enumerate(sorted(pieces))}; full = (1 << len(bit)) - 1
    levels = {0: [(['input'], xs, 0)]}; seen = {(dump(xs), 0)}; count = 0; done = 0
    names = sorted(ops)
    if need is None:
        accept = lambda mask: mask == full                                   # noqa: E731
        drop = lambda mask: False                                            # noqa: E731
    else:
        lo, hi = need
        accept = lambda mask: lo <= bin(mask).count('1') <= hi               # noqa: E731
        drop = lambda mask: bin(mask).count('1') > hi                        # noqa: E731

    def ok_kind(vals, want):
        return want == '*' or all(kind(v) == want for v in vals)
    for size in range(1, max_ops + 1):
        if size > always and meter.units() / scale >= cap:
            break
        new = []; stopped = False
        for name in names:
            ins, out, fn = ops[name]
            for split in _compositions(size - 1, len(ins)):
                if any(s not in levels for s in split):
                    continue
                pools = [[t for t in levels[s] if ok_kind(t[1], want)] for s, want in zip(split, ins)]
                if any(not p for p in pools):
                    continue
                stack = [((), ())]
                for depth in range(len(ins)):
                    stack = [(terms + (t,), ()) for terms, _ in stack for t in pools[depth]]
                for terms, _ in stack:
                    if size > always and meter.units() / scale >= cap:
                        stopped = True; break
                    meter.charge('generated'); meter.charge('executed'); meter.charge('visits_logical', n); count += 1
                    try:
                        vals = [fn(*[t[1][k] for t in terms]) for k in range(n)]
                        for v in vals:
                            bounded(v)
                    except Exception:  # noqa: BLE001
                        continue
                    mask = 0
                    for t in terms:
                        mask |= t[2]
                    mask |= bit.get(name, 0)
                    key = (dump(vals), mask)
                    if drop(mask) or key in seen:
                        continue
                    seen.add(key)
                    prog = [name] + [t[0] for t in terms]
                    if accept(mask) and [dump(v) for v in vals] == goal:
                        return prog, size, count
                    new.append((prog, vals, mask))
                if stopped:
                    break
            if stopped:
                break
        if not stopped and higher:                   # pieces as whole bodies of higher-order operators
            for name in sorted(higher):
                fin, fout, args, hout, run = higher[name]
                for pc in sorted(bit):
                    pins, pout, pfn = ops[pc]
                    if pins[0] not in ('*', fin) or (fout != '*' and pout not in ('*', fout)):
                        continue
                    if size - 2 < 0:
                        continue
                    for split in _compositions(size - 2, len(args)):
                        if any(sz not in levels for sz in split):
                            continue
                        pools = [[t for t in levels[sz] if ok_kind(t[1], want)] for sz, want in zip(split, args)]
                        combos = [()]
                        for pool in pools:
                            combos = [c + (t,) for c in combos for t in pool]
                        for terms in combos:
                            if size > always and meter.units() / scale >= cap:
                                stopped = True; break
                            meter.charge('generated'); meter.charge('executed'); meter.charge('visits_logical', n); count += 1
                            try:
                                vals = [run(pfn, *[t[1][k] for t in terms]) for k in range(n)]
                                for v in vals:
                                    bounded(v)
                            except Exception:  # noqa: BLE001
                                continue
                            mask = bit[pc]
                            for t in terms:
                                mask |= t[2]
                            key = (dump(vals), mask)
                            if drop(mask) or key in seen:
                                continue
                            seen.add(key)
                            prog = [name, [pc, ['input']]] + [t[0] for t in terms]
                            if accept(mask) and [dump(v) for v in vals] == goal:
                                return prog, size, count
                            new.append((prog, vals, mask))
                        if stopped:
                            break
                    if stopped:
                        break
                if stopped:
                    break
        levels[size] = new
        if stopped:
            break
        done = size
    return None, done, count


KEPT_NAME_FIX = [False]   # sm0's finding (2026-12-23): the prefix test below also drops d_last, d_tail and d_take. COMPONENT-1
                          # (co2, 1286aa7) measured it OFF; ON leaves out only names of the form REI gives kept pieces
_KEPT = re.compile(r'd_[lt][0-9a-f]{8}')


def kept_piece_name(n):
    """True for the names REI gives kept pieces: library entries 'd_l' + 8 hex digits (solver), learned procedures 'd_t' + 8
    (taught)"""
    return _KEPT.fullmatch(n) is not None


def live_first_order(pieces, exact=None):
    """The live first-order table (inside a solve's language) plus the step's pieces; other kept pieces left out.
    exact (default KEPT_NAME_FIX[0]): False is COMPONENT-1's prefix test ('d_l', 'd_t'), which also drops the ordinary
    d_last, d_tail and d_take (and textbook operators 'd_tb_...' that are not pieces); True drops only kept-piece names."""
    from exnihilo import cosmos
    exact = KEPT_NAME_FIX[0] if exact is None else exact
    out = {}
    for n, s in cosmos.OPS.items():
        if n not in pieces and (kept_piece_name(n) if exact else n.startswith(('d_l', 'd_t'))):
            continue
        if len(s[0]) <= 3:
            out[n] = s
    return out


def learn_staged(rei, S, vis, hid, g1, g2, secs, relearn, pieces=None, level3=False):
    """killtest.learn, step for step, with an optional stage before the solver and the stage recorded:
    pieces (a set of the step's own kept piece names): piece-first search, charged inside `secs`, cap PIECES_CAP;
    level3: an open search over the full table to level 3 (cap LEVEL3_CAP) on steps without pieces.
    With neither, this is exactly killtest.learn (the gate, one relearn at `relearn` with the mismatches, the second gate),
    plus `via` (the stage that produced the final program). Call inside the step's own offering contexts."""
    from rei import solver, work as W
    from exnihilo import search
    rec = {'relearned': False, 'pre': None, 'pre_found': False, 'pre_spent': 0.0}
    spent = 0.0; r = None
    if pieces or level3:
        m = W.Meter()
        with W.work_mode(m), solver.ab_ctx(), rei._named():
            if pieces:
                rec['pre'] = 'pieces'
                from exnihilo import cosmos
                p, done, cnt = piece_first(vis, pieces, live_first_order(pieces), m, higher=dict(cosmos.HIGHER))
                rec.update(pre_level=done, pre_candidates=cnt)
            else:
                rec['pre'] = 'level3'
                xs = [c['input'] for c in vis]
                e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0)
                rec['pre_level'] = e.run(LEVEL3_CAP, max_level=3)
                p = next((t['program'] for t in e.trials if solver._fits(t['program'], vis)), None)
        rec['pre_spent'] = round(m.units() / W.SCALE, 3); spent += m.units() / W.SCALE
        if p is not None:
            rec['pre_found'] = True; r = program_result(rei, p); r['via'] = rec['pre']
    if r is None:
        r, s = S.solve(rei, vis, max(0.0, secs - spent)); spent += s
    cases = vis
    rec['found'] = r.get('program') is not None
    rec['via_first'] = r.get('via')
    passed = S.ok(r, g1)
    if rec['found'] and not passed:
        bad = [c for c in g1 if not S.ok(r, [c])]
        cases = vis + bad; rec['relearned'] = True
        r, s2 = S.solve(rei, cases, relearn); spent += s2
        passed = S.ok(r, g2)
    found = r.get('program') is not None
    rec['via'] = r.get('via') if found else None
    rec['gate_pass'] = bool(found and passed)
    rec['hidden_exact'] = bool(found and S.ok(r, hid))
    rec['fits_visible'] = bool(found and S.ok(r, cases))
    rec['wrong_bench'] = bool(found and rec['fits_visible'] and hid and not rec['hidden_exact'])
    return (r.get('program') if rec['gate_pass'] else None), rec, spent, cases

# ---- the lesson procedure's default (COMPONENT-2, experiments/COMPONENT-2/RESULT.md, 2026-12-23) -----------------------
# The piece-first stage is ON by default in learn_step. Measured on 95 concepts it was not designed on: 40 acquired against
# 30 for SEEDED+H, 11 won, 1 lost, net 12, p 0.00317 (COMPONENT-1, on the 80 it was designed on: 45 against 33). It ships as
# measured: KEPT_NAME_FIX off, CASE_SELECTION off, no level-3 stage. Off, which is SEEDED+H step for step:
# REI_LESSON_PIECES=0 (inherited by spawned workers), PIECES[0] = False in this process, or learn_step(..., pieces=False).
# REI_LEGACY_DEFAULTS=1 (or defaults.apply(legacy=True)) runs without it unless it is asked for explicitly.
# The frozen runners (LESSONS-2, LESSONS-3, CASES-1, COMPONENT-1, COMPONENT-2, COMPOUND-1) name their arm themselves and
# call killtest.learn or learn_staged, so this default does not reach them.
_PIECES_ENV = os.environ.get('REI_LESSON_PIECES', '')
if _PIECES_ENV not in ('', '0', '1'):
    raise ValueError(f"REI_LESSON_PIECES must be '0' or '1', not {_PIECES_ENV!r}")
PIECES = [None if _PIECES_ENV == '' else _PIECES_ENV == '1']     # None: the default (on, except under the legacy switch)


def pieces_on(pieces=None):
    """Whether a lesson step runs the piece-first stage: the caller's explicit choice, then PIECES[0] / REI_LESSON_PIECES,
    then the default (on; off under the legacy switch). A runner records this value with its rows."""
    if pieces is not None:
        return bool(pieces)
    if PIECES[0] is not None:
        return bool(PIECES[0])
    from rei import defaults
    return not defaults.LEGACY


def learn_step(rei, S, vis, hid, g1, g2, secs, relearn, own=(), pieces=None):
    """One lesson step under the lesson procedure: SEEDED+H+PIECES by default, SEEDED+H with `pieces=False` or with the
    default switched off (`pieces_on`). A drop-in for `killtest.learn(rei, S, vis, hid, g1, g2, secs, relearn)`,
    with the same return (program or None, record, work spent, cases used).

    own: the names of the step's own kept pieces, i.e. what REI kept for the step's direct child steps in this lesson
    (learned procedures and library entries alike). With the stage on and at least one own piece, the piece-first search
    (programs calling every own piece, sizes up to 3 in full, size 4 while under PIECES_CAP) runs first inside `secs`,
    and the solver gets the rest. Requiring every own piece is teacher help: the teacher's cut makes them the step's
    children. Offered entries that are not the step's own (a picker's, earlier lessons') are never required.
    Call it where killtest.learn is called, inside the same offering and seeding contexts, and pass `own`: with the stage
    off, or no own piece, it is killtest.learn step for step."""
    return learn_staged(rei, S, vis, hid, g1, g2, secs, relearn, pieces=set(own) if (own and pieces_on(pieces)) else None)

