"""P1 (architecture study, docs/ARCHITECTURE_FUTURE.md section 9): does a policy learned only from REI's own dreams
reduce the executions needed to find a program, compared with REI's exhaustive typed bottom-up enumeration?

Exploratory prototype on branch explore/architecture-study. Not a registered experiment; development material only
(generated tasks; no Rule et al. task, development or evaluation, is read).

Arms, all on the same operator set (REI base list/number operators plus substrate A2), all counted in executions
(one operator applied to all visible inputs = 1 execution):
  ENUM       REI's own search.Enumerator (typed bottom-up, observational equivalence, prune='semantic'), unchanged
             code from exnihilo/search.py, sized by candidates.
  BEAM-UNI   straight-line beam search, actions scored by operator frequencies in the dreams (no task conditioning).
  BEAM-POL   the same beam search, actions scored by a logistic policy over generic property signatures of the
             arguments against the target outputs (BUSTLE-style signatures, DreamCoder-style dreams).
Both beams double their width (8, 16, ..., 4096) until the execution budget is spent.
Solutions are verified by REI's trusted evaluator (cosmos.outputs) on 8 hidden inputs.

Judging sets: IN (fresh seeds, same generator as the dreams) and OOD (every task contains at least one
parent-child operator link withheld from all dreams).
"""
import argparse
import heapq
import json
import math
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from exnihilo import cosmos, search, pulsar, substrates, domains  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402

BASE = ['abs', 'add', 'subtract', 'length', 'reverse', 'sort', 'sum', 'unique', 'concat', 'intersect', 'delta']
A2 = sorted(substrates.A2)
OPSET = BASE + A2
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError)
UNDEF = object()
_KEEP = []


def install():
    """A2 into cosmos.OPS (domains.installed checks names), and the enumerator restricted to OPSET."""
    if 'd_head' not in cosmos.OPS:
        cm = domains.installed(substrates.A2); cm.__enter__(); _KEEP.append(cm)  # keep alive: GC would uninstall
    search.OPS = {k: cosmos.OPS[k] for k in OPSET}


def spec(op):
    ins, out, fn = cosmos.OPS[op][:3]
    return ins, out, fn


def kind(v): return 'number' if isinstance(v, (int, float)) and not isinstance(v, bool) else ('list' if isinstance(v, list) else 'other')


def apply(op, argvals):
    """Apply op example-wise; returns the list of outputs or None if undefined on any visible example."""
    fn = spec(op)[2]; out = []
    for xs in zip(*argvals):
        try:
            v = fn(*xs); cosmos.bounded(v)
        except ERR: return None
        if kind(v) == 'other' or (isinstance(v, list) and any(kind(e) != 'number' for e in v)): return None
        out.append(v)
    return out


def fits(ins, k): return ins == '*' or ins == k


# ---------------------------------------------------------------- task generator (tree-shaped straight-line programs)
def rand_inputs(rng, n):
    return [[rng.randint(0, 9) for _ in range(rng.randint(3, 8))] for _ in range(n)]


def gen_program(rng, xs, n_ops, banned=frozenset(), tries=200):
    """Random tree program with exactly n_ops operators over input X (X may be reused; other values used once).
    Returns (tree, values_in_order) or None. banned: set of (parent, child_root) links that may not occur."""
    for _ in range(tries):
        pool = []  # (tree, outputs) of unused values
        x_out = list(xs)
        ok = True
        for i in range(n_ops):
            op = rng.choice(OPSET); ins, out, _ = spec(op)
            args = []; used = []
            if op.startswith('d_k'): ins = ()  # constants ignore their argument: apply them to the input, never to a subtree
            for slot, need in enumerate(ins):
                cands = [j for j, (t, v) in enumerate(pool) if j not in used and fits(need, kind(v[0]))]
                if cands and (rng.random() < 0.8 or not fits(need, 'list')):
                    j = rng.choice(cands); used.append(j); args.append(pool[j])
                elif fits(need, 'list') and not (len(ins) >= 2 and slot == len(ins) - 1):
                    # never the bare input in the LAST slot of an n-ary operator: REI's search.Enumerator cannot build
                    # [op, ..., input] (its _gen splits levels with range(rest), so the last argument is always level >= 1);
                    # tasks stay inside what the baseline can express, so the comparison measures search, not that gap.
                    args.append((['input'], x_out))
                else: break
            if len(args) != len(ins): ok = False; break
            if op.startswith('d_k'): args = [(['input'], x_out)]
            if any((op, (t[0] if t != ['input'] else 'input')) in banned for t, _ in args): ok = False; break
            vals = apply(op, [v for _, v in args])
            if vals is None: ok = False; break
            pool = [p for j, p in enumerate(pool) if j not in used] + [([op] + [t for t, _ in args], vals)]
        if not ok or len(pool) != 1: continue
        tree, vals = pool[0]
        if ops_in(tree) != n_ops: continue
        if len({dump(v) for v in vals}) < 3 or vals == x_out: continue  # non-trivial
        return tree, vals
    return None


def ops_in(t): return 0 if t == ['input'] else 1 + sum(ops_in(c) for c in t[1:])


def links(t):
    if t == ['input']: return set()
    s = {(t[0], c[0] if c != ['input'] else 'input') for c in t[1:]}
    for c in t[1:]: s |= links(c)
    return s


def steps_of(tree):
    """Post-order list of subtrees (the straight-line program's steps)."""
    out = []
    def walk(t):
        if t == ['input']: return
        for c in t[1:]: walk(c)
        out.append(t)
    walk(tree); return out


def make_task(rng, n_ops, banned=frozenset(), need=frozenset()):
    for _ in range(400):
        xs = rand_inputs(rng, 16)
        g = gen_program(rng, xs[:8], n_ops, banned)
        if g is None: continue
        tree, vals = g
        if need and not (links(tree) & need): continue
        hidden = cosmos.outputs(tree, xs[8:])
        if any(h is cosmos.UNDEFINED or isinstance(h, dict) for h in hidden): continue
        return {'n_ops': n_ops, 'visible': xs[:8], 'target': vals, 'hidden_in': xs[8:], 'hidden_out': hidden,
                'reference': tree}
    return None


# ---------------------------------------------------------------- property signatures (generic, not op-specific)
def props(a, t):
    """Generic relations between one argument value a and the target t (one example)."""
    ka, kt = kind(a), kind(t); p = {'ka_' + ka: 1, 'eq': a == t}
    if ka == 'list' and kt == 'list':
        sa, st = set(a), set(t)
        p.update(len_eq=len(a) == len(t), len_lt=len(a) < len(t), len_gt=len(a) > len(t), set_eq=sa == st,
                 a_sub_t=sa <= st, t_sub_a=st <= sa, mset_eq=sorted(a) == sorted(t), a_pre_t=t[:len(a)] == a,
                 t_pre_a=a[:len(t)] == t, a_suf_t=len(a) <= len(t) and t[len(t) - len(a):] == a,
                 t_suf_a=len(t) <= len(a) and a[len(a) - len(t):] == t, rev_eq=a[::-1] == t, a_sorted=a == sorted(a),
                 t_sorted=t == sorted(t), a_empty=not a, overlap=bool(sa & st), a_max_lt_t_max=bool(a) and bool(t) and max(a) < max(t),
                 a_max_gt_t_max=bool(a) and bool(t) and max(a) > max(t), a_dup=len(sa) < len(a), t_dup=len(st) < len(t))
    elif ka == 'number' and kt == 'list':
        p.update(a_in_t=a in t, a_eq_lent=a == len(t), a_lt_lent=a < len(t), a_lt_min=bool(t) and a < min(t),
                 a_gt_max=bool(t) and a > max(t))
    elif ka == 'list' and kt == 'number':
        p.update(t_in_a=t in a, t_eq_lena=t == len(a), t_lt_lena=t < len(a), t_gt_max=bool(a) and t > max(a),
                 t_lt_min=bool(a) and t < min(a))
    elif ka == 'number' and kt == 'number':
        p.update(lt=a < t, gt=a > t, div=a != 0 and t % a == 0, mul=t != 0 and a % t == 0, close=abs(a - t) <= 2,
                 a_zero=a == 0, sign_eq=(a >= 0) == (t >= 0))
    return p


def signature(vals, target):
    """Aggregate per-example properties: all / some / none -> a frozenset of sparse feature names."""
    acc = {}
    for a, t in zip(vals, target):
        for k, v in props(a, t).items(): acc.setdefault(k, []).append(bool(v))
    feats = set()
    for k, bs in acc.items():
        feats.add(k + (':all' if all(bs) else (':none' if not any(bs) else ':some')))
    return frozenset(feats)


# ---------------------------------------------------------------- policy: logistic over (op, slot, property) features
class Policy:
    def __init__(self, mode='pol'):
        self.w = {}; self.mode = mode; self.prior = {}

    def feats(self, op, sigs, is_input, tkind, step):
        f = [(op, 'bias'), (op, 'tk', tkind), (op, 'step', min(step, 6))]
        if self.mode == 'pol':
            for slot, (sg, inp) in enumerate(zip(sigs, is_input)):
                f.append((op, slot, 'inp', inp))
                for s in sg: f.append((op, slot, s))
        return f

    def score(self, f):
        z = sum(self.w.get(k, 0.0) for k in f)
        return -math.log1p(math.exp(-z)) if z > -30 else z  # log sigmoid

    def fit(self, rows, epochs=4, lr=0.1, l2=1e-5, seed=0):
        rng = random.Random(seed); rows = list(rows)
        for e in range(epochs):
            rng.shuffle(rows); eta = lr / (1 + e)
            for f, y in rows:
                z = sum(self.w.get(k, 0.0) for k in f); p = 1 / (1 + math.exp(-max(-30, min(30, z))))
                g = (y - p) * eta
                for k in f: self.w[k] = self.w.get(k, 0.0) * (1 - l2) + g


def actions(values, step_limit_ops=OPSET):
    """All typed actions over the state's values: (op, arg indices)."""
    for op in step_limit_ops:
        ins = spec(op)[0]
        cand = [[i for i, v in enumerate(values) if fits(need, kind(v[0]))] for need in ins]
        if any(not c for c in cand): continue
        def rec(slot, chosen):
            if slot == len(ins): yield (op, tuple(chosen)); return
            for i in cand[slot]: yield from rec(slot + 1, chosen + [i])
        yield from rec(0, [])


def dream_rows(rng, n_dreams, banned, neg=24, distract=2):
    """Training rows from the system's own dreams: random programs run on random inputs (hindsight relabelling).
    Positive: an action that computes a not-yet-computed subtree value of the dream's program."""
    rows = []; counts = {}
    for _ in range(n_dreams):
        n_ops = rng.randint(1, 6)
        xs = rand_inputs(rng, 8)
        g = gen_program(rng, xs, n_ops, banned)
        if g is None: continue
        tree, target = g
        tk = kind(target[0]); steps = steps_of(tree)
        sub_vals = {dump(cosmos.outputs(s, xs)) for s in steps}
        values = [list(xs)]
        for _ in range(distract):  # distractors, as in a search state
            op, args = rng.choice(list(actions(values)))
            v = apply(op, [values[i] for i in args])
            if v is not None and dump(v) not in sub_vals: values.append(v)
        for si, s in enumerate(steps):
            counts[s[0]] = counts.get(s[0], 0) + 1
            sigs = [signature(v, target) for v in values]
            acts = list(actions(values)); rng.shuffle(acts); pos = 0; nneg = 0
            for op, args in acts:
                v = apply(op, [values[i] for i in args])
                if v is None: continue
                y = 1 if dump(v) in sub_vals and v not in values else 0
                if y == 0 and nneg >= neg: continue
                if y == 1 and pos >= 4: continue
                f = Policy('pol').feats(op, [sigs[i] for i in args], [i == 0 for i in args], tk, len(values))
                rows.append((f, y)); pos += y; nneg += 1 - y
            v = cosmos.outputs(s, xs)
            values.append(v)
    return rows, counts


# ---------------------------------------------------------------- beam search over straight-line programs
class Budget(Exception): pass


def beam_search(task, policy, budget, widths=(8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096), max_steps=8):
    xs, target = task['visible'], task['target']; tk = kind(target[0]); used = 0; tkey = dump(target)
    cache = {}
    def sig(v):
        k = dump(v)
        if k not in cache: cache[k] = signature(v, target)
        return cache[k]
    try:
        for W in widths:
            beam = [(0.0, (list(xs),), ())]  # (cost, values, program steps)
            seen = set()
            for depth in range(max_steps):
                cands = []
                for cost, values, prog in beam:
                    sigs = [sig(v) for v in values]
                    for op, args in actions(values):
                        f = policy.feats(op, [sigs[i] for i in args], [i == 0 for i in args], tk, len(values))
                        c = cost - (policy.score(f) if policy.mode == 'pol' else policy.prior.get(op, -10.0))
                        cands.append((c, op, args, values, prog))
                best = heapq.nsmallest(W, cands, key=lambda c: c[0])
                nxt = []
                for c, op, args, values, prog in best:
                    if used >= budget: raise Budget()
                    used += 1
                    v = apply(op, [values[i] for i in args])
                    if v is None or v in values: continue
                    p2 = prog + ((op, args),)
                    if dump(v) == tkey:
                        tree = to_tree(p2, len(p2))
                        ok = cosmos.outputs(tree, task['hidden_in']) == task['hidden_out']
                        return {'found': True, 'hidden_valid': ok, 'executions': used, 'program': tree, 'width': W}
                    key = frozenset(dump(u) for u in values[1:]) | {dump(v)}
                    if key in seen: continue
                    seen.add(key); nxt.append((c, values + (v,), p2))
                beam = nxt
                if not beam: break
    except Budget:
        pass
    return {'found': False, 'hidden_valid': False, 'executions': used}


def to_tree(prog, n):
    """Straight-line program -> REI tree (value i>0 is the result of step i-1)."""
    def val(i): return ['input'] if i == 0 else node(i - 1)
    def node(j):
        op, args = prog[j]; return [op] + [val(a) for a in args]
    return node(n - 1)


# ---------------------------------------------------------------- REI's enumerator, unchanged, stopped by count
class Found(Exception): pass


class CountedEnum(search.Enumerator):
    def _observe(self, r, q, lvl, key):
        if key == self.tkey: self.hit = q; raise Found()
        if self.n >= self.cap: raise Budget()


def enum_search(task, budget):
    e = CountedEnum({'t': {'train': task['visible']}}, prune='semantic')
    e.tkey = dump(task['target']); e.cap = budget; e.hit = None
    try: e.run(1e9, max_level=20)
    except Found:
        ok = cosmos.outputs(e.hit, task['hidden_in']) == task['hidden_out']
        return {'found': True, 'hidden_valid': ok, 'executions': e.n, 'program': e.hit}
    except Budget: pass
    return {'found': False, 'hidden_valid': False, 'executions': e.n}


# ---------------------------------------------------------------- driver
_G = {}


def init(policy_w, prior):
    install(); pulsar.profile(pulsar.dev_default()); _G['w'] = policy_w; _G['prior'] = prior


def worker(job):
    arm, task, budget = job; policy_w, prior = _G['w'], _G['prior']
    t0 = time.process_time()
    if arm == 'ENUM': r = enum_search(task, budget)
    else:
        pol = Policy('pol' if arm == 'BEAM-POL' else 'uni'); pol.w = policy_w; pol.prior = prior
        r = beam_search(task, pol, budget)
    if r.get('program'): r['found_ops'] = ops_in(r['program'])
    r['cpu'] = time.process_time() - t0; r['arm'] = arm; r['id'] = task['id']; r['set'] = task['set']; r['n_ops'] = task['n_ops']
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dreams', type=int, default=3000)
    ap.add_argument('--per-depth', type=int, default=12)
    ap.add_argument('--depths', default='2,3,4,5,6,7')
    ap.add_argument('--budget', type=int, default=200000)
    ap.add_argument('--workers', type=int, default=5)
    ap.add_argument('--out', default=str(ROOT / 'results' / 'arch-p1-2026-12-06'))
    ap.add_argument('--arms', default='ENUM,BEAM-UNI,BEAM-POL')
    a = ap.parse_args()
    install(); pulsar.profile(pulsar.dev_default())
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(9101)
    # withheld links: 8 parent-child pairs drawn from links the generator produces often
    freq = {}
    for _ in range(600):
        g = make_task(rng, rng.randint(2, 5))
        if g: [freq.__setitem__(l, freq.get(l, 0) + 1) for l in links(g['reference'])]
    common = sorted((l for l, c in freq.items() if c >= 5 and l[1] != 'input'), key=lambda l: (-freq[l], l))
    banned = frozenset(random.Random(9102).sample(common[:60], 8))
    t0 = time.process_time()
    rows, counts = dream_rows(random.Random(9103), a.dreams, banned)
    t_dream = time.process_time() - t0
    pol = Policy('pol'); t1 = time.process_time(); pol.fit(rows); t_fit = time.process_time() - t1
    tot = sum(counts.values()); prior = {op: math.log(counts.get(op, 0) + 1) - math.log(tot + len(OPSET)) for op in OPSET}
    tasks = []
    for d in map(int, a.depths.split(',')):
        r_in = random.Random(9200 + d); r_ood = random.Random(9300 + d)
        for i in range(a.per_depth):
            t = make_task(r_in, d)
            if t: t.update(id=f'in-{d}-{i}', set='IN'); tasks.append(t)
            t = make_task(r_ood, d, need=banned)
            if t: t.update(id=f'ood-{d}-{i}', set='OOD'); tasks.append(t)
    meta = {'stamp': pulsar.stamp(seed=9101, budget=a.budget), 'opset': OPSET, 'banned_links': sorted(map(list, banned)),
            'dreams': a.dreams, 'rows': len(rows), 'positives': sum(y for _, y in rows), 'weights': len(pol.w),
            'cpu_dream_s': round(t_dream, 1), 'cpu_fit_s': round(t_fit, 1), 'tasks': len(tasks)}
    print(json.dumps(meta)[:600], flush=True)
    (out / 'meta.json').write_text(json.dumps(meta, indent=1))
    (out / 'tasks.json').write_text(json.dumps(tasks))
    (out / 'policy.json').write_text(json.dumps({'w': [[list(k), v] for k, v in pol.w.items()], 'prior': prior}))
    jobs = [(arm, t, a.budget) for t in tasks for arm in a.arms.split(',')]
    random.Random(9104).shuffle(jobs)
    res = []
    with ProcessPoolExecutor(a.workers, initializer=init, initargs=(pol.w, prior)) as ex:
        for r in ex.map(worker, jobs, chunksize=1):
            res.append(r)
            if len(res) % 20 == 0: print(len(res), '/', len(jobs), flush=True)
    (out / 'results.jsonl').write_text('\n'.join(json.dumps(r) for r in res))
    summarize(res, out, a.budget)


def summarize(res, out, budget):
    lines = []
    for b in (1000, 10000, 100000, budget):
        lines.append(f'## hidden-valid solves at <= {b} executions')
        for st in ('IN', 'OOD'):
            row = []
            for arm in ('ENUM', 'BEAM-UNI', 'BEAM-POL'):
                rs = [r for r in res if r['arm'] == arm and r['set'] == st]
                if not rs: continue
                by = {}
                for r in rs:
                    by.setdefault(r['n_ops'], [0, 0]); by[r['n_ops']][1] += 1
                    if r['hidden_valid'] and r['executions'] <= b: by[r['n_ops']][0] += 1
                tot = sum(v[0] for v in by.values()); n = sum(v[1] for v in by.values())
                row.append(f"{arm} {tot}/{n} [" + ' '.join(f"d{d}:{v[0]}/{v[1]}" for d, v in sorted(by.items())) + ']')
            lines.append(f'- {st}: ' + '; '.join(row))
    for arm in ('ENUM', 'BEAM-UNI', 'BEAM-POL'):
        rs = [r for r in res if r['arm'] == arm]
        if rs:
            cpu = sum(r['cpu'] for r in rs); ex = sum(r['executions'] for r in rs)
            vis = sum(r['found'] and not r['hidden_valid'] for r in rs)
            lines.append(f'- {arm}: CPU {cpu:.0f} s, executions {ex}, CPU per 1k executions {1000 * cpu / max(1, ex):.3f} s, visible-only fits {vis}')
    txt = '\n'.join(lines); print(txt); (out / 'summary.md').write_text(txt + '\n')


if __name__ == '__main__':
    main()
