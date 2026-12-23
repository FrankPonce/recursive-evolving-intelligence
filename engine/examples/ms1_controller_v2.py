"""MS1-A v2 (DEVELOPMENT) — protocol revision after Astra's review (research/chatgpt_outbox.md, 2026-12-01 late).
v1 (examples/ms1_controller.py, results/ms1a-2026-12-01) is kept unchanged as a development diagnostic.

Fixes relative to v1:
  1. TRUE RESUMPTION. v1's Timed.slice() called Enumerator.run(start=first unfinished level), which rebuilds that level's
     generators: a sliced schedule re-traversed candidates, penalising interleaving (H2) and multi-slice controllers, and
     breaking the simulation's assumption that accumulated mode time = uninterrupted time. v2 keeps each level's
     generators alive across slices (tests/test_ms1.py checks that sliced and uninterrupted candidate sequences agree).
  2. HELD-OUT VALIDITY. Solver and controller see only the visible cases (as before). The returned program is now judged
     by an independent evaluator on the task's HIDDEN cases (8 visible, 8 hidden; ca2_diag.make_task). A mode whose first
     consistent program is wrong stops with a wrong answer; the simulation models that (tau = [seconds, valid]).
  3. COST ACCOUNTING. Recording reports process CPU seconds (time.process_time in each worker) separately from summed
     worker elapsed seconds and the parent's wall-clock.
  4. LIVE RANDOM CONTROLLERS. A frozen sample of 10 of the 200 random C1-complexity controllers runs live too.
Primary (dev) endpoint: valid held-out solves on the test tasks, live. Development target (Astra): >= 10 % relative over
the strongest human controller chosen on development data, with H1, H2 and H3 all retained; C1 vs P isolates
task-dependent selection from schedule tuning.

  python examples/ms1_controller_v2.py record OUT --seed S --ckpt CKPT [--workers 18] [--n 80]
  python examples/ms1_controller_v2.py discover OUT
  python examples/ms1_controller_v2.py live OUT [--workers 18]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import ms1_controller as V1  # noqa: E402
from exnihilo import search  # noqa: E402
from exnihilo.cosmos import dump, digest  # noqa: E402
from exnihilo.genesis import Genesis, _ctx, _fits, _inputs  # noqa: E402
from ca2_diag import generate  # noqa: E402

MODES, BUDGET, HUMAN = V1.MODES, V1.BUDGET, V1.HUMAN
features, relevance, mode_args, pick, slices, opt = V1.features, V1.relevance, V1.mode_args, V1.pick, V1.slices, V1.opt
Found = V1.Found


class Resumable(search.Enumerator):
    """Enumerator whose level generators persist across slices: k slices of s seconds traverse the same candidate
    sequence as one uninterrupted run (up to the 64-candidate batch at which time is checked, as in Enumerator.run)."""
    def arm(self, task):
        xs = _inputs(task); first = {}
        for c in task['cases']: first.setdefault(dump(c['input']), c['output'])
        self.task = task; self.tsig = digest([first[dump(x)] for x in xs]) if task.get('cases') else None
        self.cur = 1; self.gens = None; self.live = set(); self.done = 0; self.spent = 0.0

    def _try(self, r, q, lvl):
        n0 = len(self.trials); super()._try(r, q, lvl)
        if self.tsig and len(self.trials) > n0 and self.trials[-1]['signature'] == self.tsig and _fits(q, self.task['cases']):
            raise Found(q)

    def slice(self, seconds, max_level=12):
        t0 = time.perf_counter(); prog = None
        try:
            while self.cur <= max_level:
                if self.gens is None: self.gens = {r: self._gen(r, self.cur) for r in self.worlds}; self.live = set(self.worlds)
                out = False
                while self.live:
                    if time.perf_counter() - t0 >= seconds: out = True; break
                    for r in sorted(self.live):
                        for _ in range(64):
                            try: q = next(self.gens[r])
                            except StopIteration: self.live.discard(r); break
                            self._try(r, q, self.cur)
                if out: break
                self.done = self.cur; self.cur += 1; self.gens = None
        except Found as f: prog = f.args[0]
        used = time.perf_counter() - t0; self.spent += used; return prog, used


def make_enum(task, mode, state, rel):
    macros, oc = mode_args(mode, state, rel); xs = _inputs(task)
    e = Resumable({'t': {'train': xs, 'probe': xs}}, macros); e.op_cost = dict(oc); e.run(0.0); e.arm(task); return e


def valid(prog, hidden):
    """Independent evaluator: the program must reproduce the hidden cases the solver never saw."""
    return prog is not None and _fits(prog, hidden)


def simulate(sched, tau, budget=BUDGET):
    """tau[m] = None (nothing consistent within the recording) or [seconds, valid]. The first consistent program ends
    the task; it counts only if valid on the hidden cases."""
    cum = {m: 0.0 for m in MODES}; t = 0.0
    for m, d in slices(sched, budget):
        tm = tau.get(m)
        if tm is not None and cum[m] + d >= tm[0]: return (1 if tm[1] else 0), t + (tm[0] - cum[m])
        cum[m] += d; t += d
    return 0, budget




def tasks_for(seed, n):
    """(controller-training, test) as (public task, hidden cases). Public tasks carry visible cases only."""
    _, _, related, unrelated = generate(seed, 8, n); h = n // 2
    pub = lambda ts: [({'id': t['id'], 'cases': t['cases']}, t['hidden']) for t in ts]
    return pub(related[:h] + unrelated[:h]), pub(related[h:] + unrelated[h:])


def _warm(sub):
    with _ctx(sub): search.Enumerator({'t': {'train': [[1, 2, 3]], 'probe': [[1, 2, 3]]}}).run(0.0)


def rec_job(a):
    tid, task, hidden, mode, state, rel, budget = a
    c0 = time.process_time()
    with _ctx(state['substrate']):
        e = make_enum(task, mode, state, rel); prog, used = e.slice(budget)
        ok = valid(prog, hidden)
    return tid, mode, ([round(used, 3), ok] if prog is not None else None), round(time.process_time() - c0, 3), round(used, 3)


def live_job(a):
    arm, tid, task, hidden, ctrl, state = a
    with _ctx(state['substrate']):
        t0 = time.perf_counter(); lib = state['library']
        f = features(task, lib); rel = relevance(task, lib); enums = {}; prog = None
        for m, d in slices(pick(ctrl, f), BUDGET - (time.perf_counter() - t0)):
            d = min(d, BUDGET - (time.perf_counter() - t0))
            if d <= 0: break
            if m not in enums: enums[m] = make_enum(task, m, state, rel)
            prog, _ = enums[m].slice(d)
            if prog is not None: break
        used = time.perf_counter() - t0
        consistent = prog is not None and _fits(prog, task['cases']) and used <= BUDGET + 0.25
        ok = consistent and valid(prog, hidden)
    return arm, tid, consistent, ok, round(used, 3)


def cmd_record(argv):
    out = Path(argv[0]); out.mkdir(parents=True, exist_ok=True)
    seed = int(opt(argv, '--seed', 1)); W = int(opt(argv, '--workers', 18)); n = int(opt(argv, '--n', 80))
    ckpt = Path(opt(argv, '--ckpt', '')); g = Genesis.load(ckpt); state = {k: g.state[k] for k in ('substrate', 'library', 'op_cost')}
    ctl, test = tasks_for(seed, n); rows = {}
    with _ctx(state['substrate']):
        for split, ts in (('ctl', ctl), ('test', test)):
            for t, _ in ts:
                c0 = time.process_time(); f = features(t, state['library']); rel = relevance(t, state['library'])
                rows[t['id']] = {'id': t['id'], 'split': split, 'f': f, 'rel': rel, 'feat_cpu': round(time.process_time() - c0, 4), 'tau': {}}
    jobs = [(t['id'], t, h, m, state, rows[t['id']]['rel'], BUDGET) for t, h in ctl + test for m in MODES]
    random.Random(seed).shuffle(jobs); t0 = time.perf_counter()
    with Pool(W, initializer=_warm, initargs=(state['substrate'],)) as p: got = p.map(rec_job, jobs, chunksize=1)
    wall = time.perf_counter() - t0; cost = {s: {'cpu': 0.0, 'elapsed': 0.0} for s in ('ctl', 'test')}
    for tid, m, tau, cpu, el in got:
        rows[tid]['tau'][m] = tau; cost[rows[tid]['split']]['cpu'] += cpu; cost[rows[tid]['split']]['elapsed'] += el
    res = {'status': 'development (MS1-A v2 record)', 'seed': seed, 'ckpt': str(ckpt), 'state_hash': g.state_hash(), 'budget': BUDGET,
           'modes': MODES, 'parent_wall_seconds': round(wall, 1), 'workers': W,
           'record_cost': {k: {kk: round(vv, 1) for kk, vv in v.items()} for k, v in cost.items()}, 'rows': list(rows.values())}
    (out / 'record.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    for split in ('ctl', 'test'):
        R = [r for r in rows.values() if r['split'] == split]
        print(split, 'consistent', {m: sum(r['tau'][m] is not None for r in R) for m in MODES},
              'valid', {m: sum(bool(r['tau'][m] and r['tau'][m][1]) for r in R) for m in MODES},
              'oracle', sum(any(r['tau'][m] and r['tau'][m][1] for m in MODES) for r in R), flush=True)


def cmd_discover(argv):
    out = Path(argv[0]); rec = json.loads((out / 'record.json').read_text(encoding='utf-8'))
    ctl = [r for r in rec['rows'] if r['split'] == 'ctl']; test = [r for r in rec['rows'] if r['split'] == 'test']
    V1.simulate = simulate  # V1.discover/score_matrix/evaluate use the validity-aware simulation (this process only)
    found, R1, secs, nS, nC = V1.discover(ctl, rec['seed'])
    ctrls = dict(HUMAN); ctrls.update(found)
    live_random = random.Random(rec['seed'] + 9).sample(range(len(R1)), 10)
    for i, k in enumerate(live_random): ctrls[f'R1_{i:02d}'] = R1[k]
    sim = {name: {'ctl': V1.evaluate(c, ctl), 'test': V1.evaluate(c, test)} for name, c in ctrls.items()}
    r1 = [V1.evaluate(c, test)[0] for c in R1]
    sim['R1_all_mean'] = {'test': round(sum(r1) / len(r1), 2)}
    sim['oracle'] = {k: sum(any(r['tau'][m] and r['tau'][m][1] for m in MODES) for r in R) for k, R in (('ctl', ctl), ('test', test))}
    human = ['H0_plain', 'Hk_know', 'H1_portfolio', 'H2_interleave', 'H3_relevance']
    strongest = max(human, key=lambda h: (sim[h]['ctl'][0], -sim[h]['ctl'][1]))
    res = {'status': 'development (MS1-A v2 discover, simulation)', 'seed': rec['seed'], 'discovery_search_cpu_seconds': round(secs, 1),
           'n_schedules': nS, 'n_conditions': nC, 'record_cost_ctl': rec['record_cost']['ctl'],
           'strongest_human_on_ctl': strongest, 'controllers': ctrls, 'sim': sim}
    (out / 'controllers.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    for k, v in sim.items():
        if not k.startswith('R1_'): print(k, v)
    print('strongest human on ctl:', strongest)
    for k in ('P', 'C1', 'C2'): print(k, json.dumps(found[k]))


def cmd_live(argv):
    out = Path(argv[0]); W = int(opt(argv, '--workers', 18))
    rec = json.loads((out / 'record.json').read_text(encoding='utf-8')); cs = json.loads((out / 'controllers.json').read_text(encoding='utf-8'))
    g = Genesis.load(Path(rec['ckpt'])); state = {k: g.state[k] for k in ('substrate', 'library', 'op_cost')}
    assert g.state_hash() == rec['state_hash']
    _, test = tasks_for(rec['seed'], len([r for r in rec['rows'] if r['split'] == 'ctl']))
    jobs = [(a, t['id'], t, h, c, state) for a, c in cs['controllers'].items() for t, h in test]
    random.Random(rec['seed'] + 5).shuffle(jobs)
    with Pool(W, initializer=_warm, initargs=(state['substrate'],)) as p: got = p.map(live_job, jobs, chunksize=1)
    summ = {}
    for a in cs['controllers']:
        mine = [x for x in got if x[0] == a]
        summ[a] = {'valid': sum(x[3] for x in mine), 'consistent': sum(x[2] for x in mine),
                   'valid_rel': sum(x[3] for x in mine if x[1].startswith('rel')), 'valid_unr': sum(x[3] for x in mine if x[1].startswith('unr')),
                   'seconds': round(sum(x[4] for x in mine), 1)}
    rs = [v['valid'] for k, v in summ.items() if k.startswith('R1_')]
    summ['R1_live_mean'] = {'valid': round(sum(rs) / len(rs), 2), 'min': min(rs), 'max': max(rs)}
    res = {'status': 'development (MS1-A v2 live, test tasks, hidden-case validity)', 'seed': rec['seed'],
           'strongest_human_on_ctl': cs['strongest_human_on_ctl'], 'summary': summ,
           'rows': [{'arm': a, 'task': t, 'consistent': c, 'valid': ok, 's': s} for a, t, c, ok, s in got]}
    (out / 'live.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    for k, v in summ.items():
        if not k.startswith('R1_') or k == 'R1_live_mean': print(k, v)


if __name__ == '__main__':
    {'record': cmd_record, 'discover': cmd_discover, 'live': cmd_live}[sys.argv[1]](sys.argv[2:])
