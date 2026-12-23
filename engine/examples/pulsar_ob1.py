"""PULSAR on OB1: compiled mechanisms and compositional evaluation for the guided engine (2026-12-02, development).

The OB1 dev run (results/ob1-dev-2026-12-02.json) spent about 14.6 % of search wall time evaluating learned mechanisms
(pred_seconds about 300 of about 2,050 s per arm): every candidate gets ALL ten ob1_diag.feats features, each
re-serializing every output element and rebuilding the target's element sets, although E's rules read only op, level,
kind, const and len_ratio. This module (a copy-free extension: examples/ob1_*.py are imported, never modified):

  compiled mechanisms   a rule set (conjunctions of atoms) becomes a closure that computes ONLY the features its atoms
                        read, lazily, from precomputed task constants (target element sets, input serializations) and
                        from the candidate's per-input serializations that M1 already produced. Same booleans as
                        ob1_run.hooks (checked on every call in --verify mode and by tests/test_pulsar_ob1.py).
  FastGuided            ob1_engine.Guided with PULSAR M1/M3/M3b (outputs from cached child outputs). Deferred and
                        released candidates keep their cache entries, so release and catch-up stay exact.

Rules come from the OB1 dev run's stored mechanisms (E and D+ rules, lmax) so no re-mining is needed; B2 needs only
lmax. Arms: plain, E, D+, B2, each as  ref (Guided + ob1_run.hooks)  vs  fast (FastGuided + compiled hooks).

Measures (Astra): (1) fixed-objective: executed candidates and seconds to the first solution at a fixed candidate
budget (decisions must be identical, so the fingerprint must match); (2) fixed-compute: valid solves at equal wall
seconds; (3) mechanism economics: mechanism seconds per candidate, and the ratio
    avoided execution cost / mechanism cost  =  pre_deferred x (search seconds per executed candidate) / pred_seconds
(pre-execution deferrals are candidates never executed before release; post deferrals avoid unknown descendants and
are reported separately).

  python examples/pulsar_ob1.py run OUT.jsonl --tier smoke|dev|confirm [--workers 8] [--arms ...] [--resume]
  python examples/pulsar_ob1.py summary OUT.jsonl
Tiers: smoke = 1 family x 4 tasks (about 1 min); dev = 3 families x 8 tasks (minutes); confirm = 10 families x 24.
"""
import json
import operator
import os
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo.cosmos import dump, digest, kind, IDENT, outputs  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import ob1_diag as O  # noqa: E402
import ob1_engine as G  # noqa: E402
import ob1_run as R  # noqa: E402
import pulsar_bench  # noqa: E402
from exnihilo import search  # noqa: E402

MECH_FILE = ROOT / 'results' / 'ob1-dev-2026-12-02.json'
TIERS = {'smoke': {'families': [14], 'tasks': 4, 'cands': 3000, 'seconds': 3.0},
         'dev': {'families': [14, 15, 16], 'tasks': 8, 'cands': 9000, 'seconds': 10.0},
         'confirm': {'families': list(range(14, 24)), 'tasks': 24, 'cands': 9000, 'seconds': 10.0}}
CMP = {'==': operator.eq, '<=': operator.le, '>=': operator.ge}


# ------------------------------------------------------------------------------------------------ compiled features
class TaskConst:
    """Per-task constants that ob1_diag.feats recomputes on every call."""
    def __init__(self, xs, ys):
        self.xs = xs; self.ys = ys; self.kt = kind(ys[0]); self.xd = [dump(x) for x in xs]
        self.ylist = [isinstance(y, list) for y in ys]
        self.ylen = [len(y) if isinstance(y, list) else 0 for y in ys]
        self.yset = [{dump(v) for v in y} if isinstance(y, list) else None for y in ys]
        self.yd = [dump(y) for y in ys]


def _edump(o):
    """{dump(v) for v in o} with the M3 shortcut for exact ints (repr == json for type int)."""
    if all(type(v) is int for v in o): return set(map(repr, o))
    return {dump(v) for v in o}


class Feats:
    """Lazy ob1_diag.feats: each feature is computed on first access with exactly the reference arithmetic."""
    __slots__ = ('q', 'out', 'od', 'lvl', 'c', 'v')

    def __init__(self, q, out, od, lvl, c):
        self.q = q; self.out = out; self.od = od; self.lvl = lvl; self.c = c; self.v = {}

    def __getitem__(self, k):
        v = self.v
        if k in v: return v[k]
        out = self.out; c = self.c
        if k == 'op': v[k] = self.q[0]
        elif k == 'level': v[k] = self.lvl
        elif k == 'kind':
            ko = kind(out[0]) if out else 'other'; v[k] = ko if ko in O.KINDS else 'other'
        elif k == 'same_kind': v[k] = float(self['kind'] == c.kt)
        elif k == 'const': v[k] = float(len(set(self._od())) == 1)
        elif k == 'is_input': v[k] = float(all(a == b for a, b in zip(self._od(), c.xd)))
        elif k == 'len_ratio': self._len_ratio()
        elif k in ('elems_in_target', 'target_covered'): self._overlap()
        else: raise KeyError(k)
        return v[k]

    def _od(self):
        if self.od is None: self.od = [dump(o) for o in self.out]
        return self.od

    def _len_ratio(self):
        """len_ratio alone, without the element sets (same branch structure and summation order as feats)."""
        c = self.c; lr = 0.0; n = 0
        for i, (o, y) in enumerate(zip(self.out, c.ys)):
            n += 1
            if isinstance(o, list) and c.ylist[i]: lr += (len(o) + 1) / (c.ylen[i] + 1)
            elif c.ylist[i]: lr += 1 / (c.ylen[i] + 1)
            else: lr += 1.0
        self.v['len_ratio'] = lr / n

    def _overlap(self):
        """Same loop and accumulation order as ob1_diag.feats (identical floats)."""
        c = self.c; lr = el_in = tg_in = 0.0; n = 0; od = None
        for i, (o, y) in enumerate(zip(self.out, c.ys)):
            if isinstance(o, list) and c.ylist[i]:
                n += 1; lr += (len(o) + 1) / (c.ylen[i] + 1); so = _edump(o); sy = c.yset[i]
                el_in += len(so & sy) / max(1, len(so)); tg_in += len(so & sy) / max(1, len(sy))
            elif c.ylist[i]:
                od = od or self._od(); n += 1; el_in += float(od[i] in c.yset[i]); tg_in += 0.0; lr += 1 / (c.ylen[i] + 1)
            else:
                od = od or self._od(); n += 1; el_in += float(od[i] == c.yd[i]); tg_in += float(od[i] == c.yd[i]); lr += 1.0
        self.v.update({'len_ratio': lr / n, 'elems_in_target': el_in / n, 'target_covered': tg_in / n})

    def full(self):
        return {k: self[k] for k in ('op', 'kind', 'level', 'same_kind', 'const', 'is_input', 'len_ratio', 'elems_in_target', 'target_covered')}


def compile_rules(rules):
    """Disjunction of conjunctions of atoms -> closure over a Feats view; atoms are validated bounded data."""
    comp = []
    for r in rules:
        conj = []
        for k, op, x in r:
            if op not in CMP or not isinstance(k, str): raise ValueError('atom')
            conj.append((k, CMP[op], x))
        comp.append(tuple(conj))
    comp = tuple(comp)

    def pred(f):
        for conj in comp:
            for k, cmp, x in conj:
                if not cmp(f[k], x): break
            else: return True
        return False
    return pred


def fast_hooks(name, M, c, reach, lmax):
    """Compiled counterparts of ob1_run.hooks (same pre/post decisions). featfn returns a lazy Feats view."""
    featfn = lambda q, out, lvl, od=None: Feats(q, out, od, lvl, c)
    if name in ('D+', 'E'):
        pre, post = R.split_rules(M[name]['rules'])
        pre_ops = [(frozenset(a[2] for a in r if a[0] == 'op'), [(a[1], a[2]) for a in r if a[0] == 'level']) for r in pre]

        def prefn(q, lvl):
            for ops, lv in pre_ops:
                if all(q[0] == o for o in ops) and all(CMP[op](lvl, x) for op, x in lv): return True
            return False
        return (prefn if pre else None), (compile_rules(post) if post else None), featfn
    if name == 'B2':
        kt = c.kt
        return None, (lambda f: f['level'] <= lmax and O.useless(None, 'T', f, kt, lmax, reach)), featfn
    return None, None, featfn


# ------------------------------------------------------------------------------------------------ engine with M1
class FastGuided(G.Guided):
    """ob1_engine.Guided whose candidate execution uses PULSAR M1 (outputs from children's cached outputs) and passes
    the per-input serializations to the feature view. Decisions are unchanged (fingerprint-checked)."""

    def _cache_init(self):
        self._inp = {r: pulsar.Inputs(w['train']) for r, w in self.worlds.items()}
        self._vc = {r: {id(IDENT): pulsar.seed_cache(w['train'])} for r, w in self.worlds.items()}
        self._dv = {}  # behaviour key -> cache entry of the deferred representative

    def _run_eval(self, r, q):
        out, dumps, vals, visits = pulsar.evaluate_dumps(q, self._inp[r], self._vc[r])
        return out, '[' + ','.join(dumps) + ']', (vals, visits), dumps

    def _exec(self, r, q, k, lvl, guided):
        out, key, ent, dumps = self._run_eval(r, q); self.n += 1; self.n_exec += 1
        if key == self.ykey: self.found = q; raise G.Found(q)
        if key in self.seen[r]: self._relocate(r, q, k, lvl, key, ent); return
        if guided and self.post is not None:
            t = time.perf_counter()
            bad = self.post(self.featfn(q, out, lvl, dumps)); self.pred_seconds += time.perf_counter() - t
            if bad:
                self.n_post += 1
                old = self.deferred.get(key)
                if old is None or lvl < old[3]: self.deferred[key] = (r, q, k, lvl, out); self._dv[key] = ent
                return
        self._admit(r, q, k, lvl, key, out, ent)

    def _relocate(self, r, q, k, lvl, key, ent=None):
        if lvl < self.level_of[r].get(key, lvl):
            self.level_of[r][key] = lvl; self.levels[r].setdefault(lvl, []).append((q, k))
            self._vc[r][id(q)] = (q,) + (ent if ent is not None else self._dv.get(key) or self._entry(r, q))
            if self.catchup: self.fresh.add(id(q))

    def _admit(self, r, q, k, lvl, key, out, ent=None):
        self._vc[r][id(q)] = (q,) + (ent if ent is not None else self._dv.pop(key, None) or self._entry(r, q))
        self.seen[r].add(key); self.level_of.setdefault(r, {})[key] = lvl; self.levels[r].setdefault(lvl, []).append((q, k))
        if self.catchup: self.fresh.add(id(q))
        ok = not any(isinstance(x, dict) and x.get('__undefined__') for x in out)
        self.trials.append({'trial': self.n, 'world': r, 'program': q, 'ok': ok, 'novel': ok, 'signature': pulsar.sha(key), 'work': {'units': 1}})

    def _entry(self, r, q):
        _, _, vals, visits = pulsar.evaluate(q, self._inp[r], self._vc[r]); return (vals, visits)

    def _exec_release(self, r, q, k, lvl):
        out, key, ent, _ = self._run_eval(r, q); self.n += 1; self.n_exec += 1
        if key == self.ykey: self.found = q; raise G.Found(q)
        if key not in self.seen[r]: self._admit(r, q, k, lvl, key, out, ent)
        else: self._relocate(r, q, k, lvl, key, ent)


def make_engine(fast, xs, ys):
    e = (FastGuided if fast else G.Guided)({'t': {'train': xs, 'probe': xs}})
    if fast: e._cache_init()
    e.ykey = dump(ys)
    return e


# ------------------------------------------------------------------------------------------------ jobs
def load_mechanisms():
    m = json.loads(MECH_FILE.read_text(encoding='utf-8'))['mechanisms']
    return {'E': m['E'], 'D+': m['D+'], 'lmax': m['lmax']}


def tasks_for(tier):
    T = TIERS[tier]; out = []
    for sd in T['families']:
        _, _, rel, unr = ca2_diag.generate(sd, 8, 12)
        pick = (rel + unr) if T['tasks'] >= len(rel + unr) else rel[:T['tasks'] // 2] + unr[:T['tasks'] - T['tasks'] // 2]
        out += [dict(t, id=f's{sd}:{t["id"]}', family=sd) for t in pick]
    return out


def job(a):
    """One (arm, engine, task, budget). engine: ref = Guided + ob1_run.hooks; fast = FastGuided + compiled hooks."""
    arm, engine, task, budget, M, verify = a
    pulsar.configure(['child_outputs', 'fast_dump', 'scalar_bounds'] if engine == 'fast' else [])
    with installed(A3), higher_installed(HIGHER_OPS):
        if not search._POOLS: pulsar_bench.deterministic_pools()  # count-built pool (the wall-clock pool varies with load)
        xs, ys = O._xy(task); reach = O.type_reach(); name = arm.split(':')[0]
        mode = 'plain' if name == 'plain' else ('hard' if arm.endswith(':hard') or name == 'B2' else 'guide')
        if engine == 'fast':
            c = TaskConst(xs, ys); pre, post, featfn = fast_hooks(name, M, c, reach, M['lmax'])
            if verify:  # every decision is checked against the reference predicate (slow; equivalence evidence)
                rpre, rpost, rfeat = R.hooks(name, M, xs, ys, reach, M['lmax'])
                pre, post = _checked(pre, rpre, 'pre'), _checked_post(post, rpost, rfeat)
        else:
            pre, post, featfn = R.hooks(name, M, xs, ys, reach, M['lmax'])
        e = make_engine(engine == 'fast', xs, ys); e.aim(ys, mode, pre=pre, post=post, featfn=featfn, share=0.5)
        res = e.go(seconds=budget[1]) if budget[0] == 'wall' else e.go(cands=budget[1])
        wall = res['wall']; cpu = res['cpu']  # measured by the engine itself, after the (per-process) pool install
        prog = res.pop('found'); ok = prog is not None and ca2_diag.fits(prog, task['hidden'])  # hidden check: never cached
        fp = digest([dump(prog), res['executed'], res['pre_deferred'], res['post_deferred'], res['released_at'], res['kept_behaviours'],
                     [t['signature'] for t in e.trials]]) if budget[0] == 'cands' else None
    return dict(res, arm=arm, engine=engine, task=task['id'], family=task['family'], budget=budget[0], solved=prog is not None,
                valid=ok, wall=wall, cpu=cpu, fingerprint=fp)


def _checked(fast, ref, tag):
    if fast is None: return None
    def f(q, lvl):
        a = fast(q, lvl); b = ref(q, lvl)
        if a != b: raise AssertionError(f'{tag} mismatch {q} {lvl}')
        return a
    return f


def _checked_post(fast, ref, rfeat):
    if fast is None: return None
    def f(view):
        a = fast(view); b = ref(rfeat(view.q, view.out, view.lvl))
        if a != b: raise AssertionError(f'post mismatch {view.q}')
        if view.full() != rfeat(view.q, view.out, view.lvl): raise AssertionError('feature mismatch')
        return a
    return f


# ------------------------------------------------------------------------------------------------ runner
def run(out, tier, arms, workers, resume, verify, seed=2027):
    """Checkpointed: every finished job is appended to OUT (jsonl) at once; --resume skips jobs already there."""
    T = TIERS[tier]; M = load_mechanisms(); tasks = tasks_for(tier)
    jobs = [(a, eng, t, b, M, verify) for a in arms for eng in ('ref', 'fast') for t in tasks
            for b in (('cands', T['cands']), ('wall', T['seconds']))]
    random.Random(seed).shuffle(jobs)
    done = set()
    if resume and Path(out).exists():
        for line in Path(out).read_text(encoding='utf-8').splitlines():
            r = json.loads(line); done.add((r['arm'], r['engine'], r['task'], r['budget']))
    todo = [j for j in jobs if (j[0], j[1], j[2]['id'], j[3][0]) not in done]
    print(json.dumps({'tier': tier, 'jobs': len(jobs), 'already_done': len(jobs) - len(todo), 'workers': workers}), flush=True)
    t0 = time.perf_counter(); n = 0
    with open(out, 'a', encoding='utf-8') as fh, Pool(workers) as p:
        for r in p.imap_unordered(job, todo, chunksize=1):
            fh.write(json.dumps(r, default=str) + '\n'); fh.flush(); n += 1
            if n % max(1, len(todo) // 20) == 0 or n == len(todo):  # live progress with an ETA
                el = time.perf_counter() - t0
                print(f'[{n}/{len(todo)}] {el:.0f}s elapsed, ~{el / n * (len(todo) - n):.0f}s left', flush=True)
    summary(out)


def summary(out):
    rows = [json.loads(l) for l in Path(out).read_text(encoding='utf-8').splitlines()]
    arms = sorted({r['arm'] for r in rows}); res = {}
    for a in arms:
        for eng in ('ref', 'fast'):
            C = [r for r in rows if r['arm'] == a and r['engine'] == eng and r['budget'] == 'cands']
            W = [r for r in rows if r['arm'] == a and r['engine'] == eng and r['budget'] == 'wall']
            if not C: continue
            ex = sum(r['executed'] for r in C); wall = sum(r['wall'] for r in C); pred = sum(r['pred_seconds'] for r in C)
            search = wall - pred; per_exec = search / max(1, ex)
            res[f'{a}:{eng}'] = {
                'tasks': len(C), 'cands_wall': round(wall, 1), 'cands_cpu': round(sum(r['cpu'] for r in C), 1),
                'pred_seconds': round(pred, 2), 'pred_share': round(pred / max(wall, 1e-9), 3),
                'pred_us_per_cand': round(1e6 * pred / max(1, ex + sum(r['pre_deferred'] for r in C)), 1),
                'executed': ex, 'pre_deferred': sum(r['pre_deferred'] for r in C), 'post_deferred': sum(r['post_deferred'] for r in C),
                'avoided_exec_over_mech_cost': round(sum(r['pre_deferred'] for r in C) * per_exec / pred, 2) if pred else None,
                'solved_cands': sum(r['solved'] for r in C), 'valid_cands': sum(r['valid'] for r in C),
                'valid_wall': sum(r['valid'] for r in W), 'wall_tasks': len(W)}
    fp = {}
    for r in rows:
        if r['budget'] == 'cands': fp.setdefault((r['arm'], r['task']), {})[r['engine']] = r['fingerprint']
    res['identical_decisions'] = {'pairs': sum(1 for v in fp.values() if len(v) == 2),
                                  'mismatches': [list(k) for k, v in fp.items() if len(v) == 2 and v['ref'] != v['fast']]}
    print(json.dumps(res, indent=1)); return res


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    if argv[1] == 'summary': return summary(argv[2])
    run(argv[2], opt('--tier', 'smoke'), opt('--arms', 'plain,E,D+,B2').split(','), int(opt('--workers', 4)),
        '--resume' in argv, '--verify' in argv)


if __name__ == '__main__':
    main(sys.argv)
