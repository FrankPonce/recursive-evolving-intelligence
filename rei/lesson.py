"""CS-1: learning a parameterized procedure from ONE worked example (EDUCATED profile; first lesson: rolling sums).

A lesson (JSON, developer-supplied; experiments/CS-1/lesson_rolling.json) gives:
  types     the declared seqtypes types of the procedure's input / output (here Pack[Seq[Int],Int] -> Seq[Int])
  cases     worked examples (input -> output)
  trace     one worked execution of a running-state loop: the initial state, rows of named columns
            (current, outgoing, incoming, next) and the emitted states
  law       the update law as a term over the trace's column names (next = current - outgoing + incoming)
What REI does with it (`learn`), every step charged to the work meter given (the lesson's ONE-TIME cost, reported apart
from any solve), and recorded in the returned provenance:
  1. CHECK the stated law on every trace row, and INDEPENDENTLY rediscover a law from the trace rows with LANG-2b's body
     synthesizer (rei.induce.synthesize over the columns); report whether the two agree on the rows.
  2. MAP the law onto the loop form: the trace is a running state with two input streams and an initial value, which
     is e_zscan's shape (rei/scanz.py: body input [state, a_i, b_i] over zip(a, b)); the column -> slot map is
     current -> d_head, incoming -> d_nth(., 1), outgoing -> d_last (the loop form and the slot map are developer
     knowledge of the language, listed as supplied).
  3. FIND the parts by REI's own search on the worked cases (search.Enumerator over the cases' inputs, REI's language
     with the task's selectors): the initial state (a number program equal to each case's FIRST output), the incoming
     stream and the outgoing stream (list programs whose values on the traced case start with the trace's columns).
  4. ASSEMBLE e_zscan(body, init, zip(incoming, outgoing)) from the top candidates and VERIFY it on every worked case with
     the kernel; the first verified program is the acquired procedure.
  5. STORE it in REI's existing library (rei.library, a named entry d_l<hash>, list -> list over the packed input), so
     later solves are offered it like any acquired abstraction, and compiled programs carry it as a library dependency.
Nothing in this module reads evaluation material.
"""
from __future__ import annotations

import json
import time

from rei import engine as _engine  # noqa: F401
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from rei import native_run  # noqa: E402

X = ['input']
SLOTS = {'current': ['d_head', X], 'incoming': ['d_nth', X, ['d_k1', X]], 'outgoing': ['d_last', X]}
TOP = 4
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, AttributeError)


def _subst(term, slots):
    if isinstance(term, str): return slots[term]
    return [term[0]] + [_subst(t, slots) for t in term[1:]]


def _eval_law(term, row):
    if isinstance(term, str): return row[term]
    a = [_eval_law(t, row) for t in term[1:]]
    return {'add': lambda x, y: x + y, 'subtract': lambda x, y: x - y, 'd_mul': lambda x, y: x * y}[term[0]](*a)


def _fits(p, cases):
    try:
        return native_run.fits(cosmos.execute, p, cases)
    except ERR:
        return False


def learn(rei, lesson, seconds=10.0):
    """Acquire the lesson's procedure into rei.library. Returns {'program', 'name', 'provenance'} (program None if the
    lesson failed, with the reason). Call inside rei.solver.language() and the CS-1 arm context (rei/scanz.py
    installed), under a work meter for the lesson's cost."""
    from rei import induce, lang_str, seqtypes as ST, solver
    from rei.solver import ab_ctx, lib_name
    from exnihilo import search
    t0 = time.perf_counter()
    prov = {'supplied': ['types', 'worked cases (%d)' % len(lesson['cases']), 'one worked trace', 'the update law',
                         'loop form e_zscan and its slot map (language knowledge)'],
            'constructed': [], 'steps': {}}
    trace = lesson['trace']; cols = trace['columns']
    rows = [dict(zip(cols, r)) for r in trace['rows']]
    # 1. check the stated law; rediscover one from the trace rows
    law = lesson['law']['next']
    prov['steps']['law_holds_on_trace'] = all(_eval_law(law, r) == r['next'] for r in rows)
    g = induce.Grammar(variables=[(c, [c]) for c in cols if c != 'next'], constants=[])
    try:
        found = induce.synthesize([{c: r[c] for c in cols if c != 'next'} for r in rows], [r['next'] for r in rows], g,
                                  induce.Budget(deadline=solver.time.perf_counter() + 1e9, max_candidates=5000))
    except Exception:  # noqa: BLE001
        found = None
    prov['steps']['rediscovered_law'] = found
    agree = None
    if found is not None:
        try:
            agree = all(induce._eval(found, {c: r[c] for c in cols if c != 'next'}, g) == r['next'] for r in rows)
        except Exception:  # noqa: BLE001
            agree = False
    prov['steps']['rediscovered_agrees_on_rows'] = agree
    if not prov['steps']['law_holds_on_trace']:
        return {'program': None, 'name': None, 'provenance': dict(prov, failed='stated law does not hold on the trace')}
    # 2. map the law onto the loop form
    body = _subst(law, SLOTS)
    prov['constructed'].append('loop body from the law: ' + json.dumps(body))
    # 3. find the parts by search on the worked cases
    task = {'cases': lesson['cases'], 'types': lesson['types']}
    xs = [c['input'] for c in lesson['cases']]
    tc = lesson['cases'][trace['case']]
    inc_col, out_col = [r['incoming'] for r in rows], [r['outgoing'] for r in rows]
    firsts = [c['output'][0] for c in lesson['cases']]
    inits, incs, outs = [], [], []
    with lang_str.task_context(task), ab_ctx():
        e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0)
        ti = xs.index(tc['input'])
        key = lambda p: (cosmos.size(p), dump(p))  # noqa: E731
        prog, seen_n, deadline = None, 0, solver.time.perf_counter() + seconds
        for lvl in range(1, 6):                 # level by level; stop as soon as an assembly verifies
            left = deadline - solver.time.perf_counter()
            if left <= 0: break
            e.run(left, max_level=lvl, start=lvl)
            for tr in e.trials[seen_n:]:
                p = tr['program']
                try:
                    vals = native_run.run_all(cosmos.execute, p, xs)
                except ERR:
                    continue
                if all(type(v) in (int, float) and type(v) is not bool for v in vals) and vals == firsts:
                    inits.append(p)
                v = vals[ti]
                if isinstance(v, list) and all(type(u) in (int, float) for u in v):
                    if v == inc_col: incs.append(p)
                    if v[:len(out_col)] == out_col and len(v) >= len(out_col): outs.append(p)
            seen_n = len(e.trials)
            # 4. assemble and verify (smallest parts first)
            for pi in sorted(inits, key=key)[:TOP]:
                for pa in sorted(incs, key=key)[:TOP]:
                    for pb in sorted(outs, key=key)[:TOP]:
                        q = ['e_zscan', body, pi, ['zip', pa, pb]]
                        if _fits(q, lesson['cases']):
                            prog = q; break
                    if prog: break
                if prog: break
            prov['steps']['levels_searched'] = lvl
            if prog: break
        prov['steps']['candidates'] = {'init': len(inits), 'incoming': len(incs), 'outgoing': len(outs)}
    prov['steps']['search_seconds_wall'] = round(time.perf_counter() - t0, 3)
    if prog is None:
        return {'program': None, 'name': None, 'provenance': dict(prov, failed='no assembled program fits every worked case')}
    prov['constructed'] += ['initial state: ' + json.dumps(prog[2]), 'incoming stream: ' + json.dumps(prog[3][1]),
                            'outgoing stream: ' + json.dumps(prog[3][2]), 'assembled and verified on all worked cases']
    # 5. store in REI's library
    if all(dump(b) != dump(prog) for b in rei.library):
        rei.library.append(prog)
    name = lib_name(prog)
    prov['constructed'].append(f'stored as library entry {name}')
    register(rei, name, prog, lesson['types'])
    return {'program': prog, 'name': name, 'provenance': prov}


def register(rei, name, program, types):
    """Record a stored multi-argument procedure's declared types (rei.procedures, used by rei/argcompose.py to carry its
    arguments by type). Only procedures registered here, by a lesson or a developer, take part."""
    procs = getattr(rei, 'procedures', None)
    if procs is None: procs = rei.procedures = {}
    procs[name] = {'program': program, 'types': dict(types)}


# ---- the EDUCATED profile's language (off by default) ----------------------------------------------------------------
import contextlib  # noqa: E402

EDUCATED_SELECTORS = ('d_a0l', 'd_a1n')
ARGCOMPOSE_ENV = 'REI_EDUCATED_ARGCOMPOSE'          # '0' switches argument-preserving composition off in educated()


@contextlib.contextmanager
def educated(arg_composition=None):
    """The EDUCATED profile, entered explicitly (nothing in REI's default path enters it, so Rei()'s single-shot /
    lifelong searches and REI_LEGACY_DEFAULTS are unchanged):
      language     rei/scanz.py's e_zscan and the generic argument selectors d_a0l / d_a1n (kind-checked) that taught
                   procedures over packed inputs use
      composition  argument-preserving composition of registered procedures (rei/argcompose.py; adopted 2026-12-22 on
                   ARGCOMP-1's frozen rule). On by default; opt out with arg_composition=False, or REI_EDUCATED_ARGCOMPOSE=0
                   when the argument is left None. It is inert without a registered procedure.
    CS-1 and ARGCOMP-1 were run when educated() was the language only: rerun their frozen runners with
    REI_EDUCATED_ARGCOMPOSE=0 (ARGCOMP-1's +AC arms enter argcompose.installed() themselves)."""
    import os
    from rei import argcompose, scanz, lang_str
    if arg_composition is None:
        arg_composition = os.environ.get(ARGCOMPOSE_ENV, '1') != '0'
    added = []
    with scanz.installed(), argcompose.installed(S=bool(arg_composition)):
        try:
            for n in EDUCATED_SELECTORS:
                if n not in cosmos.OPS:
                    cosmos.OPS[n] = lang_str.selector_spec(n); added.append(n)
            yield
        finally:
            for n in added: cosmos.OPS.pop(n, None)
