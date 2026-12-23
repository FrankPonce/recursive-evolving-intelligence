"""PROP-1A — Cosmos acquires witness functions autonomously, using Genesis's own enumerator (2026-12-02; dev).

Discovery (no hand-written witness is visible to it):
  For every operator f of the substrate (base + A3; arguments of kind number/list), Cosmos samples arguments, computes
  y = f(args), and asks the enumerator to synthesize, from examples:
    inverse     unary f:   x = W(y)
    decompose   binary f:  arg_j = W_j(y)                (from the result alone)
    one-sided   binary f:  arg_j = W([y, arg_other])     (from the result and the other argument)
  A found W is classified on an EXHAUSTIVE bounded domain (all ints -4..6; all lists of length <= 3 over -1..2):
    certified   the reconstruction property holds on every domain point where f is defined: f(..W..) == y
                (reconstruction, not equality to the original argument, so non-injective f is handled)
    partial     holds on >= 50 % of domain points: may only PROPOSE (every assembled program is verified anyway)
    rejected    otherwise
  Costs: CPU per search and validation.
Deployment: a generic backward engine consumes the acquired witnesses as executable DSL programs (same W20R strategy
as PROP-0: forward 20 %, backward, forward resumes). Every assembled program is executed on the visible cases before
being returned; hidden cases are checked after.
Arms (dev families CA2 seeds 1-3, 240 tasks, 10 s): B forward only; HAND = PROP-0's 8 hand-written witnesses;
COSMOS = acquired certified + partial witnesses; COSMOS-C = certified only; SHAM = random well-typed programs in the
same witness slots (matched count); B+ = forward with the budget increased by the amortized discovery cost.

  python examples/prop1_witness.py discover OUT_DIR [--seconds 3] [--workers 18] [--v2]
  (--v2, labelled follow-up after run 1: '*'-typed operators such as pair in the catalog; acquired witnesses compiled)
  python examples/prop1_witness.py run OUT_DIR [--seconds 10] [--workers 18]
  python examples/prop1_witness.py summary OUT_DIR
"""
import itertools
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import cosmos, pulsar, search  # noqa: E402
from exnihilo.cosmos import dump, execute, size  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.memory import sham_program  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import prop0_bidir as P0  # noqa: E402
import pulsar_ob1 as PO  # noqa: E402

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError)
V3 = '--v3' in sys.argv  # follow-up after the parity diagnostic: mixed-kind '*' instantiation, typed decompose keys,
#                           corrected generic engine (examples/prop1_parity.py Gen1Counted)
V2 = '--v2' in sys.argv or V3  # labelled follow-up after run 1: '*'-typed operators in the catalog + compiled witnesses


def compile_prog(q):
    """Compile an acquired witness (a base-operator DSL program) into a Python closure composing the operators'
    own implementations, so the backward engine does not interpret it per table entry. Generic: works for any
    discovered program; higher-order nodes fall back to the interpreter. Results are verified by execution anyway."""
    if q == ['input']: return lambda z: z
    op = q[0]
    if op in cosmos.HIGHER or op not in cosmos.OPS: return lambda z, q=q: execute(q, z, {})
    fs = [compile_prog(c) for c in q[1:]]; f = cosmos.OPS[op][2]
    if len(fs) == 1: g = fs[0]; return lambda z: f(g(z))
    if len(fs) == 2: g, h = fs; return lambda z: f(g(z), h(z))
    return lambda z: f(*[g(z) for g in fs])


def gen_val(rng, k):
    if k == 'number': return rng.randrange(-10, 21)
    return [rng.randrange(-5, 21) for _ in range(rng.randint(0, 6))]


def call(op, args):
    """Apply operator op through its own implementation, with the kernel's value bounds (cosmos.bounded)."""
    y = cosmos.OPS[op][2](*args); cosmos.bounded(y); return y


def ops_catalog():
    out = []
    for op, (ins, o, _) in sorted(cosmos.OPS.items()):
        if op.startswith('d_k'): continue
        if not (o in ('number', 'list', '*') and len(ins) in (1, 2)): continue
        if all(i in ('number', 'list') for i in ins): out.append((op, tuple(ins), o))
        elif V2 and all(i in ('number', 'list', '*') for i in ins) and o == 'list':
            if V3:  # every combination of concrete kinds for the open arguments (Astra finding 4)
                stars = [n for n, i in enumerate(ins) if i == '*']
                for ks in itertools.product(('list', 'number'), repeat=len(stars)):
                    t = list(ins)
                    for n, k in zip(stars, ks): t[n] = k
                    out.append((op, tuple(t), o))
                continue
            for k in ('list', 'number'):  # open argument types ('*'): instantiate each with a concrete kind (v2)
                out.append((op, tuple(k if i == '*' else i for i in ins), o))
    return out


def slots():
    s = []
    for op, ins, o in ops_catalog():
        if len(ins) == 1: s.append((op, ins, o, 'inverse', 0))
        else:
            for j in (0, 1): s += [(op, ins, o, 'decompose', j), (op, ins, o, 'one-sided', j)]
    return s


def samples(slot, rng, n=10):
    op, ins, o, form, j = slot; out = []; tries = 0
    while len(out) < n and tries < 400:
        tries += 1; args = [gen_val(rng, k) for k in ins]
        try: y = call(op, args)
        except ERR: continue
        if isinstance(y, dict): continue
        z = y if form != 'one-sided' else [y, args[1 - j]]
        tgt = args[0] if form == 'inverse' else args[j]
        if dump(z) in {dump(c['input']) for c in out}: continue
        out.append({'input': z, 'output': tgt})
    return out


def domain(k):
    if k == 'number': return list(range(-4, 7))  # negatives included: intermediate values can be negative
    return [list(p) for n in range(0, 4) for p in itertools.product(range(-1, 3), repeat=n)]


def classify(slot, W):
    """Fraction of exhaustive-domain points where the reconstruction property holds (among points where f is defined)."""
    op, ins, o, form, j = slot; ok = tot = 0
    for args in itertools.product(*[domain(k) for k in ins]):
        args = list(args)
        try: y = call(op, args)
        except ERR: continue
        if isinstance(y, dict): continue
        tot += 1
        try:
            if form == 'inverse': rec = [execute(W, y, {})]
            else:
                b = execute(W, [y, args[1 - j]], {}); rec = list(args); rec[j] = b
            ok += dump(call(op, rec)) == dump(y)
        except ERR: pass
    return ok / tot if tot else 0.0, tot


def classify_pair(op, ins, W0, W1):
    ok = tot = 0
    for args in itertools.product(*[domain(k) for k in ins]):
        try: y = call(op, list(args))
        except ERR: continue
        if isinstance(y, dict): continue
        tot += 1
        try: ok += dump(call(op, [execute(W0, y, {}), execute(W1, y, {})])) == dump(y)
        except ERR: pass
    return ok / tot if tot else 0.0, tot


def search_job(a):
    slot, seconds, seed = a; pulsar.profile('accelerated')
    with installed(A3), higher_installed(HIGHER_OPS):
        rng = random.Random(seed); cs = samples(slot, rng)
        if len(cs) < 5: return {'slot': list(slot), 'program': None, 'reason': 'too few samples', 'cpu': 0}
        c0 = time.process_time()
        e = search.Enumerator({'w': {'train': [c['input'] for c in cs], 'probe': [c['input'] for c in cs]}}); e.run(0.0); e.run(seconds)
        prog = next((t['program'] for t in e.trials if ca2_diag.fits(t['program'], cs)), None)
        frac = tot = None
        if prog is not None and slot[3] != 'decompose': frac, tot = classify(slot, prog)
        return {'slot': list(slot), 'program': prog, 'domain_fraction': frac, 'domain_points': tot, 'cpu': round(time.process_time() - c0, 2)}


def discover(out_dir, seconds, workers):
    d = Path(out_dir); d.mkdir(parents=True, exist_ok=True); t0 = time.perf_counter()
    with installed(A3), higher_installed(HIGHER_OPS): S = slots()  # the full substrate, including the A3 operators
    with Pool(workers) as p: R = p.map(search_job, [(s, seconds, i) for i, s in enumerate(S)], chunksize=1)
    with installed(A3), higher_installed(HIGHER_OPS):
        dec = {}
        for r in R:
            if r['slot'][3] == 'decompose' and r['program'] is not None:
                key = (r['slot'][0], tuple(r['slot'][1])) if V3 else r['slot'][0]  # v1/v2 keyed by name (Astra finding 4)
                dec.setdefault(key, {})[r['slot'][4]] = r
        for op, ws in dec.items():
            if 0 in ws and 1 in ws:
                ins = tuple(ws[0]['slot'][1]); frac, tot = classify_pair(op, ins, ws[0]['program'], ws[1]['program'])
                for w in ws.values(): w['domain_fraction'] = frac; w['domain_points'] = tot
    for r in R:
        f = r.get('domain_fraction'); r['class'] = 'none' if r['program'] is None or f is None else ('certified' if f == 1.0 else ('partial' if f >= 0.5 else 'rejected'))
    res = {'slots': len(S), 'search_seconds_per_slot': seconds, 'discovery_cpu': round(sum(r['cpu'] for r in R), 1),
           'wall': round(time.perf_counter() - t0, 1), 'counts': {c: sum(r['class'] == c for r in R) for c in ('certified', 'partial', 'rejected', 'none')},
           'witnesses': R}
    (d / 'witnesses.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('slots', 'discovery_cpu', 'wall', 'counts')}))
    for r in R:
        if r['class'] in ('certified', 'partial'): print(r['class'], r['slot'][0], r['slot'][3], r['slot'][4], json.dumps(r['program']))


# ------------------------------------------------------------------------------------------------ generic backward engine
class GenericBackward(P0.Backward):
    """Backward search driven by acquired witness programs instead of hand-written Python witnesses."""
    def __init__(self, tab, nums, lists, deadline, W):
        super().__init__(tab, nums, lists, deadline); self.W = W

    def ex(self, prog, z):
        try: return (prog(z) if callable(prog) else execute(prog, z, {}))
        except ERR: return None

    def solve(self, Y, d):
        self.goals += 1
        if time.perf_counter() > self.deadline: return None
        hit = self.look(Y)
        if hit is not None: return hit
        if d == 0: return None
        for w in self.W['inverse']:
            X = [self.ex(w['program'], y) for y in Y]
            if any(x is None or isinstance(x, dict) for x in X): continue
            s = self.solve(X, d - 1)
            if s is not None: return [w['op'], s]
        for op, (w0, w1) in self.W['decompose'].items():
            A = [self.ex(w0, y) for y in Y]; B = [self.ex(w1, y) for y in Y]
            if any(v is None or isinstance(v, dict) for v in A + B): continue
            a = self.solve(A, d - 1)
            if a is not None:
                b = self.solve(B, d - 1)
                if b is not None: return [op, a, b]
        for w in self.W['one-sided']:
            j = w['arg']; other_kind = w['ins'][1 - j]; pool = self.nums if other_kind == 'number' else self.lists
            self.scans += 1
            for A, qa in pool:
                if time.perf_counter() > self.deadline: return None
                Bv = [self.ex(w['program'], [y, a]) for y, a in zip(Y, A)]
                if any(v is None or isinstance(v, dict) for v in Bv): continue
                qb = self.look(Bv)
                if qb is not None: return [w['op'], qb, qa] if j == 0 else [w['op'], qa, qb]
        return None


def load_W(out_dir, classes, sham=False):
    R = json.loads((Path(out_dir) / 'witnesses.json').read_text(encoding='utf-8'))['witnesses']
    keep = [r for r in R if r['class'] in classes]
    W = {'inverse': [], 'decompose': {}, 'one-sided': []}
    rng = random.Random(123)
    def prog(r):
        if not sham: return compile_prog(r['program']) if V2 else r['program']
        k = 'list' if (r['slot'][3] == 'one-sided' or isinstance(r['program'], list) and r['slot'][1][0] == 'list') else 'list'
        p = sham_program(rng, k, max(3, size(r['program'])))
        p = p if p is not None else ['reverse', ['input']]
        return compile_prog(p) if V2 else p
    dec = {}
    for r in keep:
        op, ins, o, form, j = r['slot']
        if form == 'inverse': W['inverse'].append({'op': op, 'program': prog(r)})
        elif form == 'decompose': dec.setdefault(op, {})[j] = prog(r)
        else: W['one-sided'].append({'op': op, 'ins': ins, 'arg': j, 'program': prog(r)})
    W['decompose'] = {op: (v[0], v[1]) for op, v in dec.items() if 0 in v and 1 in v}
    return W


ARMS = {'B': None, 'B+': None, 'HAND': None, 'COSMOS': ('certified', 'partial'), 'COSMOS-C': ('certified',), 'SHAM': ('certified', 'partial')}
if V3:  # corrected generic engine (prop1_parity.Gen1Counted); HAND-G = PROP-0's hand witnesses on that same engine
    ARMS = {'B': None, 'B+': None, 'HAND': None, 'HAND-G': None, 'COSMOS': ('certified',), 'SHAM': ('certified',)}
_W = {}
WDIR = None  # v3: witness archive directory (default: the run's own directory)


def gen1_witnesses(arm, wdir):
    import prop1_parity as PP  # lazy: prop1_parity imports this module
    if arm == 'HAND-G': return PP.HAND_W
    return PP.cosmos_W(wdir, False, sham=(arm == 'SHAM'))


def job(a):
    arm, task, seconds, out_dir, extra = a; pulsar.profile('accelerated')
    with installed(A3), higher_installed(HIGHER_OPS):
        wdir = WDIR or out_dir
        if V3 and arm in ('HAND-G', 'COSMOS', 'SHAM') and arm not in _W: _W[arm] = gen1_witnesses(arm, wdir)
        elif not V3 and arm not in _W and ARMS[arm] is not None: _W[arm] = load_W(out_dir, ARMS[arm], sham=(arm == 'SHAM'))
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        budget = seconds + (extra if arm == 'B+' else 0.0); share = 1.0 if arm in ('B', 'B+') else 0.2
        e = PO.make_engine(True, xs, ys); e.aim(ys, 'plain')
        t0 = time.perf_counter(); res = e.go(seconds=budget * share); prog = res['found']; how = 'forward' if prog is not None else None; bw = {}
        if prog is None and share < 1.0:
            tab, nums, lists = P0.build_table(e)
            if arm == 'HAND': Bk = P0.Backward(tab, nums, lists, t0 + budget); cand = Bk.solve(ys, 3)
            elif V3:
                import prop1_parity as PP
                Bk = PP.Gen1Counted(tab, nums, lists, 10 ** 12, _W[arm]); Bk.t_end = t0 + budget; cand, _ = Bk.run(ys, 3)
            else: Bk = GenericBackward(tab, nums, lists, t0 + budget, _W[arm]); cand = Bk.solve(ys, 3)
            if cand is not None and ca2_diag.fits(cand, task['cases']): prog = cand; how = 'backward'
            bw = {'table': len(tab), 'goals': Bk.goals, 'scans': Bk.scans}
            if prog is None and time.perf_counter() - t0 < budget:
                res2 = e.go(seconds=budget - (time.perf_counter() - t0))
                if res2['found'] is not None: prog = res2['found']; how = 'forward-resumed'
        tts = time.perf_counter() - t0
        valid = prog is not None and ca2_diag.fits(prog, task['hidden'])
    return {'arm': arm, 'task': task['id'], 'family': task['family'], 'solved': prog is not None, 'valid': valid, 'how': how,
            'time': round(tts, 3) if prog is not None else None, 'program': prog if how == 'backward' else None, **bw,
            'stamp': pulsar.stamp(budget={'wall_seconds': budget})}


def run(out_dir, seconds, workers, seeds=(1, 2, 3)):
    d = Path(out_dir); d.mkdir(parents=True, exist_ok=True); meta = json.loads((Path(WDIR or out_dir) / 'witnesses.json').read_text(encoding='utf-8'))
    ts = []
    for sd in seeds:
        _, _, rel, unr = ca2_diag.generate(sd, 8, 40); ts += [dict(t, id=f's{sd}:{t["id"]}', family=sd) for t in rel + unr]
    extra = meta['discovery_cpu'] / len(ts)  # amortized discovery cost per task, given to B+ as extra search time
    jobs = [(a, t, seconds, WDIR or out_dir, extra) for a in ARMS for t in ts]; random.Random(11).shuffle(jobs)  # job reads witnesses from this dir
    out = d / 'rows.jsonl'; done = {(r['arm'], r['task']) for r in map(json.loads, out.read_text(encoding='utf-8').splitlines())} if out.exists() else set()
    todo = [j for j in jobs if (j[0], j[1]['id']) not in done]; t0 = time.perf_counter(); n = 0
    print(json.dumps({'jobs': len(jobs), 'todo': len(todo), 'extra_seconds_for_B+': round(extra, 3)}), flush=True)
    with open(out, 'a', encoding='utf-8') as fh, Pool(workers) as p:
        for r in p.imap_unordered(job, todo, chunksize=1):
            fh.write(json.dumps(r) + '\n'); fh.flush(); n += 1
            if n % max(1, len(todo) // 10) == 0: print(f'[{n}/{len(todo)}] {time.perf_counter() - t0:.0f}s', flush=True)


def summary(out_dir):
    rows = [json.loads(l) for l in (Path(out_dir) / 'rows.jsonl').read_text(encoding='utf-8').splitlines()]
    fams = sorted({r['family'] for r in rows}); by = {}
    for r in rows: by.setdefault(r['task'], {})[r['arm']] = r
    S = {}
    for a in ARMS:
        R = [r for r in rows if r['arm'] == a]
        S[a] = {'valid': sum(r['valid'] for r in R), 'visible_only': sum(r['solved'] and not r['valid'] for r in R),
                'by_backward': sum(r['how'] == 'backward' for r in R), 'valid_by_backward': sum(r['how'] == 'backward' and r['valid'] for r in R),
                'per_family': [sum(r['valid'] for r in R if r['family'] == f) for f in fams],
                'censored_mean_time': round(sum(r['time'] if r['solved'] else 10.0 for r in R) / len(R), 3)}
    P = {}
    for x in ARMS:
        if x == 'B': continue
        both = [v for v in by.values() if x in v and 'B' in v]
        P[f'{x}-B'] = {'per_family': [p - q for p, q in zip(S[x]['per_family'], S['B']['per_family'])],
                       'gained': sum(v[x]['valid'] and not v['B']['valid'] for v in both), 'lost': sum(v['B']['valid'] and not v[x]['valid'] for v in both)}
    hc = [v for v in by.values() if 'HAND' in v and 'COSMOS' in v]
    P['COSMOS-HAND'] = {'gained': sum(v['COSMOS']['valid'] and not v['HAND']['valid'] for v in hc), 'lost': sum(v['HAND']['valid'] and not v['COSMOS']['valid'] for v in hc)}
    res = {'summary': S, 'paired': P, 'families': fams}
    (Path(out_dir) / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res, indent=1)); return res


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    if argv[1] == 'discover': return discover(argv[2], float(opt('--seconds', 3)), int(opt('--workers', 18)))
    if argv[1] == 'summary': return summary(argv[2])
    global WDIR
    WDIR = opt('--witnesses', None)
    run(argv[2], float(opt('--seconds', 10)), int(opt('--workers', 18)))


if __name__ == '__main__':
    main(sys.argv)
