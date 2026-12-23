"""PROP-1A differential parity diagnostic (Astra, 2026-12-02): deployment quality vs witness quality.

Question: can the generic backward engine exploit KNOWN-GOOD witnesses as well as PROP-0's hand-written engine? If not,
the negative PROP-1A runs measure deployment, not acquisition.

Per task (dev families CA2 seeds 1-3, 240 tasks): ONE deterministic forward run (accelerated FastGuided, a fixed
candidate budget, not wall time), ONE behaviour table; every arm runs its backward search on that same table with the
same deterministic operation budget (op = one goal expansion, one witness application to a value vector, or one
table lookup). Wall time is recorded but does not decide.

Engines
  HAND  PROP-0's hand-written engine (a counted copy of prop0_bidir.Backward; the copy is checked against the original)
  GEN0  the generic engine exactly as in the PROP-1A v1/v2 runs (counted copy of prop1_witness.GenericBackward)
  GEN1  generic engine, corrected:
          * witnesses indexed by typed signature (op, input kinds, output kind); only witnesses whose output kind
            matches the goal kind are tried
          * every proposal is checked locally: the operator, applied to the proposed sub-goal values, must rebuild
            the goal on every example; failures are rejected (reason counted) and the search CONTINUES
          * one-sided witnesses that scan the same pool are fused into one traversal
        No witness-specific guard is hand-coded: the local reconstruction check is the generic applicability contract.
Witness sets
  Wh   PROP-0's 8 hand-written witnesses expressed in the generic witness format (Python callables)
  Wcc  Cosmos's acquired witnesses restricted to the slots the hand set also covers (same op, form, argument)
  Wcf  all of Cosmos's acquired certified witnesses (v2 archive)
Arms: HAND, GEN0-Wh, GEN0-Wcc, GEN0-Wcf, GEN1-Wh, GEN1-Wcc, GEN1-Wcf.

  python examples/prop1_parity.py run OUT_DIR [--cands 40000] [--ops 400000] [--workers 18] [--witnesses DIR]
  python examples/prop1_parity.py summary OUT_DIR
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import cosmos, pulsar  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import prop0_bidir as P0  # noqa: E402
import prop1_witness as P1  # noqa: E402
import pulsar_ob1 as PO  # noqa: E402

ERR = P1.ERR
is_num = P0.is_num
WALL_SAFETY = 60.0


class Budget(Exception):
    pass


def kind(Y):
    if all(isinstance(y, list) for y in Y): return 'list'
    if all(is_num(y) for y in Y): return 'number'
    return None


# ------------------------------------------------------------------------------------------------ counted engines
class Counted:
    def __init__(self, tab, nums, lists, ops):
        self.tab, self.nums, self.lists = tab, nums, lists; self.ops_budget = ops; self.ops = 0
        self.goals = 0; self.scans = 0; self.applications = 0; self.rejected = {}; self.invalid_returns = 0
        self.t_end = time.perf_counter() + WALL_SAFETY

    def tick(self, n=1):
        self.ops += n
        if self.ops > self.ops_budget or time.perf_counter() > self.t_end: raise Budget()

    def look(self, Y):
        self.tick()
        try: return self.tab.get(dump(Y))
        except Exception: return None

    def reject(self, why): self.rejected[why] = self.rejected.get(why, 0) + 1

    def run(self, Y, d):
        try: return self.solve(Y, d), 'returned'
        except Budget: return None, 'budget'


class HandCounted(Counted):
    """prop0_bidir.Backward.solve with counters (logic unchanged)."""
    def solve(self, Y, d):
        self.goals += 1; self.tick()
        hit = self.look(Y)
        if hit is not None: return hit
        if d == 0: return None
        if all(isinstance(y, list) for y in Y):
            self.tick(); s = self.solve([y[::-1] for y in Y], d - 1)
            if s is not None: return ['reverse', s]
            if all(len(y) > 0 for y in Y):
                self.tick(); h = self.solve([y[0] for y in Y], d - 1)
                if h is not None:
                    self.tick(); t = self.solve([y[1:] for y in Y], d - 1)
                    if t is not None: return ['d_cons', h, t]
                self.tick(); t = self.solve([y[:-1] for y in Y], d - 1)
                if t is not None:
                    self.tick(); h = self.solve([y[-1] for y in Y], d - 1)
                    if h is not None: return ['d_snoc', t, h]
            if all(len(y) == 2 for y in Y):
                self.tick(); a = self.solve([y[0] for y in Y], d - 1)
                if a is not None:
                    self.tick(); b = self.solve([y[1] for y in Y], d - 1)
                    if b is not None: return ['pair', a, b]
            self.scans += 1
            for A, qa in self.lists:
                self.tick()
                if all(len(a) <= len(y) and y[:len(a)] == a for a, y in zip(A, Y)):
                    qb = self.look([y[len(a):] for a, y in zip(A, Y)])
                    if qb is not None: return ['concat', qa, qb]
        elif all(is_num(y) for y in Y):
            self.scans += 1
            for A, qa in self.nums:
                self.tick(); qb = self.look([y - a for a, y in zip(A, Y)])
                if qb is not None: return ['add', qa, qb]
                self.tick(); qb = self.look([a - y for a, y in zip(A, Y)])
                if qb is not None: return ['subtract', qa, qb]
                if all(type(a) is int and a != 0 and type(y) is int and y % a == 0 for a, y in zip(A, Y)):
                    self.tick(); qb = self.look([y // a for a, y in zip(A, Y)])
                    if qb is not None: return ['d_mul', qa, qb]
        return None


def rebuilds(op, argvecs, Y):
    try: return all(dump(P1.call(op, list(args))) == dump(y) for args, y in zip(zip(*argvecs), Y))
    except ERR: return False


def ex(prog, z):
    try: return prog(z) if callable(prog) else execute(prog, z, {})
    except ERR: return None


class Gen0Counted(Counted):
    """prop1_witness.GenericBackward.solve with counters (logic unchanged); invalid_returns counts returned
    reconstructions whose operator does not rebuild the goal (diagnostic only; behaviour unchanged)."""
    def __init__(self, tab, nums, lists, ops, W):
        super().__init__(tab, nums, lists, ops); self.W = W

    def solve(self, Y, d):
        self.goals += 1; self.tick()
        hit = self.look(Y)
        if hit is not None: return hit
        if d == 0: return None
        for w in self.W['inverse']:
            self.tick(); self.applications += 1; X = [ex(w['program'], y) for y in Y]
            if any(x is None or isinstance(x, dict) for x in X): continue
            s = self.solve(X, d - 1)
            if s is not None:
                self.invalid_returns += not rebuilds(w['op'], [X], Y); return [w['op'], s]
        for op, (w0, w1) in self.W['decompose'].items():
            self.tick(2); self.applications += 2
            A = [ex(w0, y) for y in Y]; B = [ex(w1, y) for y in Y]
            if any(v is None or isinstance(v, dict) for v in A + B): continue
            a = self.solve(A, d - 1)
            if a is not None:
                b = self.solve(B, d - 1)
                if b is not None:
                    self.invalid_returns += not rebuilds(op, [A, B], Y); return [op, a, b]
        for w in self.W['one-sided']:
            j = w['arg']; pool = self.nums if w['ins'][1 - j] == 'number' else self.lists
            self.scans += 1
            for A, qa in pool:
                self.tick(); self.applications += 1
                Bv = [ex(w['program'], [y, a]) for y, a in zip(Y, A)]
                if any(v is None or isinstance(v, dict) for v in Bv): continue
                qb = self.look(Bv)
                if qb is not None:
                    self.invalid_returns += not rebuilds(w['op'], [Bv, A] if j == 0 else [A, Bv], Y)
                    return [w['op'], qb, qa] if j == 0 else [w['op'], qa, qb]
        return None


class Gen1Counted(Counted):
    """Corrected generic engine (see module docstring). W: list of witness dicts
    {'op', 'ins', 'out', 'form', 'arg', 'program'} (or 'programs' (w0, w1) for decompose)."""
    def __init__(self, tab, nums, lists, ops, W):
        super().__init__(tab, nums, lists, ops)
        self.inv = {}; self.dec = {}; self.one = {}
        for w in W:
            k = w['out']
            if w['form'] == 'inverse': self.inv.setdefault(k, []).append(w)
            elif w['form'] == 'decompose': self.dec.setdefault(k, []).append(w)
            else:  # fused per (goal kind, pool kind)
                other = w['ins'][1 - w['arg']]
                for pk in (('number', 'list') if other == '*' else (other,)):
                    self.one.setdefault((k, pk), []).append(w)

    def kinds_ok(self, w, j, V):
        """Executability: the KERNEL's declared argument kind (cosmos.OPS; '*' = any), not the kinds the witness happened
        to be discovered/certified on. Correctness beyond the certified domain is checked per use (rebuilds)."""
        want = cosmos.OPS[w['op']][0][j]
        return want == '*' or kind(V) == want

    def solve(self, Y, d):
        self.goals += 1; self.tick()
        hit = self.look(Y)
        if hit is not None: return hit
        if d == 0: return None
        gk = kind(Y)
        for k in ((gk, '*') if gk else ()):
            for w in self.inv.get(k, []):
                self.tick(); self.applications += 1; X = [ex(w['program'], y) for y in Y]
                if any(x is None or isinstance(x, dict) for x in X): self.reject('apply-error'); continue
                if not self.kinds_ok(w, 0, X): self.reject('arg-kind'); continue
                if not rebuilds(w['op'], [X], Y): self.reject('no-rebuild'); continue
                s = self.solve(X, d - 1)
                if s is not None: return [w['op'], s]
            for w in self.dec.get(k, []):
                self.tick(2); self.applications += 2; w0, w1 = w['programs']
                A = [ex(w0, y) for y in Y]; B = [ex(w1, y) for y in Y]
                if any(v is None or isinstance(v, dict) for v in A + B): self.reject('apply-error'); continue
                if not (self.kinds_ok(w, 0, A) and self.kinds_ok(w, 1, B)): self.reject('arg-kind'); continue
                if not rebuilds(w['op'], [A, B], Y): self.reject('no-rebuild'); continue
                a = self.solve(A, d - 1)
                if a is not None:
                    b = self.solve(B, d - 1)
                    if b is not None: return [w['op'], a, b]
        for pk, pool in (('number', self.nums), ('list', self.lists)):
            ws = [w for k in ((gk, '*') if gk else ()) for w in self.one.get((k, pk), [])]
            if not ws: continue
            self.scans += 1
            for A, qa in pool:  # one traversal, every applicable witness per pool entry
                for w in ws:
                    self.tick(); self.applications += 1; j = w['arg']
                    Bv = [ex(w['program'], [y, a]) for y, a in zip(Y, A)]
                    if any(v is None or isinstance(v, dict) for v in Bv): self.reject('apply-error'); continue
                    qb = self.look(Bv)
                    if qb is None: continue
                    args = [Bv, A] if j == 0 else [A, Bv]
                    if not (self.kinds_ok(w, 0, args[0]) and self.kinds_ok(w, 1, args[1])): self.reject('arg-kind'); continue
                    if not rebuilds(w['op'], args, Y): self.reject('no-rebuild'); continue
                    return [w['op'], qb, qa] if j == 0 else [w['op'], qa, qb]
        return None


# ------------------------------------------------------------------------------------------------ witness sets
def _safe(f):
    def g(z):
        try: return f(z)
        except (IndexError, TypeError, ZeroDivisionError): raise ValueError('witness undefined')
    return g


HAND_W = [  # PROP-0's hand-written witnesses in the generic format (slot = op, ins, out, form, arg)
    {'op': 'reverse', 'ins': ('list',), 'out': 'list', 'form': 'inverse', 'arg': 0, 'program': _safe(lambda y: y[::-1])},
    {'op': 'd_cons', 'ins': ('number', 'list'), 'out': 'list', 'form': 'decompose', 'arg': None,
     'programs': (_safe(lambda y: y[0]), _safe(lambda y: y[1:]))},
    {'op': 'd_snoc', 'ins': ('list', 'number'), 'out': 'list', 'form': 'decompose', 'arg': None,
     'programs': (_safe(lambda y: y[:-1]), _safe(lambda y: y[-1]))},
    {'op': 'pair', 'ins': ('*', '*'), 'out': 'list', 'form': 'decompose', 'arg': None,
     'programs': (_safe(lambda y: y[0]), _safe(lambda y: y[-1]))},
    {'op': 'add', 'ins': ('number', 'number'), 'out': 'number', 'form': 'one-sided', 'arg': 1, 'program': _safe(lambda z: z[0] - z[1])},
    {'op': 'subtract', 'ins': ('number', 'number'), 'out': 'number', 'form': 'one-sided', 'arg': 1, 'program': _safe(lambda z: z[1] - z[0])},
    {'op': 'd_mul', 'ins': ('number', 'number'), 'out': 'number', 'form': 'one-sided', 'arg': 1, 'program': _safe(lambda z: z[0] // z[1])},
    {'op': 'concat', 'ins': ('list', 'list'), 'out': 'list', 'form': 'one-sided', 'arg': 1, 'program': _safe(lambda z: z[0][len(z[1]):])},
]
HAND_SLOTS = {(w['op'], w['form'], w['arg']) for w in HAND_W}


def cosmos_W(wdir, common_only, sham=False):
    """Acquired certified witnesses in the generic format. sham=True: the same slots filled with random well-typed
    base-operator programs of matched size (memory.sham_program), the SHAM control."""
    R = json.loads((Path(wdir) / 'witnesses.json').read_text(encoding='utf-8'))['witnesses']
    keep = [r for r in R if r['class'] == 'certified']
    out = []; dec = {}; rng = random.Random(123)

    def prog(r):
        if not sham: return P1.compile_prog(r['program'])
        k = 'list' if (r['slot'][3] == 'one-sided' or r['slot'][2] == 'list') else 'number'
        q = P1.sham_program(rng, k, max(3, P1.size(r['program']))) or ['reverse', ['input']]
        return P1.compile_prog(q)
    for r in keep:
        op, ins, o, form, j = r['slot']; ins = tuple(ins)
        if form == 'decompose': dec.setdefault((op, ins, o), {})[j] = prog(r); continue
        slot = (op, form, j if form == 'one-sided' else 0)
        if common_only and slot not in HAND_SLOTS: continue
        out.append({'op': op, 'ins': ins, 'out': o, 'form': form, 'arg': j, 'program': prog(r)})
    for (op, ins, o), v in dec.items():  # keyed by the full typed signature (Astra finding 4)
        if 0 in v and 1 in v and (not common_only or (op, 'decompose', None) in HAND_SLOTS):
            out.append({'op': op, 'ins': ins, 'out': o, 'form': 'decompose', 'arg': None, 'programs': (v[0], v[1])})
    return sorted(out, key=lambda w: ({'inverse': 0, 'decompose': 1, 'one-sided': 2}[w['form']], w['op'], str(w['arg'])))


def as_gen0(W):
    """Same witnesses in the old engine's format (decompose keyed by op name, as in v1/v2)."""
    G = {'inverse': [], 'decompose': {}, 'one-sided': []}
    for w in W:
        if w['form'] == 'inverse': G['inverse'].append({'op': w['op'], 'program': w['program']})
        elif w['form'] == 'decompose': G['decompose'][w['op']] = w['programs']
        else: G['one-sided'].append({'op': w['op'], 'ins': w['ins'], 'arg': w['arg'], 'program': w['program']})
    return G


ARMS = ['HAND', 'GEN0-Wh', 'GEN0-Wcc', 'GEN0-Wcf', 'GEN1-Wh', 'GEN1-Wcc', 'GEN1-Wcf']


def job(a):
    task, cands, ops, wdir = a; pulsar.profile('accelerated')
    with installed(A3), higher_installed(HIGHER_OPS):
        Ws = {'Wh': HAND_W, 'Wcc': cosmos_W(wdir, True), 'Wcf': cosmos_W(wdir, False)}
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        e = PO.make_engine(True, xs, ys); e.aim(ys, 'plain'); res = e.go(cands=cands)
        base = {'task': task['id'], 'family': task['family'], 'forward_found': res['found'] is not None, 'levels_done': res['levels_done']}
        if res['found'] is not None: return [dict(base, arm='FORWARD', solved=True, valid=ca2_diag.fits(res['found'], task['hidden']))]
        tab, nums, lists = P0.build_table(e); rows = []
        # the counted HAND copy must agree with the original engine (unbounded ops, same table)
        orig = P0.Backward(tab, nums, lists, time.perf_counter() + WALL_SAFETY).solve(ys, 3)
        for arm in ARMS:
            eng, ws = arm.split('-') if '-' in arm else (arm, None)
            if eng == 'HAND': B = HandCounted(tab, nums, lists, ops)
            elif eng == 'GEN0': B = Gen0Counted(tab, nums, lists, ops, as_gen0(Ws[ws]))
            else: B = Gen1Counted(tab, nums, lists, ops, Ws[ws])
            t0 = time.perf_counter(); cand, how = B.run(ys, 3); wall = time.perf_counter() - t0
            vis = cand is not None and ca2_diag.fits(cand, task['cases'])
            rows.append(dict(base, arm=arm, table=len(tab), returned=cand is not None, end=how, visible=vis,
                             valid=vis and ca2_diag.fits(cand, task['hidden']), ops=B.ops, goals=B.goals, scans=B.scans,
                             applications=B.applications, rejected=B.rejected, invalid_returns=B.invalid_returns,
                             wall=round(wall, 3), program=cand if vis else None,
                             hand_copy_agrees=(dump(cand) == dump(orig)) if arm == 'HAND' and how == 'returned' else None))
        return rows


def run(out_dir, cands, ops, workers, wdir):
    d = Path(out_dir); d.mkdir(parents=True, exist_ok=True); ts = []
    for sd in (1, 2, 3):
        _, _, rel, unr = ca2_diag.generate(sd, 8, 40); ts += [dict(t, id=f's{sd}:{t["id"]}', family=sd) for t in rel + unr]
    random.Random(7).shuffle(ts)
    meta = {'cands': cands, 'ops': ops, 'witness_dir': str(wdir), 'tasks': len(ts), 'stamp': pulsar.stamp(budget={'forward_cands': cands, 'backward_ops': ops})}
    (d / 'meta.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    t0 = time.perf_counter(); n = 0
    with open(d / 'rows.jsonl', 'w', encoding='utf-8') as fh, Pool(workers) as p:
        for rows in p.imap_unordered(job, [(t, cands, ops, wdir) for t in ts], chunksize=1):
            for r in rows: fh.write(json.dumps(r) + '\n')
            fh.flush(); n += 1
            if n % 24 == 0: print(f'[{n}/{len(ts)}] {time.perf_counter() - t0:.0f}s', flush=True)
    summary(out_dir)


def summary(out_dir):
    rows = [json.loads(l) for l in (Path(out_dir) / 'rows.jsonl').read_text(encoding='utf-8').splitlines()]
    fwd = [r for r in rows if r['arm'] == 'FORWARD']; S = {'forward_solved': len(fwd), 'forward_valid': sum(r['valid'] for r in fwd)}
    back_tasks = sorted({r['task'] for r in rows if r['arm'] != 'FORWARD'}); S['tasks_needing_backward'] = len(back_tasks)
    by = {}
    for r in rows:
        if r['arm'] != 'FORWARD': by.setdefault(r['task'], {})[r['arm']] = r
    A = {}
    for a in ARMS:
        R = [v[a] for v in by.values() if a in v]; n = max(1, len(R))
        rej = {}
        for r in R:
            for k, c in r['rejected'].items(): rej[k] = rej.get(k, 0) + c
        A[a] = {'returned': sum(r['returned'] for r in R), 'visible': sum(r['visible'] for r in R), 'valid': sum(r['valid'] for r in R),
                'returned_but_wrong': sum(r['returned'] and not r['visible'] for r in R), 'budget_exhausted': sum(r['end'] == 'budget' for r in R),
                'invalid_returns_total': sum(r['invalid_returns'] for r in R),
                'mean_goals': round(sum(r['goals'] for r in R) / n, 1), 'mean_scans': round(sum(r['scans'] for r in R) / n, 1),
                'mean_ops': round(sum(r['ops'] for r in R) / n), 'mean_wall': round(sum(r['wall'] for r in R) / n, 3), 'rejected': rej}
    H = [v['HAND'] for v in by.values() if 'HAND' in v and v['HAND']['hand_copy_agrees'] is not None]
    S['hand_copy_agrees'] = f"{sum(r['hand_copy_agrees'] for r in H)}/{len(H)}"
    P = {}
    for a in ARMS[1:]:
        both = [v for v in by.values() if a in v and 'HAND' in v]
        P[a] = {'gained_vs_HAND': sum(v[a]['valid'] and not v['HAND']['valid'] for v in both), 'lost_vs_HAND': sum(v['HAND']['valid'] and not v[a]['valid'] for v in both)}
    res = {'overall': S, 'arms': A, 'paired': P}
    (Path(out_dir) / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res, indent=1)); return res


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    if argv[1] == 'summary': return summary(argv[2])
    run(argv[2], int(opt('--cands', 40000)), int(opt('--ops', 400000)), int(opt('--workers', 18)),
        opt('--witnesses', str(ROOT / 'results/prop1-v2-2026-12-02')))


if __name__ == '__main__':
    main(sys.argv)
