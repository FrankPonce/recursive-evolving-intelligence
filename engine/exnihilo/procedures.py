"""Acquisition procedures as executable programs (docs/INVENTION_ENGINE.md sections 48 and 53). A procedure is JSON data,
at most MAX_STEPS top-level steps, run by this trusted interpreter under a total CPU budget. Steps (none new; a procedure
is a value REI can construct, vary and test):
  ["antiunify"]            add least general patterns of the case pool (exnihilo/antiunify.py)
  ["search", k, secs]      Genesis's search over the pg_ operators on a seeded sample of k cases of the pool
  ["residual"]             restrict the case pool to cases no current candidate explains
  ["rescore"]              score every candidate on the whole training set
  ["keep", share]          drop candidates explaining fewer than share of the training set
  ["reset"]                restore the full case pool
Bounded control (section 53):
  ["if", [OBS, "<"|">=", t], THEN, ELSE]   THEN and ELSE are step lists
  ["repeat", n, BODY]                       n in 1..3
  OBS: pool (pool / training size), explained (share of training cases some candidate explains; computed when read,
  charged), gain (explained now minus explained before the latest candidate-producing step), budget (remaining CPU share).
  Nesting depth <= 2; at most MAX_PRIMITIVE primitive steps after expansion.
Cases are rewrite pairs (longer program, shorter program). Steps are pure: no file, network or host access.
"""
import random
import time

from . import antiunify, programs, traces
from .cosmos import execute
from .genesis import _ctx

MAX_STEPS = 8
MAX_PRIMITIVE = 16
MAX_DEPTH = 2
STEPS = ('antiunify', 'search', 'residual', 'rescore', 'keep', 'reset')
CONTROL = ('if', 'repeat')
OBS = ('pool', 'explained', 'gain', 'budget')
GRID = (0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9)


def _check_cond(c):
    if not (isinstance(c, list) and len(c) == 3 and c[0] in OBS and c[1] in ('<', '>=') and c[2] in GRID):
        raise ValueError(f'bad condition {c!r}')


def _validate_steps(steps, depth):
    if not isinstance(steps, list) or not steps: raise ValueError('a step list is non-empty')
    n = 0
    for s in steps:
        if not isinstance(s, list) or not s or s[0] not in STEPS + CONTROL: raise ValueError(f'unknown step {s!r}')
        op = s[0]
        if op in CONTROL and depth >= MAX_DEPTH: raise ValueError('nesting depth')
        if op == 'if':
            if len(s) != 4: raise ValueError('if takes a condition and two step lists')
            _check_cond(s[1]); n += _validate_steps(s[2], depth + 1) + _validate_steps(s[3], depth + 1)
        elif op == 'repeat':
            if not (len(s) == 3 and isinstance(s[1], int) and 1 <= s[1] <= 3): raise ValueError('repeat takes n (1-3) and a step list')
            n += s[1] * _validate_steps(s[2], depth + 1)
        else:
            if op == 'search' and not (len(s) == 3 and isinstance(s[1], int) and 2 <= s[1] <= 400 and isinstance(s[2], (int, float)) and 0 < s[2] <= 600):
                raise ValueError('search takes k (2-400) and seconds (0-600]')
            if op == 'keep' and not (len(s) == 2 and isinstance(s[1], (int, float)) and 0 <= s[1] <= 1): raise ValueError('keep takes a share in [0, 1]')
            n += 1
    return n


def validate(proc):
    if not isinstance(proc, list) or not 1 <= len(proc) <= MAX_STEPS: raise ValueError('a procedure has 1 to 8 steps')
    if _validate_steps(proc, 0) > MAX_PRIMITIVE: raise ValueError('too many primitive steps after expansion')
    return proc


def explains(g, cand, case):
    lhs, rhs = case
    if cand['kind'] == 'pattern': return antiunify.rewrite(cand['body'], lhs) == rhs
    with _ctx(g.state['substrate']), programs.installed():
        try: return execute(cand['body'], programs.quote(lhs), {}) == programs.quote(rhs)
        except Exception: return False


def run(proc, g, train, budget_cpu, seed=0, cand_rate=None, finalize=False, reserve=0.0):
    """Returns {'candidates', 'cpu', 'wall', 'searched', 'log'}; candidates carry their training coverage and the index of
    the top-level step that produced them. cand_rate (section 49): `search k secs` enumerates secs * cand_rate candidates
    (cut to what the remaining CPU budget buys at that rate) instead of running for wall seconds.
    finalize (section 54, default off): work steps share budget_cpu * (1 - reserve); rescore and keep (finalisation) always
    run, so filtering never silently disappears when search exhausts the work budget. Every run reports whether the
    budget bound (a step skipped or a search cut) in 'bound' and 'bound_events'."""
    validate(proc); rng = random.Random(seed); c0 = time.process_time(); w0 = time.perf_counter()
    S = {'pool': list(train), 'cands': [], 'log': [], 'before': None, 'searched': 0, 'bound': []}
    work = budget_cpu * (1 - reserve) if finalize else budget_cpu
    spent = lambda: time.process_time() - c0

    def mask(c):
        if '_mask' not in c: c['_mask'] = frozenset(j for j, cs in enumerate(train) if explains(g, c, cs)); c['coverage'] = len(c['_mask'])
        return c['_mask']

    def explained(cands):
        return len(frozenset().union(*[mask(c) for c in cands])) / max(1, len(train)) if cands else 0.0

    def observe(name):
        if name == 'pool': return len(S['pool']) / max(1, len(train))
        if name == 'budget': return max(0.0, budget_cpu - spent()) / budget_cpu
        if name == 'explained': return explained(S['cands'])
        if S['before'] is None: return 0.0                                     # gain before any producing step
        return explained(S['cands']) - explained([c for c in S['cands'] if id(c) in S['before']])

    def steps(lst, top):
        for step in lst:
            final = finalize and (step[0] in ('rescore', 'keep') or step[0] in CONTROL)
            if spent() >= work and not final:
                S['log'].append({'step': step, 'skipped': 'budget'}); S['bound'].append({'skipped': step}); continue
            op = step[0]; i = top
            if op == 'if':
                o, cmp, t = step[1]; v = observe(o); take = v < t if cmp == '<' else v >= t
                S['log'].append({'step': ['if', step[1]], 'observed': round(v, 4), 'branch': 'then' if take else 'else'})
                steps(step[2] if take else step[3], top); continue
            if op == 'repeat':
                for _ in range(step[1]): steps(step[2], top)
                continue
            t0 = time.process_time(); pool, cands = S['pool'], S['cands']
            if op in ('antiunify', 'search'): S['before'] = {id(c) for c in cands}
            if op == 'antiunify':
                for lhs, rhs, n in antiunify.learn(pool, 0.0):
                    if n >= 2 and not any(c['kind'] == 'pattern' and c['body'] == [lhs, rhs] for c in cands):
                        cands.append({'kind': 'pattern', 'body': [lhs, rhs], 'source': 'antiunify', 'step': i})
            elif op == 'search' and len(pool) >= 2:
                k, secs = step[1], min(step[2], max(0.0, work - spent()))
                if secs < step[2]: S['bound'].append({'cut': step, 'to_secs': round(secs, 3)})
                n = int(secs * cand_rate) if cand_rate else None
                sample = rng.sample(pool, min(k, len(pool)))
                with programs.installed():
                    task = {'cases': [{'input': programs.quote(l), 'output': programs.quote(r)} for l, r in sample]}
                    p, e = traces.search(g, task, seconds=None if n is not None else secs, cands=n)
                S['searched'] += e.generated
                for P in [e.trace['masks'][m]['program'] for m in e.trace['masks']] + ([p] if p is not None else []):
                    if not any(c['kind'] == 'program' and c['body'] == P for c in cands): cands.append({'kind': 'program', 'body': P, 'source': 'search', 'step': i})
            elif op == 'residual': S['pool'] = [cs for cs in pool if not any(explains(g, c, cs) for c in cands)]
            elif op == 'reset': S['pool'] = list(train)
            elif op in ('rescore', 'keep'):
                for c in cands: mask(c)
                if op == 'keep': S['cands'] = [c for c in cands if c['coverage'] >= step[1] * len(train)]
            S['log'].append({'step': step, 'cpu': round(time.process_time() - t0, 3), 'pool': len(S['pool']), 'candidates': len(S['cands'])})

    for i, step in enumerate(proc): steps([step], i)
    for c in S['cands']: mask(c)                                              # every result is scored once, on the training set
    cands = sorted(S['cands'], key=lambda c: (-c['coverage'], c['kind']))
    for c in cands: c.pop('_mask', None)
    return {'candidates': cands, 'cpu': round(spent(), 2), 'wall': round(time.perf_counter() - w0, 2), 'searched': S['searched'], 'log': S['log'],
            'bound': bool(S['bound']), 'bound_events': S['bound']}


def normalise(proc):
    """Drop no-op steps (sections 48, 53): reset with no residual before it, residual before any candidate-producing step,
    keep 0, trailing residual or reset, and every rescore (rescore only computes coverage, which keep computes itself and the end of the run computes
    anyway: it changes cost, never results); repeat 1 B becomes B; an if with identical branches becomes its branch."""
    def flat(steps):
        out = []
        for s in steps:
            if s[0] == 'repeat':
                body = flat(s[2])
                if s[1] == 1: out += body
                elif body: out.append(['repeat', s[1], body])
            elif s[0] == 'if':
                a, b = flat(s[2]), flat(s[3])
                if a == b: out += a
                else: out.append(['if', list(s[1]), a or [['rescore']], b or [['rescore']]])
            elif s[0] == 'rescore' or (s[0] == 'keep' and s[1] == 0): continue    # no-ops at any depth
            else: out.append(list(s))
        return out
    out = []; produced = False
    for s in flat(proc):
        op = s[0]
        if op == 'reset' and (not out or out[-1][0] == 'reset' or not any(x[0] == 'residual' for x in out)): continue
        if op == 'residual' and not produced: continue
        if op == 'keep' and s[1] == 0: continue
        if op == 'rescore': continue
        produced = produced or op in ('antiunify', 'search') or op in CONTROL; out.append(s)
    while out and out[-1][0] in ('residual', 'reset'): out.pop()                   # pool-only steps at the end change nothing (49.1)
    return out
