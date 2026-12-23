"""Genesis — a persistent developmental learner (cognition layer). First consolidation, 2026-12-01.

One organism whose cognitive state survives save/load, instead of throwaway learners inside experiment scripts.
It contains only mechanisms that worked in controlled experiments (docs/RESULTS.md):
  learn       wake (solve what is still unsolved with current knowledge) -> abstraction (compress solutions into a
              library) -> grammar fit (price operators and entries by use)               CA2, DC (bootstrapping)
  reason      protected portfolio: plain enumeration first, then knowledge-assisted search  CA1/CA2 (no average harm)
  hypotheses  every program consistent with the evidence                                   experiment C
  experiment  choose the observation that best splits competing hypotheses (max entropy)   experiment C
  witnesses   acquired deductive capabilities (EX-0 kind 'witness'): admitted only after receiver re-certification,
              persisted with status, provenance and utility; used by reason(policy='bidirectional')   PROP-1A (confirmed)
Not included (tested, not supported): laws learned from the library driving further learning (DL1).

    g = Genesis(); g.learn(tasks, seconds=10); p = g.reason(task, seconds=10); g.save('organism.json')
    g = Genesis.load('organism.json')

A task is {'cases': [{'input': ..., 'output': ...}, ...]} (optionally 'id'). Everything is bounded JSON; no network,
no LLM, standard library only. The state hash identifies an organism at a point in its development.
"""
import contextlib
import hashlib
import json
import math
import time
from multiprocessing import Pool
from pathlib import Path

from .cosmos import dump, execute, kind
from .domains import installed
from . import backward, knowledge, schedule, search
from . import witnesses as W
from .substrates import A3, HIGHER_OPS, higher_installed

ERR = knowledge.ERR
VERSION = 1


def _ctx(substrate):
    stack = contextlib.ExitStack()
    if substrate.get('A3'): stack.enter_context(installed(A3))
    if substrate.get('higher'): stack.enter_context(higher_installed(HIGHER_OPS))
    return stack


def _fits(p, cases):
    try: return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
    except ERR: return False


def _inputs(task):
    xs, seen = [], set()
    for c in task['cases']:
        if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input'])
    return xs


def _search(task, macros, op_cost, seconds, extra_inputs=()):
    xs = _inputs(task)
    e = search.Enumerator({'t': {'train': xs + list(extra_inputs), 'probe': xs}}, macros)
    e.op_cost = dict(op_cost); e.run(0.0); e.run(seconds)
    return e


def _solve(task, macros, op_cost, seconds):
    e = _search(task, macros, op_cost, seconds)
    return next((t['program'] for t in e.trials if _fits(t['program'], task['cases'])), None)


def _wake_job(a):
    substrate, task, macros, op_cost, seconds = a
    with _ctx(substrate): return _solve(task, macros, op_cost, seconds)


def task_key(task):
    return hashlib.sha256(dump([c for c in task['cases']]).encode()).hexdigest()[:16]


class Genesis:
    def __init__(self, substrate=None, library_size=8):
        self.state = {'version': VERSION, 'substrate': substrate or {'A3': True, 'higher': True}, 'library_size': library_size,
                      'library': [], 'op_cost': {}, 'solved': {}, 'history': []}

    # ---------------------------------------------------------------- persistence
    def save(self, path):
        Path(path).write_text(json.dumps(self.state, indent=1, sort_keys=True), encoding='utf-8'); return self.state_hash()

    @classmethod
    def load(cls, path):
        g = cls(); g.state = json.loads(Path(path).read_text(encoding='utf-8'))
        if g.state.get('version') != VERSION: raise ValueError('incompatible organism version')
        return g

    def state_hash(self):
        core = {k: self.state[k] for k in ('version', 'substrate', 'library', 'op_cost', 'solved')}
        if 'witnesses' in self.state:  # absent until the first admission, so earlier organisms keep their hash
            ws = self.state['witnesses']; core['witnesses'] = [[c, ws['entries'][c]['status']] for c in ws['order']]
        return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16]

    def _macros(self):
        return [('list', e['body'], e['cost']) for e in self.state['library']]

    def _log(self, kind_, **kw):
        self.state['history'].append({'event': kind_, 'time': round(time.time(), 1), **kw})

    # ---------------------------------------------------------------- learning
    def learn(self, tasks, seconds=10.0, rounds=2, workers=1):
        """Wake / abstraction / grammar fit. Returns a report; the organism's state changes."""
        t0 = time.perf_counter(); report = []; sub = self.state['substrate']
        for r in range(rounds):
            todo = [t for t in tasks if task_key(t) not in self.state['solved']]
            if not todo: break
            jobs = [(sub, t, self._macros(), self.state['op_cost'], seconds) for t in todo]
            if workers > 1:
                with Pool(workers) as p: got = p.map(_wake_job, jobs, chunksize=1)
            else: got = [_wake_job(j) for j in jobs]
            new = 0
            for t, prog in zip(todo, got):
                if prog is not None: self.state['solved'][task_key(t)] = prog; new += 1
            with _ctx(sub):
                sols = list(self.state['solved'].values())
                bodies = knowledge.compress(sols, self.state['library_size'])
                op_cost, costs = knowledge.fit_grammar(sols, bodies)
            old = {dump(e['body']): e for e in self.state['library']}
            self.state['library'] = [{'body': b, 'cost': c, 'born': old.get(dump(b), {}).get('born', len(self.state['history']))}
                                     for b, c in zip(bodies, costs)]
            self.state['op_cost'] = op_cost
            report.append({'round': r, 'new_solved': new, 'solved_total': len(self.state['solved']), 'library': len(bodies)})
            if new == 0: break
        self._log('learn', tasks=len(tasks), seconds_per_task=seconds, rounds=report, wall=round(time.perf_counter() - t0, 1),
                  state=self.state_hash())
        return report

    def consolidate(self, solutions, source='external'):
        """Absorb solved experiences {key: program} (e.g. solved in a shared worker pool) and refit library and grammar.
        `source` is recorded so external, replayed and dreamed knowledge stay distinguishable (provenance)."""
        for k, p in solutions.items(): self.state['solved'][k] = p
        prov = self.state.setdefault('provenance', {})
        for k in solutions: prov.setdefault(k, source)
        with _ctx(self.state['substrate']):
            sols = list(self.state['solved'].values())
            bodies = knowledge.compress(sols, self.state['library_size'])
            op_cost, costs = knowledge.fit_grammar(sols, bodies)
        old = {dump(e['body']): e for e in self.state['library']}
        self.state['library'] = [{'body': b, 'cost': c, 'born': old.get(dump(b), {}).get('born', len(self.state['history']))}
                                 for b, c in zip(bodies, costs)]
        self.state['op_cost'] = op_cost
        self._log('consolidate', source=source, added=len(solutions), state=self.state_hash())

    def fork(self):
        """An independent copy (same state, separate future) for controlled developmental comparisons."""
        g = Genesis(); g.state = json.loads(json.dumps(self.state)); return g

    # ---------------------------------------------------------------- acquired witnesses (EX-0 kind 'witness')
    def _ws(self):
        return self.state.setdefault('witnesses', {'entries': {}, 'order': [], 'log': [], 'snapshots': {}, 'paths': {}})

    def admit_witness(self, cap, validator='genesis'):
        """Admit a witness capability after EX-0 receiver checks: identity, re-execution of the producer's probes with
        the kernel interpreter, kernel-signature compatibility and independent re-certification on the exhaustive
        domain (exnihilo/witnesses.py). Re-admitting a known id is a no-op. Returns (ok, info)."""
        cid = cap.get('capability_id')
        if 'witnesses' in self.state and cid in self.state['witnesses']['entries']:
            # same identity = same implementation: an independent producer converged on an admitted witness
            e = self.state['witnesses']['entries'][cid]; origins = e.setdefault('origins', [e['capability']['origin']])
            if cap.get('origin') not in origins:
                origins.append(cap.get('origin'))
                self.state['witnesses']['log'].append({'event': 'convergent', 'capability': cid, 'origin': cap.get('origin')})
            return True, 'already admitted (identical implementation)'
        reg = W.registry(); ok, info = reg.admit(cap, validator)
        if not ok:
            self._log('witness-reject', capability=cid, origin=cap.get('origin'), info=info); return ok, info
        ws = self._ws(); c = reg.admitted[cid]
        ws['entries'][cid] = {'capability': c, 'status': 'active',
                              'provenance': 'human' if c['origin'].startswith('human') else 'acquired', 'origins': [c['origin']],
                              'utility': {'reasoning_calls': 0, 'applied': 0, 'accepted': 0, 'rejected': 0,
                                          'on_solution_path': 0, 'valid': 0, 'invalid': 0}}
        ws['order'].append(cid); ws['log'].append({'event': 'admit', 'capability': cid, 'origin': c['origin'], 'info': info})
        self._log('witness-admit', capability=cid, origin=c['origin'], state=self.state_hash())
        return ok, info

    def witness_ids(self, status='active', provenance=None):
        ws = self.state.get('witnesses', {'entries': {}, 'order': []})
        return [c for c in ws['order'] if (status is None or ws['entries'][c]['status'] == status)
                and (provenance is None or ws['entries'][c]['provenance'] == provenance)]

    def set_witness_status(self, cid, status, reason):
        """'active' | 'inactive' (deployment switched off, reversible) | 'revoked' (terminal: unsafe or harmful)."""
        e = self.state['witnesses']['entries'][cid]
        if status not in ('active', 'inactive', 'revoked'): raise ValueError(status)
        if e['status'] == 'revoked' and status != 'revoked':
            raise ValueError('revoked witnesses cannot be re-activated (re-admit a new capability)')
        old = e['status']; e['status'] = status
        self.state['witnesses']['log'].append({'event': 'status', 'capability': cid, 'from': old, 'to': status, 'reason': reason})
        self._log('witness-status', capability=cid, to=status, reason=reason, state=self.state_hash())

    def snapshot_witnesses(self, label):
        ws = self._ws()
        ws['snapshots'][label] = {'order': list(ws['order']), 'status': {c: ws['entries'][c]['status'] for c in ws['order']}}
        return self.state_hash()

    def rollback_witnesses(self, label):
        """Restore the witness set (membership and statuses) of a snapshot; utility records are kept as history."""
        ws = self.state['witnesses']; snap = ws['snapshots'][label]
        for c in [c for c in ws['order'] if c not in snap['order']]: del ws['entries'][c]
        ws['order'] = list(snap['order'])
        for c, st in snap['status'].items(): ws['entries'][c]['status'] = st
        ws['log'].append({'event': 'rollback', 'snapshot': label})
        self._log('witness-rollback', snapshot=label, state=self.state_hash())
        return self.state_hash()

    def _runtime_witnesses(self):
        ws = self.state.get('witnesses')
        if not ws: return []
        return [backward.runtime(c, ws['entries'][c]['capability']['implementation']) for c in self.witness_ids('active')]

    def feedback(self, task, valid):
        """Outcome of the last answer to `task` judged elsewhere (e.g. hidden cases): credited to the witnesses on its
        derivation path, so negative contributions are recorded too."""
        ws = self.state.get('witnesses'); path = ws['paths'].get(task_key(task), []) if ws else []
        for c in path:
            if c in ws['entries']: ws['entries'][c]['utility']['valid' if valid else 'invalid'] += 1
        return path

    def adapt(self, min_applied=50, reason='adapt'):
        """Experience-based deployment: deactivate active witnesses applied at least min_applied times without ever
        being on a solution path, or whose solutions were judged invalid more often than valid."""
        changed = []
        for c in self.witness_ids('active'):
            u = self.state['witnesses']['entries'][c]['utility']
            if (u['applied'] >= min_applied and u['on_solution_path'] == 0) or u['invalid'] > u['valid']:
                self.set_witness_status(c, 'inactive', f"{reason}: applied {u['applied']}, on path {u['on_solution_path']}, "
                                                       f"valid {u['valid']}, invalid {u['invalid']}")
                changed.append(c)
        return changed

    def witness_priors(self):
        """Experience-based expected utility per active witness: the fraction of the organism's backward solutions whose
        derivation path used it (from the utility records; SEL-1 orders and gates on it, never discards)."""
        ws = self.state.get('witnesses')
        if not ws: return {}
        n = max(1, len(ws['paths']))
        return {c: ws['entries'][c]['utility']['on_solution_path'] / n for c in self.witness_ids('active')}

    def _backward(self, task, e, deadline, ops, selector='all'):
        with W.substrate(): return self._backward_in(task, e, deadline, ops, selector)

    def _backward_in(self, task, e, deadline, ops, selector='all'):
        tab, nums, lists = backward.build_table(e)
        ys = []; seen = set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); ys.append(c['output'])
        budget = ops if ops is not None else 10 ** 12
        if selector in ('sel1', 'sel1g', 'sel1gi'):  # SEL-1 selective activation (RESULTS SEL-1); 'all' = every witness (PROP-1A)
            # 'sel1' = pre-specified progressive passes; 'sel1g' = one guarded pass, unguarded only on exhaustion;
            # 'sel1gi' = sel1g + length-indexed list-pool scans in the guarded pass (RESULTS SHARE-0)
            B = backward.Selective(tab, nums, lists, self._runtime_witnesses(), ops=budget, deadline=deadline,
                                   prior=self.witness_priors(), progressive=selector == 'sel1', index=selector == 'sel1gi')
        else: B = backward.Backward(tab, nums, lists, self._runtime_witnesses(), ops=budget, deadline=deadline)
        (prog, path), how = B.run(ys, 3)
        ws = self.state['witnesses']; ok = prog is not None and _fits(prog, task['cases'])
        for c, st in B.per_witness.items():
            u = ws['entries'][c]['utility']; u['reasoning_calls'] += 1
            for k in ('applied', 'accepted', 'rejected'): u[k] += st[k]
        if ok:
            for c in path: ws['entries'][c]['utility']['on_solution_path'] += 1
            ws['paths'][task_key(task)] = path
        return (prog if ok else None), {'table': len(tab), 'goals': B.goals, 'ops': B.ops, 'end': how,
                                         'path': path if ok else [], 'rejected': dict(B.rejected)}

    # ---------------------------------------------------------------- reasoning
    def reason(self, task, seconds=10.0, policy='portfolio', selector='all', plan='P20-50-30'):
        """Answer a task. 'portfolio' protects plain search (65 %) before using knowledge (35 %); 'plain' ignores
        knowledge; 'knowledge' uses it from the start; 'bidirectional' = forward 20 %, then backward search with the
        active acquired witnesses on the forward behaviour table, then forward resumes (PROP-1A W20R)."""
        sub = self.state['substrate']; t0 = time.perf_counter()
        if policy == 'bidirectional': return self._reason_bidirectional(task, seconds, t0, selector=selector)
        if policy == 'scheduled': return self._reason_scheduled(task, seconds, plan, selector)
        with _ctx(sub):
            if policy == 'plain': p = _solve(task, [], {}, seconds)
            elif policy == 'knowledge': p = _solve(task, self._macros(), self.state['op_cost'], seconds)
            else:
                p = _solve(task, [], {}, 0.65 * seconds)
                if p is None: p = _solve(task, self._macros(), self.state['op_cost'], max(0.0, seconds - (time.perf_counter() - t0)))
        self._log('reason', task=task.get('id', task_key(task)), policy=policy, solved=p is not None)
        return p

    def _reason_scheduled(self, task, seconds, plan, selector, ops=None):
        """Scheduled reasoning (exnihilo/schedule.py): exactly resumable forward search and backward search with the
        active witnesses, allocated by a named phase plan whose final forward continuation is protected."""
        with _ctx(self.state['substrate']):
            xs = _inputs(task); e = schedule.ResumableEnumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.arm(task)
            info = {}
            def fwd(sec): return e.slice(seconds=sec)
            def bwd(sec):
                if not self.witness_ids('active'): return None
                p, i = self._backward(task, e, time.perf_counter() + sec, ops, selector); info.update(i); return p
            p, mode, log = schedule.run_schedule(schedule.SCHEDULES[plan], seconds, fwd, bwd)
        how = None if p is None else ('backward' if mode == 'B' else ('forward' if log[-1]['phase'] == 0 else 'forward-resumed'))
        self.last_reasoning = {'how': how, 'plan': plan, 'phases': log, 'generated': e.generated, 'levels_done': e.done, **info}
        self._log('reason', task=task.get('id', task_key(task)), policy='scheduled', plan=plan, solved=p is not None, how=how,
                  witnesses=info.get('path', []))
        return p

    def _reason_bidirectional(self, task, seconds, t0, share=0.2, ops=None, selector='all'):
        with _ctx(self.state['substrate']):
            xs = _inputs(task); e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0)
            t0 = time.perf_counter()  # the operator pool is a one-time substrate cost, outside the budget
            done = e.run(share * seconds); how = None; info = {}
            p = next((t['program'] for t in e.trials if _fits(t['program'], task['cases'])), None)
            if p is not None: how = 'forward'
            elif self.witness_ids('active'):
                p, info = self._backward(task, e, t0 + seconds, ops, selector)
                if p is not None: how = 'backward'
            if p is None and time.perf_counter() - t0 < seconds:
                n = len(e.trials); e.run(max(0.0, seconds - (time.perf_counter() - t0)), start=done + 1)
                p = next((t['program'] for t in e.trials[n:] if _fits(t['program'], task['cases'])), None)
                if p is not None: how = 'forward-resumed'
        self.last_reasoning = {'how': how, **info}
        self._log('reason', task=task.get('id', task_key(task)), policy='bidirectional', solved=p is not None, how=how,
                  witnesses=info.get('path', []))
        return p

    # ---------------------------------------------------------------- hypotheses and experiments
    def hypotheses(self, task, seconds=5.0, probe_inputs=(), limit=5000):
        """Programs consistent with the evidence; probe_inputs keep behaviourally different hypotheses apart."""
        with _ctx(self.state['substrate']):
            e = _search(task, [], {}, seconds, probe_inputs)
            return [t['program'] for t in e.trials if _fits(t['program'], task['cases'])][:limit]

    def experiment(self, hypotheses, candidates):
        """The candidate input whose predicted outcomes split the hypotheses most evenly (None if nothing splits)."""
        with _ctx(self.state['substrate']):
            def out(p, x):
                try: return dump(execute(p, x, {}))
                except ERR: return '!err'
            def ent(x):
                c = {}
                for h in hypotheses: k = out(h, x); c[k] = c.get(k, 0) + 1
                n = len(hypotheses); return -sum(v / n * math.log(v / n) for v in c.values())
            best = max(candidates, key=ent, default=None)
            return best if best is not None and ent(best) > 0 else None

    def update(self, hypotheses, x, y):
        """Keep the hypotheses that predict observation y for input x."""
        with _ctx(self.state['substrate']):
            keep = []
            for h in hypotheses:
                try:
                    if dump(execute(h, x, {})) == dump(y): keep.append(h)
                except ERR: pass
            return keep
