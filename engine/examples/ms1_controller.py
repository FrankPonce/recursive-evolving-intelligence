"""MS1-A: minimal executable metacognitive controller (DEVELOPMENT). Can strategies that govern Genesis's own search
(which knowledge to retrieve, when, for how long, when to fall back to plain search) be DISCOVERED, and do they beat
strong human-designed controllers?

Organisms: the persistent Genesis checkpoints from M4 v1 (external arm, round 2; trained on train[:40] of
ca2_diag.generate(seed, 8, 40)). Tasks: ca2_diag.generate(seed, 8, 80); train[:40] is identical to the organism's
training set, related/unrelated are fresh. Controller-training tasks: related[:40] + unrelated[:40]. Test tasks:
related[40:] + unrelated[40:]. Unrelated tasks are same-size random programs: knowledge often misleads there.

Cognitive actions (MODES), each a resumable search process over the same enumerator:
  plain   no knowledge                          know    library macros + learned grammar (prices)
  lib     library macros, uniform grammar       gram    learned grammar only, no macros
  focus   the 2 library entries most relevant to THIS task's observable cases + grammar (adaptive knowledge activation)
A controller is bounded JSON: [rules..., default] with rule = [condition, schedule], condition = [feature, '>=', t] or
['and', c1, c2]; schedule = [[mode, seconds], ...] (the last slice takes what is left of the budget; a mode that appears
twice RESUMES where it stopped). Features are computed from the task's visible cases and the organism's library only.

Controller classes (Astra's distinction):
  P   parameter tuning: best single global schedule                           (no conditions)
  C1  compositional strategy synthesis: best one-rule controller              (feature-conditioned schedules)
  C2  depth-2 decision tree of schedules
  R1  random controllers with C1's complexity (mean of 200)
Human-designed: H0 plain, Hk know, H1 protected portfolio (Genesis.reason: plain 65 % then know), H2 adaptive
interleave (plain/know doubling slices 0.5, 0.5, 1, 1, 2, 2, ...), H3 relevance rule (designed BEFORE any data:
if the most relevant library entry overlaps the outputs by >= 0.5, know first for 6.5 s, else the portfolio).
Mechanism invention (new modes, new features) is NOT in MS1-A.

Discovery is charged: recording every mode on the 80 controller-training tasks (wall-clock, summed over workers) plus
the controller search. Deployment cost (features) is charged inside every task's budget in live runs.

  python examples/ms1_controller.py record OUT --seed S --ckpt CKPT [--seconds 10] [--workers 18] [--n 80]
  python examples/ms1_controller.py discover OUT           (simulation on recorded times; writes controllers.json)
  python examples/ms1_controller.py live OUT [--workers 18] (real resumable execution of all arms on the TEST tasks)
"""
import itertools
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import search  # noqa: E402
from exnihilo.cosmos import dump, digest, execute  # noqa: E402
from exnihilo.genesis import Genesis, _ctx, _fits, _inputs  # noqa: E402
from ca2_diag import generate  # noqa: E402

MODES = ('plain', 'know', 'lib', 'gram', 'focus')
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError)
BUDGET = 10.0
FEATS = ('out_list', 'len_ratio', 'subset', 'sorted_out', 'lib_fit', 'lib_overlap', 'lib_len', 'lib_kind')


class Found(Exception):
    pass


class Timed(search.Enumerator):
    """Enumerator that stops the moment a program reproduces the task's outputs (resumable across slices)."""
    def arm(self, task):
        xs = _inputs(task); first = {}
        for c in task['cases']: first.setdefault(dump(c['input']), c['output'])
        self.task = task; self.tsig = digest([first[dump(x)] for x in xs]); self.done = 0; self.spent = 0.0

    def _try(self, r, q, lvl):
        n0 = len(self.trials); super()._try(r, q, lvl)
        if len(self.trials) > n0 and self.trials[-1]['signature'] == self.tsig and _fits(q, self.task['cases']): raise Found(q)

    def slice(self, seconds):
        """Run up to `seconds` more; returns (program or None, seconds used). Resumes at the first unfinished level."""
        t0 = time.perf_counter()
        try:
            if self.done < 12: self.done = self.run(seconds, start=self.done + 1)
            prog = None
        except Found as f: prog = f.args[0]
        used = time.perf_counter() - t0; self.spent += used; return prog, used


# ------------------------------------------------------------------ knowledge views and features (organism state only)
def _apply(body, x):
    try: return execute(body, x, {})
    except ERR: return None


def _jacc(a, b):
    if not isinstance(a, list) or not isinstance(b, list): return 0.0
    A, B = {dump(v) for v in a}, {dump(v) for v in b}
    return len(A & B) / len(A | B) if A | B else 1.0


def relevance(task, lib):
    """Per library entry: mean overlap between entry(x) and y over the visible cases."""
    out = []
    for e in lib:
        s = 0.0
        for c in task['cases']:
            v = _apply(e['body'], c['input']); y = c['output']
            s += 1.0 if v is not None and dump(v) == dump(y) else _jacc(v, y)
        out.append(s / len(task['cases']))
    return out


def features(task, lib):
    cs = task['cases']; ys = [c['output'] for c in cs]; xs = [c['input'] for c in cs]
    f = {'out_list': float(all(isinstance(y, list) for y in ys))}
    f['len_ratio'] = sum(len(y) / max(1, len(x)) if isinstance(y, list) else 0.0 for x, y in zip(xs, ys)) / len(cs)
    f['subset'] = float(all(isinstance(y, list) and {dump(v) for v in y} <= {dump(v) for v in x} for x, y in zip(xs, ys)))
    f['sorted_out'] = float(all(isinstance(y, list) and all(isinstance(v, (int, float)) for v in y) and y == sorted(y) for y in ys))
    fit = ov = ln = kd = 0.0
    for e in lib:
        vs = [_apply(e['body'], x) for x in xs]
        fit = max(fit, sum(v is not None and dump(v) == dump(y) for v, y in zip(vs, ys)) / len(cs))
        ov = max(ov, sum(1.0 if v is not None and dump(v) == dump(y) else _jacc(v, y) for v, y in zip(vs, ys)) / len(cs))
        ln = max(ln, sum(isinstance(v, list) and isinstance(y, list) and len(v) == len(y) for v, y in zip(vs, ys)) / len(cs))
        kd = max(kd, sum(type(v) is type(y) for v, y in zip(vs, ys)) / len(cs))
    f.update(lib_fit=fit, lib_overlap=ov, lib_len=ln, lib_kind=kd)
    return {k: round(v, 4) for k, v in f.items()}


def mode_args(mode, state, rel):
    lib = state['library']; oc = state['op_cost']
    macros = [('list', e['body'], e['cost']) for e in lib]
    if mode == 'plain': return [], {}
    if mode == 'know': return macros, oc
    if mode == 'lib': return [('list', e['body'], 1) for e in lib], {}
    if mode == 'gram': return [], oc
    if mode == 'focus':
        top = sorted(range(len(lib)), key=lambda i: (-rel[i], i))[:2]
        return [macros[i] for i in top], oc
    raise ValueError(mode)


def make_enum(task, mode, state, rel):
    macros, oc = mode_args(mode, state, rel); xs = _inputs(task)
    e = Timed({'t': {'train': xs, 'probe': xs}}, macros); e.op_cost = dict(oc); e.run(0.0); e.arm(task); return e


# ------------------------------------------------------------------ controllers
def cond_ok(c, f):
    if c[0] == 'and': return cond_ok(c[1], f) and cond_ok(c[2], f)
    return f[c[0]] >= c[2] if c[1] == '>=' else f[c[0]] < c[2]


def pick(ctrl, f):
    for rule in ctrl[:-1]:
        if cond_ok(rule[0], f): return rule[1]
    return ctrl[-1]


def slices(sched, budget):
    out, left = [], budget
    for i, (m, d) in enumerate(sched):
        d = left if i == len(sched) - 1 else min(d, left)
        if d > 0: out.append((m, d)); left -= d
    return out


def simulate(sched, tau, budget=BUDGET):
    """(solved, seconds) for a schedule given per-mode times to solution tau[m] (None = not within the recording)."""
    cum = {m: 0.0 for m in MODES}; t = 0.0
    for m, d in slices(sched, budget):
        tm = tau.get(m)
        if tm is not None and cum[m] + d >= tm: return 1, t + (tm - cum[m])
        cum[m] += d; t += d
    return 0, budget


def interleave(a='plain', b='know', budget=BUDGET):
    s, d, t = [], 0.5, 0.0
    while t < budget:
        for m in (a, b): s.append([m, d]); t += d
        d *= 2
    return s


HUMAN = {
    'H0_plain': [[['plain', BUDGET]]],
    'Hk_know': [[['know', BUDGET]]],
    'H1_portfolio': [[['plain', 6.5], ['know', BUDGET]]],
    'H2_interleave': [interleave()],
    'H3_relevance': [[['lib_overlap', '>=', 0.5], [['know', 6.5], ['plain', BUDGET]]], [['plain', 6.5], ['know', BUDGET]]],
}
DUR = (0.5, 1.0, 2.0, 3.5, 5.0, 6.5)


def schedules():
    out = [[[m, BUDGET]] for m in MODES]
    for m1, m2 in itertools.permutations(MODES, 2):
        out += [[[m1, d], [m2, BUDGET]] for d in DUR]
    for m1, m2, m3 in itertools.product(MODES, repeat=3):
        if m1 == m2 or m2 == m3: continue
        out += [[[m1, d1], [m2, d2], [m3, BUDGET]] for d1 in DUR for d2 in DUR if d1 + d2 < BUDGET]
    return out


def score_matrix(scheds, rows):
    """rows: [{'tau':..}] -> per schedule per task (solved, seconds)."""
    return [[simulate(s, r['tau']) for r in rows] for s in scheds]


def best(M, idx):
    """Index of the schedule maximising solved (then minimising seconds) over task subset idx; returns (i, solved, secs)."""
    bi, bv = 0, (-1, 0.0)
    for i, row in enumerate(M):
        v = (sum(row[j][0] for j in idx), -sum(row[j][1] for j in idx))
        if v > bv: bi, bv = i, v
    return bi, bv[0], -bv[1]


def conditions(rows):
    cs = []
    for f in FEATS:
        vals = sorted({r['f'][f] for r in rows})
        qs = vals[1:] if len(vals) <= 6 else sorted({vals[int(q * (len(vals) - 1))] for q in (0.2, 0.35, 0.5, 0.65, 0.8)} - {vals[0]})
        cs += [[f, '>=', t] for t in qs]
    return cs


def discover(rows, seed=0):
    S = schedules(); t0 = time.perf_counter(); M = score_matrix(S, rows); allj = list(range(len(rows)))
    i, sv, _ = best(M, allj); P = [S[i]]
    C = conditions(rows); c1 = (None, -1, 0.0)
    for c in C:
        T = [j for j in allj if cond_ok(c, rows[j]['f'])]; F = [j for j in allj if j not in T]
        if not T or not F: continue
        a, va, sa = best(M, T); b, vb, sb = best(M, F)
        if (va + vb, -(sa + sb)) > (c1[1], -c1[2]): c1 = ([[c, S[a]], S[b]], va + vb, sa + sb)
    C1 = c1[0] or P
    c2 = (None, -1, 0.0)
    for c in C:  # depth 2: root condition, then the best one-rule split inside each side (exhaustive, decomposable)
        T = [j for j in allj if cond_ok(c, rows[j]['f'])]; F = [j for j in allj if j not in T]
        if not T or not F: continue
        sides = []
        for side in (T, F):
            bb = (None, -1, 0.0)
            for d in C:
                TT = [j for j in side if cond_ok(d, rows[j]['f'])]; FF = [j for j in side if j not in TT]
                if not TT or not FF: continue
                a, va, sa = best(M, TT); b, vb, sb = best(M, FF)
                if (va + vb, -(sa + sb)) > (bb[1], -bb[2]): bb = ((d, S[a], S[b]), va + vb, sa + sb)
            if bb[0] is None: a, va, sa = best(M, side); bb = ((None, S[a], S[a]), va, sa)
            sides.append(bb)
        tot = (sides[0][1] + sides[1][1], -(sides[0][2] + sides[1][2]))
        if tot > (c2[1], -c2[2]):
            (d1, a1, b1), (d2, a2, b2) = sides[0][0], sides[1][0]
            rules = []
            if d1: rules.append([['and', c, d1], a1])
            rules.append([c, b1 if d1 else a1])
            if d2: rules.append([d2, a2])
            c2 = (rules + [b2], tot[0], -tot[1])
    C2 = c2[0] or C1
    rng = random.Random(seed); R1 = []
    while C and len(R1) < 200:
        R1.append([[rng.choice(C), rng.choice(S)], rng.choice(S)])
    return {'P': P, 'C1': C1, 'C2': C2}, R1, time.perf_counter() - t0, len(S), len(C)


def evaluate(ctrl, rows):
    res = [simulate(pick(ctrl, r['f']), r['tau']) for r in rows]
    return sum(s for s, _ in res), round(sum(t for _, t in res), 1)


# ------------------------------------------------------------------ jobs
def _warm(sub):
    with _ctx(sub): search.Enumerator({'t': {'train': [[1, 2, 3]], 'probe': [[1, 2, 3]]}}).run(0.0)


def rec_job(a):
    tid, task, mode, state, rel, budget = a
    with _ctx(state['substrate']):
        e = make_enum(task, mode, state, rel); prog, used = e.slice(budget)
    return tid, mode, (round(used, 3) if prog is not None else None)


def live_job(a):
    arm, tid, task, ctrl, state = a
    with _ctx(state['substrate']):
        t0 = time.perf_counter(); lib = state['library']
        f = features(task, lib); rel = relevance(task, lib); enums = {}; prog = None
        left = BUDGET - (time.perf_counter() - t0)
        for m, d in slices(pick(ctrl, f), left):
            d = min(d, BUDGET - (time.perf_counter() - t0))
            if d <= 0: break
            if m not in enums: enums[m] = make_enum(task, m, state, rel)
            prog, _ = enums[m].slice(d)
            if prog is not None: break
        used = time.perf_counter() - t0; ok = prog is not None and _fits(prog, task["cases"]) and used <= BUDGET + 0.25
    return arm, tid, ok, round(used, 3)


def tasks_for(seed, n):
    _, train, related, unrelated = generate(seed, 8, n)
    h = n // 2
    ctl = related[:h] + unrelated[:h]; test = related[h:] + unrelated[h:]
    return [{'id': t['id'], 'cases': t['cases']} for t in ctl], [{'id': t['id'], 'cases': t['cases']} for t in test]


def opt(argv, k, d): return argv[argv.index(k) + 1] if k in argv else d


def cmd_record(argv):
    out = Path(argv[0]); out.mkdir(parents=True, exist_ok=True)
    seed = int(opt(argv, '--seed', 1)); W = int(opt(argv, '--workers', 18)); n = int(opt(argv, '--n', 80))
    budget = float(opt(argv, '--seconds', BUDGET)); ckpt = Path(opt(argv, '--ckpt', ''))
    g = Genesis.load(ckpt); state = {k: g.state[k] for k in ('substrate', 'library', 'op_cost')}
    ctl, test = tasks_for(seed, n); rows = {}
    with _ctx(state['substrate']):
        for split, ts in (('ctl', ctl), ('test', test)):
            for t in ts:
                tf = time.perf_counter(); f = features(t, state['library']); rel = relevance(t, state['library'])
                rows[t['id']] = {'id': t['id'], 'split': split, 'f': f, 'rel': rel, 'feat_s': round(time.perf_counter() - tf, 4), 'tau': {}}
    jobs = [(t['id'], t, m, state, rows[t['id']]['rel'], budget) for t in ctl + test for m in MODES]
    random.Random(seed).shuffle(jobs); t0 = time.perf_counter()
    with Pool(W, initializer=_warm, initargs=(state['substrate'],)) as p: got = p.map(rec_job, jobs, chunksize=1)
    wall = time.perf_counter() - t0
    for tid, m, tau in got: rows[tid]['tau'][m] = tau
    rec_cpu = {s: 0.0 for s in ('ctl', 'test')}
    for tid, m, tau in got: rec_cpu[rows[tid]['split']] += tau if tau is not None else budget
    res = {'status': 'development (MS1-A record)', 'seed': seed, 'ckpt': str(ckpt), 'state_hash': g.state_hash(), 'budget': budget,
           'modes': MODES, 'wall': round(wall, 1), 'record_cpu_seconds': {k: round(v, 1) for k, v in rec_cpu.items()},
           'rows': list(rows.values())}
    (out / 'record.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    for split in ('ctl', 'test'):
        R = [r for r in rows.values() if r['split'] == split]
        print(split, {m: sum(r['tau'][m] is not None for r in R) for m in MODES},
              'oracle', sum(any(r['tau'][m] is not None for m in MODES) for r in R), flush=True)


def cmd_discover(argv):
    out = Path(argv[0]); rec = json.loads((out / 'record.json').read_text(encoding='utf-8'))
    ctl = [r for r in rec['rows'] if r['split'] == 'ctl']; test = [r for r in rec['rows'] if r['split'] == 'test']
    found, R1, secs, nS, nC = discover(ctl, rec['seed'])
    ctrls = dict(HUMAN); ctrls.update(found)
    sim = {}
    for name, c in ctrls.items():
        sim[name] = {'ctl': evaluate(c, ctl), 'test': evaluate(c, test),
                     'test_rel': evaluate(c, [r for r in test if r['id'].startswith('rel')])[0],
                     'test_unr': evaluate(c, [r for r in test if r['id'].startswith('unr')])[0]}
    r1 = [evaluate(c, test)[0] for c in R1]
    sim['R1_random_mean'] = {'test': round(sum(r1) / len(r1), 2), 'test_max': max(r1)}
    sim['oracle'] = {'test': sum(any(r['tau'][m] is not None for m in MODES) for r in test),
                     'ctl': sum(any(r['tau'][m] is not None for m in MODES) for r in ctl)}
    res = {'status': 'development (MS1-A discover, simulation)', 'seed': rec['seed'], 'discovery_search_seconds': round(secs, 1),
           'n_schedules': nS, 'n_conditions': nC, 'record_cpu_seconds_ctl': rec['record_cpu_seconds']['ctl'],
           'controllers': ctrls, 'sim': sim}
    (out / 'controllers.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    for k, v in sim.items(): print(k, v)
    for k in ('P', 'C1', 'C2'): print(k, json.dumps(found[k]))


def cmd_live(argv):
    out = Path(argv[0]); W = int(opt(argv, '--workers', 18))
    rec = json.loads((out / 'record.json').read_text(encoding='utf-8')); cs = json.loads((out / 'controllers.json').read_text(encoding='utf-8'))
    g = Genesis.load(Path(rec['ckpt'])); state = {k: g.state[k] for k in ('substrate', 'library', 'op_cost')}
    assert g.state_hash() == rec['state_hash']
    _, test = tasks_for(rec['seed'], len([r for r in rec['rows'] if r['split'] == 'ctl']))
    arms = list(cs['controllers'])
    jobs = [(a, t['id'], t, cs['controllers'][a], state) for a in arms for t in test]
    random.Random(rec['seed'] + 5).shuffle(jobs)
    with Pool(W, initializer=_warm, initargs=(state['substrate'],)) as p: got = p.map(live_job, jobs, chunksize=1)
    summ = {}
    for a in arms:
        mine = [x for x in got if x[0] == a]
        summ[a] = {'solved': sum(x[2] for x in mine), 'rel': sum(x[2] for x in mine if x[1].startswith('rel')),
                   'unr': sum(x[2] for x in mine if x[1].startswith('unr')), 'seconds': round(sum(x[3] for x in mine), 1)}
    res = {'status': 'development (MS1-A live, test tasks)', 'seed': rec['seed'], 'summary': summ,
           'rows': [{'arm': a, 'task': t, 'ok': ok, 's': s} for a, t, ok, s in got]}
    (out / 'live.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    for k, v in summ.items(): print(k, v)


if __name__ == '__main__':
    {'record': cmd_record, 'discover': cmd_discover, 'live': cmd_live}[sys.argv[1]](sys.argv[2:])
