"""The textbook: ordinary list functions REI was TAUGHT (experiments/TEXTBOOK-1 to -3 and TEXTBOOK-DEFAULT), offered to a solve as
operators. The author saw no task material; which functions a task gets is read from its visible cases alone (pick).

placement  'first'  the up to 6 functions that look closest to the task are operators and library entries for the whole solve; the
                    picker's work is charged to the solve (TEXTBOOK-1's arm PICK6: the same solves)
           'last'   REI's ordinary stages first; if they find nothing by 80 % of the allowance, the picker and one turn of COMPOSE-1
                    with the functions, NEURO-C2 with the rest (TEXTBOOK-3's arm LAST with its acceptance check corrected)
           ''       off
Which one runs: rei/defaults.py textbook_place (TEXTBOOK_DEFAULT per mode; REI_TEXTBOOK=0 | first | last; never under the legacy switch).

A function is the operator d_tb_<name> (list) or (list, number); d_tb_<name>_k<k> has the k the picker chose built in. They are in the
kernel's table only while something needs them: a solve that was offered them, the check of an answer that came from such a solve, and
wherever library entries or kept solutions that call them are installed (Rei._named). A program that leaves a solve calls d_tb_*
operators, never the solve's temporary library entries, so it can be kept, translated and compiled (rei/to_python.py).

The picker's work grows with the length of the lists, so it has a limit: SHARE of the allowance, and never more than is left. A picker that
reaches it stops before the work that would exceed it, and the solve goes on without functions. In real time the clock stops it as well.

Charge, on top of the evaluator's own: one visit per 8 steps, rounded up (steps); a call above MAX_STEPS is refused.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import inspect
import time as _time                                        # the machine's clock; rei/work.py does not replace it here
from math import isqrt
from pathlib import Path

FILE = Path(__file__).resolve().parent / 'knowledge' / 'textbook_v1.py'
SHA256 = 'd3d19578f4eb4ea808f5fa75f405c58c84b254a81c4e9d59670735cd92dbf3ee'
VERSION = 'textbook-v1'
PLACES = ('first', 'last')
PREFIX = 'd_tb_'
OFFERED = 6
FIRST_FUNCTIONS = 50                                       # the picker chooses among the first 50, "most useful first"
SHARE = 0.2                                                # placement 'last': the reserve; both: the most of an allowance the picker may use
STEPS_PER_VISIT = 8
MAX_STEPS = 100_000
MAX_NUMBER = 10 ** 12
KS = range(10)
MAX_CASES = 8
QUADRATIC = {'count_pairs_summing_to', 'count_inversions', 'sort_by_frequency', 'group_equal', 'next_greater', 'earlier_occurrences',
             'suffix_sums', 'new_records', 'values_occurring_once', 'most_common', 'remove_smallest', 'dense_ranks', 'alternate_low_high',
             'shared_by_halves', 'longest_increasing_block', 'running_products', 'product', 'number_from_digits'}
# a call's steps by function name (source text: rei/to_python.py puts the same expression into compiled programs)
STEPS = {**{n: 'n * n + 1' for n in QUADRATIC},
         **{n: 'n + sum(math.isqrt(abs(x)) for x in xs)' for n in ('divisor_counts', 'keep_primes')},
         'window_sums': 'n * max(1, min(k, n)) + 1', 'repeat_each': 'n * (1 + max(0, k)) + 1', 'extend_by_last_two': 'n + max(0, k) ** 2 + 1'}
_BOOK, _SPECS, _CALLS = [], {}, {}                          # once per process: caches elsewhere know operators by name and function
_ACTIVE = [None]                                           # the First of the running solve
GIVEN = [None]                                             # in a worker of rei/portfolio_pool.py: what the parent's picker chose
LAST = None                                                # the last solve's record; None: nothing was offered to it


def book():
    if not _BOOK:
        if hashlib.sha256(FILE.read_bytes()).hexdigest() != SHA256: raise ValueError(f'{FILE.name} is not the shipped file')
        s = importlib.util.spec_from_file_location('rei_textbook_v1', FILE); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
        _BOOK.extend(m.FUNCTIONS)
    return _BOOK


# ---- the operators ---------------------------------------------------------------------------------------------------
def steps(name, xs, k):
    n = len(xs)
    if name in QUADRATIC: return n * n + 1
    if name in ('divisor_counts', 'keep_primes'): return n + sum(isqrt(abs(x)) for x in xs)
    if name == 'window_sums': return n * max(1, min(k, n)) + 1
    if name == 'repeat_each': return n * (1 + max(0, k)) + 1
    if name == 'extend_by_last_two': return n + max(0, k) ** 2 + 1
    return n + 1


def visits(count): return -(-count // STEPS_PER_VISIT)


def apply(e, xs, k, charge):
    """The function's value. ValueError if it is undefined, too large or too long; charge(visits) is called before the work."""
    if type(xs) is not list or any(type(x) is not int for x in xs) or (e['param'] and type(k) is not int):
        charge(1); raise ValueError('textbook: integers only')
    s = steps(e['name'], xs, k)
    if s > MAX_STEPS:
        charge(1); raise ValueError('textbook: too many steps')
    charge(visits(s))
    try:
        y = e['fn'](list(xs), k) if e['param'] else e['fn'](list(xs))
    except Exception as err:  # noqa: BLE001  (any failure of the function is an operator error)
        raise ValueError(f'textbook: {type(err).__name__}') from None
    values = y if e['returns'] == 'list' else [y]
    if type(values) is not list or any(type(v) is not int or abs(v) > MAX_NUMBER for v in values):
        raise ValueError('textbook: result outside the value limits')
    charge(visits(len(values)))
    return y


def _charge_active(v):
    from rei import work
    m = work.active()
    if m is not None: m.charge('visits_logical', v)


def spec(e, k=None):
    """(operator name, operator); k: the function with that k built in."""
    n = PREFIX + e['name'] + ('' if k is None else f'_k{k}')
    if n not in _SPECS:
        out = 'list' if e['returns'] == 'list' else 'number'
        if e['param'] and k is None: _SPECS[n] = (('list', 'number'), out, lambda x, j, e=e: apply(e, x, j, _charge_active))
        else: _SPECS[n] = (('list',), out, lambda x, e=e, k=k: apply(e, x, k, _charge_active))
    return n, _SPECS[n]


def parse(name):
    """(entry, k or None) of an operator name, or None"""
    if not name.startswith(PREFIX): return None
    where = {e['name']: e for e in book()}; rest = name[len(PREFIX):]
    if rest in where: return where[rest], None
    stem, _, k = rest.rpartition('_k')
    return (where[stem], int(k)) if stem in where and where[stem]['param'] and k in map(str, KS) else None


def known(name):
    """the operator of that name, or None"""
    got = parse(name)
    return None if got is None else spec(*got)[1]


def operators(program):
    """names of the textbook operators a program calls"""
    if not isinstance(program, list) or not program: return set()
    out = {program[0]} if isinstance(program[0], str) and program[0].startswith(PREFIX) else set()
    return out.union(*[operators(c) for c in program[1:]])


def of_entry(name, body):
    """operators() of a library entry, by its content-addressed name"""
    if name not in _CALLS: _CALLS[name] = tuple(sorted(operators(body)))
    return _CALLS[name]


def install(names):
    """put the named operators into the kernel's table; returns those that were not there"""
    from exnihilo import cosmos
    added = []
    for n in sorted(names):
        got = None if n in cosmos.OPS else parse(n)
        if got is not None: cosmos.OPS[n] = spec(*got)[1]; added.append(n)
    return added


@contextlib.contextmanager
def for_memory(name, m):
    """the textbook operators a stored memory of rei/onerei_memory.py calls (itself or in its dependencies), in the table for a block"""
    k = 'memory ' + name
    if k not in _CALLS: _CALLS[k] = tuple(sorted(set().union(*[operators(b) for b in (m['program'], *m['deps'].values())])))
    added = install(_CALLS[k]) if _CALLS[k] else ()
    try: yield
    finally:
        if added:
            from exnihilo import cosmos
            for n in added: cosmos.OPS.pop(n, None)


def source(name):
    """(signature, source lines of _<name>) for rei/to_python.py, or None: the function's own code with apply's checks"""
    got = parse(name)
    if got is None: return None
    e, k = got; (ins, out, _) = spec(e, k)[1]
    own = [l.rstrip() for l in inspect.getsource(e['fn']).splitlines() if not l.startswith('@')]
    call = e['name'] + ('(list(xs), k)' if e['param'] else '(list(xs))')
    lines = [f'def _{name}({"xs, k" if len(ins) == 2 else "xs"}):',
             '    import math', '    from collections import Counter', '    from itertools import accumulate, groupby', '    from math import gcd, isqrt, prod']
    if k is not None: lines.append(f'    k = {k}')
    lines += ['    if type(xs) is not list or any(type(x) is not int for x in xs)' + (' or type(k) is not int' if e['param'] else '') + ": raise ValueError('argument')",
              '    n = len(xs)', f"    if {STEPS.get(e['name'], 'n + 1')} > {MAX_STEPS}: raise ValueError('too many steps')"]
    lines += ['    ' + l if l else l for l in own]
    lines += ['    try: y = ' + call, "    except Exception as err: raise ValueError('undefined') from None",
              '    v = ' + ('y' if out == 'list' else '[y]'),
              f"    if type(v) is not list or any(type(a) is not int or abs(a) > {MAX_NUMBER} for a in v): raise ValueError('value')", '    return y']
    return (tuple(ins), out), lines


# ---- the picker (as measured: experiments/TEXTBOOK-1/offer.py) ---------------------------------------------------------
BEFORE = (('reverse', lambda x: x[::-1]), ('d_nsort', sorted), ('d_tail', lambda x: x[1:]), ('d_init', lambda x: x[:-1]))
AFTER = BEFORE + (('sum', sum), ('d_max', max), ('d_min', min), ('length', len), ('d_head', lambda x: x[0]), ('d_last', lambda x: x[-1]))
EXACT_AFTER_STEP = 2.5                                      # a function plus one step gives the target; one_step's own scale: equal 3, one map 1


def size(v): return len(v) + 1 if isinstance(v, list) else 1


def _after(outs, ys):
    for _, f in AFTER:
        try:
            if all(f(o) == y for o, y in zip(outs, ys)): return True
        except (ValueError, IndexError): pass
    return False


class Stop(Exception):
    """the picker reached its limit"""


def pick(cases, entries, n, room=None, until=None):
    """([(textbook position, k or None)] best first, at most n; visits). Deterministic: ties go to the earlier function, then the smaller k.
    room: the most visits it may use; Stop before the work that would exceed it. until: the same for the clock (perf_counter), real time only"""
    from exnihilo import macfac, semantic_memory as SM
    from rei.solver import Rei
    spent = [0]

    def charge(v):
        spent[0] += v
        if room is not None and spent[0] > room or until is not None and _time.perf_counter() > until: raise Stop
    xs = [c['input'] for c in cases[:MAX_CASES]]; ys = [c['output'] for c in cases[:MAX_CASES]]
    ints = lambda v: isinstance(v, list) and all(type(a) is int for a in v)  # noqa: E731
    charge(visits(sum(map(size, xs)) + sum(map(size, ys))))
    if not xs or not all(map(ints, xs)) or not (all(map(ints, ys)) or all(type(y) is int for y in ys)):
        return [], spent[0]
    ft = macfac.features(list(zip(xs, ys))); seen = {}

    def score(outs):
        """REI's own measure for library entries (Rei._select_relevance: behavior), plus an exact match after one more step"""
        key = repr(outs)
        if key not in seen:
            values = sum(map(size, outs)) + sum(map(size, xs)) + sum(map(size, ys))
            charge(2 * values)
            s = 0.5 * sum(SM.similarity(o, y) for o, y in zip(outs, ys)) / len(ys) + 0.5 * macfac.cosine(ft, macfac.features(list(zip(xs, outs))))
            near = Rei.one_step(outs, ys) if isinstance(ys[0], list) else 3.0 if outs == ys else 0.0
            if near < EXACT_AFTER_STEP and isinstance(outs[0], list):
                charge(visits(len(AFTER) * sum(map(size, outs))))
                if _after(outs, ys): near = EXACT_AFTER_STEP
            seen[key] = s + near
        return seen[key]
    inputs = [(None, xs)]
    for name, f in BEFORE:
        zs = [f(x) for x in xs]; charge(visits(sum(map(size, xs))))
        if zs != xs: inputs.append((name, zs))
    ranked, same = [], set()
    for i, e in entries:
        best = None
        for k in (KS if e['param'] else (None,)):
            key = []
            for name, zs in inputs:
                try: outs = [apply(e, z, k, charge) for z in zs]
                except ValueError: key.append(None); continue
                key.append(repr(outs))
                if outs == zs or all(o == outs[0] for o in outs) and len(outs) > 1: continue      # does nothing, or ignores the input
                s = score(outs) - (0.25 if name else 0.0)
                if best is None or s > best[0]: best = (s, k, key)
        if best is not None and tuple(best[2]) not in same:                                      # behaves like a function already ranked
            same.add(tuple(best[2])); ranked.append((-best[0], i, best[1]))
    return [(i, k) for _, i, k in sorted(ranked, key=lambda r: r[:2])[:n]], spent[0]


def visits_in(seconds):
    """how many visits fit into `seconds` and into what is left of the solve's (or specialist's) allowance"""
    from rei import work
    m = work.active(); one = round(work.RATES['visits_logical'] * work.SCALE); n = round(seconds * work.SCALE) // one
    return max(0, n if m is None or m.limit is None else min(n, (m.limit - m.units()) // m.units_rate['visits_logical']))


def picked(task, seconds):
    """(the picker's choice, its visits, whether it was stopped) with at most `seconds`: of charged work under a work budget, else also of
    the clock"""
    from rei import work
    m = work.active(); entries = list(enumerate(book()))[:FIRST_FUNCTIONS]; room = visits_in(seconds)
    a = (task['cases'], entries, OFFERED, room, _time.perf_counter() + seconds if m is None or m.limit is None else None)
    try: return *(pick(*a) if m is None else work._excluded(m, 'textbook.pick', pick, a, {})), False
    except Stop: return [], room, True


def chosen(picks):
    """([(name, operator, body or None)] in textbook order; the picker's visits; what the record says of it) of picked()"""
    offer, v, stopped = picks
    if stopped: return [], v, {'offered': 0, 'picker_visits': v, 'names': [], 'picker_stopped': True}
    out = []
    for i, k in sorted(offer, key=lambda o: o[0]):          # textbook order, not rank: pools are cached by the set of names
        e = book()[i]
        for name, op in [spec(e)] + ([spec(e, k)] if k is not None else []):
            out.append((name, op, [name, ['input']] if len(op[0]) == 1 and op[1] == 'list' else None))
    return out, v, {'offered': len(offer), 'picker_visits': v, 'names': [book()[i]['name'] + ('' if k is None else f' k={k}') for i, k in offer]}


def takes(task):
    """what both the picker and COMPOSE-1 accept: a list of integers in and out in every case"""
    return bool(task['cases']) and all(type(v) is list and all(type(a) is int for a in v) for c in task['cases'] for v in (c['input'], c['output']))


# ---- one solve -------------------------------------------------------------------------------------------------------
class Off:
    """a solve without the textbook"""
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def pay(self, seconds): return seconds
    def finish(self, r): return r


class First:
    """placement 'first'. Entered outside every other context of Rei.solve; pay() charges the picker inside the profile."""

    def __init__(self, rei, task, seconds): self.rei, self.task, self.seconds = rei, task, seconds

    def __enter__(self):
        global LAST
        from exnihilo.cosmos import dump
        from rei.solver import lib_name
        t0 = _time.perf_counter(); rei = self.rei
        self.picks = GIVEN[0] or picked(self.task, SHARE * self.seconds)
        self.offer, self.visits, record = chosen(self.picks)
        have = {dump(b) for b in rei.library}
        self.bodies = [b for _, _, b in self.offer if b is not None and dump(b) not in have]
        self.entries = {lib_name(b): b[0] for b in self.bodies}
        LAST = {'version': VERSION, 'place': 'first', **record}
        self.archived = rei.archived                        # a function she learned as an entry of her own is offered all the same
        self.library = rei.library
        self.ops = self._put()
        mine = {lib_name(b) for _, _, b in self.offer if b is not None}
        if mine & set(rei.archived): rei.archived = [n for n in rei.archived if n not in mine]
        self.elapsed = _time.perf_counter() - t0
        self.outer = _ACTIVE[0]; _ACTIVE[0] = self
        return self

    @contextlib.contextmanager
    def taken_out(self):
        """her library and archive as they were before this solve, for a block"""
        rei = self.rei; now = rei.library, rei.archived
        rei.library, rei.archived = self.library, self.archived
        try: yield
        finally: rei.library, rei.archived = now

    def _put(self):
        self.rei.library = list(self.rei.library) + self.bodies
        return install(n for n, _, _ in self.offer)

    def _take(self, ops):
        from exnihilo import cosmos
        from exnihilo.cosmos import dump
        for n in ops: cosmos.OPS.pop(n, None)
        keys = {dump(b) for b in self.bodies}
        self.rei.library = [q for q in self.rei.library if dump(q) not in keys]

    def __exit__(self, *a):
        _ACTIVE[0] = self.outer
        self._take(self.ops); self.rei.archived = self.archived
        return False

    def pay(self, seconds):
        from rei import work
        m = work.active()
        if m is None or m.limit is None: return max(0.0, seconds - self.elapsed)      # real time: the picker has already used it
        if not self.visits: return seconds
        m.charge('visits_logical', self.visits)
        return seconds - self.visits * work.RATES['visits_logical']

    def finish(self, r):
        if not isinstance(r, dict) or r.get('program') is None: return r
        ok = r['ok']

        def ok_installed(cases):                            # the program was found with these operators and entries in place
            ops = self._put()
            try: return ok(cases)
            finally: self._take(ops)
        return dict(r, program=rename(r['program'], self.entries), ok=ok_installed)


def before(rei):
    """context: `rei` without what placement 'first' added for the running solve. rei/portfolio_pool.py takes the state its workers
    replay from here: a worker enters the textbook itself, so entries of this solve (or an earlier one) must not be in it"""
    a = _ACTIVE[0]
    return a.taken_out() if a is not None and a.rei is rei else contextlib.nullcontext()


def picks():
    """what the running solve's picker chose, for GIVEN in a worker that replays the solve; None: no placement 'first'"""
    return None if _ACTIVE[0] is None else _ACTIVE[0].picks


def rename(p, names):
    return [names.get(p[0], p[0])] + [rename(c, names) if isinstance(c, list) else c for c in p[1:]] if isinstance(p, list) and p else p


class Last:
    """placement 'last': a specialist of rei/scheduler.py (post), one object per solve. Tasks the picker or COMPOSE-1 cannot take get
    exactly the solve without it. In real time the last stage's cap is lowered by the reserve; under a work budget the scheduler stops
    the ordinary stages at 80 % instead, and until then they are what they are without the textbook."""
    name = 'textbook'

    def __init__(self, rei, task): self.rei, self.task = rei, task; self.ran, self.ops, self.stack = False, [], contextlib.ExitStack()

    def __enter__(self):
        global LAST
        from rei import scheduler
        self.t0 = scheduler.now()
        LAST = {'version': VERSION, 'place': 'last', 'takes': takes(self.task), 'ran': False, 'offered': 0, 'picker_visits': 0}
        if not LAST['takes']: return self
        from exnihilo import reasoning
        from rei import compose1, work
        hook, own_pass = reasoning.TAIL_RESERVE[0], scheduler.first_baseline

        def tail(left=None):
            m = work.active()
            return 0.0 if m is not None and m.limit is not None else hook(left)    # charged work: scheduler.bounded alone keeps the reserve
        self.stack.callback(self.remove)
        reasoning.TAIL_RESERVE[0] = tail; self.stack.callback(reasoning.TAIL_RESERVE.__setitem__, 0, hook)
        # If COMPOSE-1 or CONST-1 answered, MH2's first run of a single component would pass for the solve's own pass: one more charged clock read
        scheduler.first_baseline = lambda: not compose1.SKIP[0] and own_pass(); self.stack.callback(setattr, scheduler, 'first_baseline', own_pass)
        self.stack.enter_context(scheduler.install(self))
        return self

    def __exit__(self, *a): return self.stack.__exit__(*a)

    @property
    def share(self):
        """the reserve belongs to the solve's own pass: none once this ran, and none in MH2's runs of single components"""
        from rei import compose1
        return 0.0 if self.ran or compose1.SKIP[0] else SHARE

    def remove(self):
        from exnihilo import cosmos
        for n in self.ops: cosmos.OPS.pop(n, None)
        self.ops = []

    def propose(self, task, snap, budget, cancel):
        from exnihilo.cosmos import size as nodes
        from rei import compose1, scheduler
        self.ran = True; LAST.update(ran=True, start_s=round(scheduler.now() - self.t0, 6))
        offer, spent, record = chosen(picked(self.task, budget.seconds)); LAST.update(record)
        _charge_active(spent)
        seconds = min(compose1.SHARE * snap['S0'], budget.left())
        if not offer or seconds <= 0: return
        kept = False
        try:
            self.ops = install(n for n, _, _ in offer)
            p = compose1.stage(snap['rei'], {'cases': task['cases']}, seconds, snap['offer'])
            if p is not None:
                fits = self.fits(p, task['cases']); LAST['refused'] = not fits    # COMPOSE-1 checked it already: always False
                kept = fits and not over()
        finally:
            if not kept: self.remove()
        if kept: yield scheduler.Candidate(p, self.name, complexity=nodes(p), work=budget.spent())

    def fits(self, p, cases):
        from rei import compose1
        from rei.solver import ab_ctx
        with ab_ctx(): return compose1.fits(p, cases)        # inside ab_ctx: COMPOSE-1 also uses the A3 operators (d_tail, e_mapi, ...)

    def pay(self, seconds): return seconds

    def finish(self, r):
        used = operators(r.get('program')) if isinstance(r, dict) else ()
        if not used: return r
        ok = r['ok']

        def ok_installed(cases):
            from exnihilo import cosmos
            ops = install(used)
            try: return ok(cases)
            finally: [cosmos.OPS.pop(n, None) for n in ops]
        return dict(r, ok=ok_installed)


def over():
    """True if the specialist's own allowance is used up: the scheduler would refuse the program"""
    from rei import work
    m = work.active()
    return m is not None and m.limit is not None and m.units() > m.limit


def activation(rei, task, place, seconds):
    global LAST
    LAST = None
    return First(rei, task, seconds) if place == 'first' else Last(rei, task) if place == 'last' else Off()
