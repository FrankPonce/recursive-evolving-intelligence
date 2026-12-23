"""PROP-1B — do acquired witnesses help Cosmos discover NEW witnesses? (2026-12-02; development pilots)

Design (written before any run): docs/PROP1B_DESIGN.md. Imports the frozen PROP-1A modules; changes none of them.

Discovery: each witness slot of an unfamiliar operator (black box; NOT in the discovery DSL) becomes a synthesis task
(prop1_witness.samples logic). ONE forward run per slot instance (accelerated FastGuided, C candidates) is shared by
all arms; if it finds nothing, the arms differ only in the backward step (prop1_parity.Gen1Counted, O operations,
depth 3) on that same behavior table:
  FWD     forward only            COSMOS  acquired certified witnesses (v2 archive)
  HAND    PROP-0 hand witnesses   SHAM    matched sham witnesses
  FWD+    forward only, k*C candidates (fresh engine; equivalent extra compute)
Found programs are classified on the exhaustive bounded domain (certified / partial / rejected), decompose pairs jointly.
Downstream: tasks f(P(x)) / f(P1(x), P2(x)) generated AFTER discovery from a separate seed; per task one forward run
(new ops installed as primitives), one table, Gen1Counted with BASE (acquired) + the new witnesses of each arm, and
ORACLE (BASE + hand-written correct witnesses for the new ops; deployment ceiling, never visible to discovery).

  python examples/prop1b_discover.py discover OUT [--cands 20000] [--ops 200000] [--k 4] [--seeds 0,1,2] [--workers 6] [--only op,op]
  python examples/prop1b_discover.py downstream OUT [--cands 20000] [--ops 200000] [--tasks 8] [--workers 6] [--sizes 3,4,5] [--tag _x]
  python examples/prop1b_discover.py summary OUT
"""
import itertools
import json
import random
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import cosmos, pulsar  # noqa: E402
from exnihilo.cosmos import dump, execute, infer, size  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.memory import sham_program  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import prop0_bidir as P0  # noqa: E402
import prop1_parity as PP  # noqa: E402
import prop1_witness as P1  # noqa: E402
import pulsar_ob1 as PO  # noqa: E402

ERR = P1.ERR
WDIR = ROOT / 'results/prop1-v2-2026-12-02'  # the acquired archive (18 certified)


# ------------------------------------------------------------------------------------------------ unfamiliar operators
def _need(x, n):
    if not isinstance(x, list) or len(x) < n: raise ValueError('domain')
    return x


def _num(*v):
    for a in v:
        if isinstance(a, bool) or not isinstance(a, int): raise TypeError('number')


def _lst(x):
    if not isinstance(x, list): raise TypeError('list')
    return x


def _f_duphead(x): _need(x, 1); return [x[0]] + x
def _f_plus7(n): _num(n); return n + 7
def _f_wrap(n, x): _num(n); _lst(x); return [n] + x + [n]
def _f_rotl(x): _need(x, 1); return x[1:] + x[:1]
def _f_revtail(x): _need(x, 1); return x[:1] + x[1:][::-1]
def _f_plus13(n): _num(n); return n + 13
def _f_ins1(x, n): _need(x, 1); _num(n); return x[:1] + [n] + x[1:]
def _f_lin(a, b): _num(a, b); return a + b + 7
def _f_diff2(a, b): _num(a, b); return 2 * a - b
def _f_swapends(x): _need(x, 2); return x[-1:] + x[1:-1] + x[:1]
def _f_rotl2(x): _need(x, 2); return x[2:] + x[:2]


NEW_OPS = {  # name: (input kinds, output kind, implementation)  -- docs/PROP1B_DESIGN.md
    'd_duphead': (('list',), 'list', _f_duphead), 'd_plus7': (('number',), 'number', _f_plus7),
    'd_wrap': (('number', 'list'), 'list', _f_wrap),
    'd_rotl': (('list',), 'list', _f_rotl), 'd_revtail': (('list',), 'list', _f_revtail),
    'd_plus13': (('number',), 'number', _f_plus13), 'd_ins1': (('list', 'number'), 'list', _f_ins1),
    'd_lin': (('number', 'number'), 'number', _f_lin), 'd_diff2': (('number', 'number'), 'number', _f_diff2),
    'd_swapends': (('list',), 'list', _f_swapends), 'd_rotl2': (('list',), 'list', _f_rotl2)}
TIER = {'d_duphead': 'E', 'd_plus7': 'E', 'd_wrap': 'E', 'd_rotl': 'M', 'd_revtail': 'M', 'd_plus13': 'M', 'd_ins1': 'M',
        'd_lin': 'M', 'd_diff2': 'M', 'd_swapends': 'H', 'd_rotl2': 'H'}
INEXPRESSIBLE = {('d_lin', 'decompose', 0), ('d_lin', 'decompose', 1), ('d_diff2', 'decompose', 0),
                 ('d_diff2', 'decompose', 1), ('d_diff2', 'one-sided', 0)}  # predicted before running


def call(op, args):
    y = NEW_OPS[op][2](*args); cosmos.bounded(y); return y


def slots(only=None):
    s = []
    for op, (ins, o, _) in NEW_OPS.items():
        if only and op not in only: continue
        if len(ins) == 1: s.append((op, ins, o, 'inverse', 0))
        else:
            for j in (0, 1): s += [(op, ins, o, 'decompose', j), (op, ins, o, 'one-sided', j)]
    return s


def samples(slot, rng, n=10):  # prop1_witness.samples with the black-box call
    op, ins, o, form, j = slot; out = []; tries = 0
    while len(out) < n and tries < 400:
        tries += 1; args = [P1.gen_val(rng, k) for k in ins]
        try: y = call(op, args)
        except ERR: continue
        z = y if form != 'one-sided' else [y, args[1 - j]]
        tgt = args[0] if form == 'inverse' else args[j]
        if dump(z) in {dump(c['input']) for c in out}: continue
        out.append({'input': z, 'output': tgt})
    return out


def classify(slot, W):  # prop1_witness.classify with the black-box call
    op, ins, o, form, j = slot; ok = tot = 0
    for args in itertools.product(*[P1.domain(k) for k in ins]):
        args = list(args)
        try: y = call(op, args)
        except ERR: continue
        tot += 1
        try:
            if form == 'inverse': rec = [execute(W, y, {})]
            else: b = execute(W, [y, args[1 - j]], {}); rec = list(args); rec[j] = b
            ok += dump(call(op, rec)) == dump(y)
        except ERR: pass
    return (ok / tot if tot else 0.0), tot


def classify_pair(op, ins, W0, W1):
    ok = tot = 0
    for args in itertools.product(*[P1.domain(k) for k in ins]):
        try: y = call(op, list(args))
        except ERR: continue
        tot += 1
        try: ok += dump(call(op, [execute(W0, y, {}), execute(W1, y, {})])) == dump(y)
        except ERR: pass
    return (ok / tot if tot else 0.0), tot


def cls(f): return 'none' if f is None else ('certified' if f == 1.0 else ('partial' if f >= 0.5 else 'rejected'))


# ------------------------------------------------------------------------------------------------ tagged engine
class TagGen(PP.Gen1Counted):
    """Gen1Counted, unchanged logic; additionally tags every node produced by a witness step, so a returned program's
    derivation can be read: forward (0 steps), single (1), composed (>= 2)."""
    def __init__(self, *a):
        super().__init__(*a); self._w = {}

    def solve(self, Y, d):
        r = super().solve(Y, d)
        if r is not None:
            try: hit = self.tab.get(dump(Y))
            except Exception: hit = None
            if r is not hit: self._w[id(r)] = r  # keep a reference so ids are not reused
        return r

    def prune(self, prog, cases):
        """Generic clean-up: a unary witness node whose child is a unary witness node is replaced by the grandchild
        when the program still fits every case (removes detours such as reverse(reverse(.)) without naming any op)."""
        def wit(p): return isinstance(p, list) and id(p) in self._w and self._w[id(p)] is p and len(p) == 2
        def cands(p):
            if not isinstance(p, list): return
            if wit(p) and wit(p[1]): yield p[1][1]
            for i, c in enumerate(p[1:], 1):
                for q in cands(c): yield p[:i] + [q] + p[i + 1:]
        def keep(new, old):  # the copies made by slicing keep untouched children; re-register rebuilt witness nodes
            if isinstance(new, list) and isinstance(old, list) and new is not old and new[0] == old[0] and wit(old):
                self._w[id(new)] = new
            if isinstance(new, list) and isinstance(old, list) and len(new) == len(old):
                for a, b in zip(new[1:], old[1:]): keep(a, b)
        changed = True
        while changed:
            changed = False
            for q in cands(prog):
                if ca2_diag.fits(q, cases): keep(q, prog); prog = q; changed = True; break
        return prog

    def steps(self, prog):
        out = []
        def walk(p):
            if isinstance(p, list):
                if id(p) in self._w and self._w[id(p)] is p: out.append(p[0])
                for c in p[1:]: walk(c)
        walk(prog); return out


def witness_sets():
    return {'COSMOS': PP.cosmos_W(WDIR, False), 'HAND': PP.HAND_W, 'SHAM': PP.cosmos_W(WDIR, False, sham=True)}


def label(steps): return 'forward' if not steps else ('single' if len(steps) == 1 else 'composed')


# ------------------------------------------------------------------------------------------------ discovery
def disc_job(a):
    slot, seed, C, O, k = a; pulsar.profile('accelerated')
    with installed(A3), higher_installed(HIGHER_OPS):  # the unfamiliar operators are NOT in the DSL here
        cs = samples(slot, random.Random(1000 * seed + hash_slot(slot)))
        base = {'slot': list(slot), 'seed': seed, 'samples': len(cs)}
        if len(cs) < 5: return [dict(base, arm=a, program=None, reason='too few samples') for a in ('FWD', 'COSMOS', 'HAND', 'SHAM', 'FWD+')]
        xs = [c['input'] for c in cs]; ys = [c['output'] for c in cs]
        c0 = time.process_time(); e = PO.make_engine(True, xs, ys); e.aim(ys, 'plain'); res = e.go(cands=C)
        fcpu = time.process_time() - c0; fprog = res['found'] if res['found'] is not None and ca2_diag.fits(res['found'], cs) else None
        rows = [dict(base, arm='FWD', program=fprog, derivation='forward' if fprog else None, cands=C, ops=0, cpu=round(fcpu, 3), levels_done=res['levels_done'])]
        Ws = witness_sets(); tab = nums = lists = None
        for arm in ('COSMOS', 'HAND', 'SHAM'):
            if fprog is not None: rows.append(dict(rows[0], arm=arm)); continue
            if tab is None:
                c1 = time.process_time(); tab, nums, lists = P0.build_table(e); tcpu = time.process_time() - c1
            c1 = time.process_time(); B = TagGen(tab, nums, lists, O, Ws[arm]); cand, how = B.run(ys, 3); bcpu = time.process_time() - c1
            ok = cand is not None and ca2_diag.fits(cand, cs)
            raw = B.steps(cand) if ok else None
            if ok: cand = B.prune(cand, cs)
            rows.append(dict(base, arm=arm, program=cand if ok else None, derivation=label(B.steps(cand)) if ok else None,
                             witness_ops=B.steps(cand) if ok else None, witness_ops_raw=raw, end=how, cands=C, ops=B.ops, goals=B.goals, rejected=B.rejected,
                             table=len(tab), cpu=round(fcpu + tcpu + bcpu, 3)))
        c0 = time.process_time(); e2 = PO.make_engine(True, xs, ys); e2.aim(ys, 'plain'); r2 = e2.go(cands=k * C); pcpu = time.process_time() - c0
        p2 = r2['found'] if r2['found'] is not None and ca2_diag.fits(r2['found'], cs) else None
        rows.append(dict(base, arm='FWD+', program=p2, derivation='forward' if p2 else None, cands=k * C, ops=0, cpu=round(pcpu, 3), levels_done=r2['levels_done']))
        return rows


def warm(new_ops=False):
    """Pool initializer: build pools/caches once per worker so the first job's CPU is not inflated."""
    pulsar.profile('accelerated')
    with installed(A3), higher_installed(HIGHER_OPS):
        if new_ops:
            with installed(NEW_OPS): e = PO.make_engine(True, [[1, 2], [3]], [1, 3]); e.aim([1, 3], 'plain'); e.go(cands=2000)
        else: e = PO.make_engine(True, [[1, 2], [3]], [1, 3]); e.aim([1, 3], 'plain'); e.go(cands=2000)


def hash_slot(slot):  # deterministic across processes (str hash is salted)
    return sum((i + 1) * ord(ch) for i, ch in enumerate(dump(list(slot)))) % 100003


def classify_rows(R):
    with installed(A3), higher_installed(HIGHER_OPS):
        dec = {}
        for r in R:
            op, ins, o, form, j = r['slot']
            if r['program'] is None: r['domain_fraction'] = None; continue
            if form == 'decompose': dec.setdefault((r['arm'], r['seed'], op), {})[j] = r; continue
            r['domain_fraction'], r['domain_points'] = classify(tuple(r['slot']), r['program'])
        for (arm, seed, op), ws in dec.items():
            if 0 in ws and 1 in ws:
                f, t = classify_pair(op, tuple(ws[0]['slot'][1]), ws[0]['program'], ws[1]['program'])
                for w in ws.values(): w['domain_fraction'], w['domain_points'] = f, t
            else:
                for w in ws.values(): w['domain_fraction'] = None; w['unpaired'] = True
    for r in R: r['class'] = cls(r.get('domain_fraction'))


def machine_load():
    try:
        o = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average'],
                           capture_output=True, text=True, timeout=30).stdout.strip()
        return float(o)
    except Exception: return None


def discover(out, C, O, k, seeds, workers, only):
    d = Path(out); d.mkdir(parents=True, exist_ok=True); S = slots(only)
    jobs = [(s, sd, C, O, k) for sd in seeds for s in S]; random.Random(5).shuffle(jobs)
    load0 = machine_load(); t0 = time.perf_counter(); R = []
    with Pool(workers, initializer=warm) as p:
        for rows in p.imap_unordered(disc_job, jobs, chunksize=1): R += rows
    load1 = machine_load(); classify_rows(R)
    R.sort(key=lambda r: (r['slot'][0], r['slot'][3], r['slot'][4], r['seed'], r['arm']))
    meta = {'cands': C, 'ops': O, 'k_fwd_plus': k, 'seeds': seeds, 'slots': len(S), 'workers': workers, 'wall': round(time.perf_counter() - t0, 1),
            'cpu_load_percent': {'start': load0, 'end': load1}, 'witness_archive': str(WDIR.relative_to(ROOT)),
            'stamp': pulsar.stamp(budget={'forward_cands': C, 'backward_ops': O, 'fwd_plus_cands': k * C})}
    (d / 'discovery.json').write_text(json.dumps({'meta': meta, 'rows': R}, indent=1), encoding='utf-8')
    return disc_summary(out)


def disc_summary(out):
    D = json.loads((Path(out) / 'discovery.json').read_text(encoding='utf-8')); R = D['rows']; arms = ['FWD', 'FWD+', 'COSMOS', 'HAND', 'SHAM']
    S = {}
    for a in arms:
        A = [r for r in R if r['arm'] == a]; n = max(1, len(A))
        s = {'instances': len(A), **{c: sum(r['class'] == c for r in A) for c in ('certified', 'partial', 'rejected', 'none')},
             'mean_cpu': round(sum(r.get('cpu', 0) for r in A) / n, 3), 'mean_ops': round(sum(r.get('ops', 0) for r in A) / n),
             'false_on_inexpressible': sum(r['class'] in ('certified', 'partial') for r in A if (r['slot'][0], r['slot'][3], r['slot'][4]) in INEXPRESSIBLE)}
        for t in 'EMH': s[f'certified_{t}'] = sum(r['class'] == 'certified' for r in A if TIER[r['slot'][0]] == t)
        s['derivation_of_certified'] = {l: sum(r['class'] == 'certified' and r.get('derivation') == l for r in A) for l in ('forward', 'single', 'composed')}
        s['slots_certified_any_seed'] = len({(r['slot'][0], r['slot'][3], r['slot'][4]) for r in A if r['class'] == 'certified'})
        S[a] = s
    by = {}
    for r in R: by.setdefault((r['slot'][0], r['slot'][3], r['slot'][4], r['seed']), {})[r['arm']] = r
    P = {}
    for a in ('COSMOS', 'HAND', 'SHAM', 'FWD+'):
        P[f'{a}-FWD'] = {'gained': sum(v[a]['class'] == 'certified' and v['FWD']['class'] != 'certified' for v in by.values()),
                         'lost': sum(v['FWD']['class'] == 'certified' and v[a]['class'] != 'certified' for v in by.values())}
    P['COSMOS-FWD+'] = {'gained': sum(v['COSMOS']['class'] == 'certified' and v['FWD+']['class'] != 'certified' for v in by.values()),
                        'lost': sum(v['FWD+']['class'] == 'certified' and v['COSMOS']['class'] != 'certified' for v in by.values())}
    P['COSMOS-HAND'] = {'gained': sum(v['COSMOS']['class'] == 'certified' and v['HAND']['class'] != 'certified' for v in by.values()),
                        'lost': sum(v['HAND']['class'] == 'certified' and v['COSMOS']['class'] != 'certified' for v in by.values())}
    table = {}
    for (op, form, j, sd), v in sorted(by.items()):
        key = f'{op}/{form}/{j}'
        table.setdefault(key, {a: [] for a in arms})
        for a in arms: table[key][a].append(v[a]['class'][0].upper() + ('' if v[a]['class'] != 'certified' else (v[a].get('derivation') or 'f')[0]))
    res = {'meta': D['meta'], 'arms': S, 'paired_certified': P, 'per_slot': {k: {a: ' '.join(v) for a, v in t.items()} for k, t in table.items()}}
    (Path(out) / 'discovery_summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({'arms': S, 'paired_certified': P}, indent=1))
    for k_, t in res['per_slot'].items(): print(f'{k_:28s}', ' | '.join(f'{a}:{t[a]}' for a in arms))
    return res


# ------------------------------------------------------------------------------------------------ downstream
ORACLE_PROGS = {  # human-written correct witnesses for the NEW ops (deployment ceiling only; never seen by discovery)
    ('d_duphead', 'inverse', 0): lambda y: y[1:], ('d_plus7', 'inverse', 0): lambda y: y - 7,
    ('d_rotl', 'inverse', 0): lambda y: y[-1:] + y[:-1], ('d_revtail', 'inverse', 0): lambda y: y[:1] + y[1:][::-1],
    ('d_plus13', 'inverse', 0): lambda y: y - 13, ('d_swapends', 'inverse', 0): lambda y: y[-1:] + y[1:-1] + y[:1],
    ('d_rotl2', 'inverse', 0): lambda y: y[-2:] + y[:-2],
    ('d_wrap', 'decompose', None): (lambda y: y[0], lambda y: y[1:-1]),
    ('d_ins1', 'decompose', None): (lambda y: y[:1] + y[2:], lambda y: y[1]),
    ('d_lin', 'one-sided', 0): lambda z: z[0] - z[1] - 7, ('d_lin', 'one-sided', 1): lambda z: z[0] - z[1] - 7,
    ('d_diff2', 'one-sided', 1): lambda z: 2 * z[1] - z[0]}


def oracle_W():
    out = []
    for (op, form, j), f in ORACLE_PROGS.items():
        ins, o, _ = NEW_OPS[op]; w = {'op': op, 'ins': ins, 'out': o, 'form': form, 'arg': j}
        if form == 'decompose': w['programs'] = tuple(PP._safe(g) for g in f)
        else: w['program'] = PP._safe(f)
        out.append(w)
    return out


def best_new(R, arm):
    """Per slot, the first certified program over seeds, else the first partial; decompose kept as pairs."""
    pick = {}
    for r in sorted((r for r in R if r['arm'] == arm), key=lambda r: r['seed']):
        if r['class'] not in ('certified', 'partial'): continue
        key = (r['slot'][0], r['slot'][3], r['slot'][4]); rank = 0 if r['class'] == 'certified' else 1
        if key not in pick or rank < pick[key][0]: pick[key] = (rank, r)
    out = []; dec = {}
    for (op, form, j), (_, r) in pick.items():
        if form == 'decompose': dec.setdefault(op, {})[j] = r; continue
        out.append({'op': op, 'form': form, 'arg': j, 'program': r['program'], 'class': r['class']})
    for op, v in dec.items():
        if 0 in v and 1 in v and v[0]['seed'] == v[1]['seed']:  # a decompose pair is certified jointly, so keep a matched pair
            out.append({'op': op, 'form': 'decompose', 'arg': None, 'programs': [v[0]['program'], v[1]['program']], 'class': v[0]['class']})
        elif 0 in v and 1 in v:
            out.append({'op': op, 'form': 'decompose', 'arg': None, 'programs': [v[0]['program'], v[1]['program']], 'class': 'mixed-seed'})
    return out


def as_gen1(ws):
    out = []
    for w in ws:
        ins, o, _ = NEW_OPS[w['op']]; g = {'op': w['op'], 'ins': ins, 'out': o, 'form': w['form'], 'arg': w['arg']}
        if w['form'] == 'decompose': g['programs'] = tuple(P1.compile_prog(p) for p in w['programs'])
        else: g['program'] = P1.compile_prog(w['program'])
        out.append(g)
    return out


def gen_tasks(n_per_op, seed=777, sizes=(3, 4, 5)):
    """f(P(x)) / f(P1(x), P2(x)); P random well-typed base programs on a list input (3-5 nodes)."""
    rng = random.Random(seed); probe = ca2_diag.inputs(random.Random(seed + 1), 12); out = []
    with installed(A3), higher_installed(HIGHER_OPS):  # sub-programs over base + A3 only
        def sub(kind):
            for _ in range(500):
                p = sham_program(rng, 'list', rng.choice(list(sizes)))
                try:
                    if p is not None and infer(p, 'list', {}) == kind: return p
                except ERR: pass
            return None
        for op, (ins, o, _) in NEW_OPS.items():
            got = 0; tries = 0
            while got < n_per_op and tries < 2000:
                tries += 1; args = [sub(k) for k in ins]
                if any(a is None for a in args): continue
                p = [op] + args
                with installed(NEW_OPS):
                    if not ca2_diag.behaves(p, probe, o): continue
                    m = ca2_diag.make_task(f'{op}:{got}', p, rng)
                if m: out.append(dict(m, op=op, family=op)); got += 1
    return out


DOWN_ARMS = ['BASE', 'FWD', 'FWD+', 'COSMOS', 'HAND', 'SHAM', 'ORACLE']


def down_job(a):
    task, C, O, NEW = a; pulsar.profile('accelerated')  # noqa
    with installed(A3), installed(NEW_OPS), higher_installed(HIGHER_OPS):
        base_W = PP.cosmos_W(WDIR, False)
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        e = PO.make_engine(True, xs, ys); e.aim(ys, 'plain'); res = e.go(cands=C)
        b = {'task': task['id'], 'op': task['op'], 'reference_size': size(task['reference'])}
        if res['found'] is not None: return [dict(b, arm='FORWARD', valid=ca2_diag.fits(res['found'], task['hidden']))]
        tab, nums, lists = P0.build_table(e); rows = []
        for arm in DOWN_ARMS:
            W = base_W + (oracle_W() if arm == 'ORACLE' else (as_gen1(NEW[arm]) if arm != 'BASE' else []))
            B = TagGen(tab, nums, lists, O, W); cand, how = B.run(ys, 3)
            vis = cand is not None and ca2_diag.fits(cand, task['cases']); st = B.steps(cand) if vis else []
            rows.append(dict(b, arm=arm, returned=cand is not None, visible=vis, valid=vis and ca2_diag.fits(cand, task['hidden']),
                             end=how, ops=B.ops, used_new=any(s in NEW_OPS for s in st), witness_ops=st, program=cand if vis else None))
        return rows


def downstream(out, C, O, n, workers, sizes=(3, 4, 5), tag=''):
    d = Path(out); D = json.loads((d / 'discovery.json').read_text(encoding='utf-8')); R = D['rows']
    NEW = {a: best_new(R, a) for a in DOWN_ARMS if a not in ('BASE', 'ORACLE')}
    ts = gen_tasks(n, sizes=sizes); load0 = machine_load(); t0 = time.perf_counter(); rows = []
    with Pool(workers, initializer=warm, initargs=(True,)) as p:
        for rr in p.imap_unordered(down_job, [(t, C, O, NEW) for t in ts], chunksize=1): rows += rr
    meta = {'cands': C, 'ops': O, 'tasks': len(ts), 'per_op': n, 'sub_program_sizes': list(sizes), 'workers': workers, 'wall': round(time.perf_counter() - t0, 1),
            'cpu_load_percent': {'start': load0, 'end': machine_load()}, 'new_witnesses': NEW,
            'stamp': pulsar.stamp(budget={'forward_cands': C, 'backward_ops': O})}
    (d / f'downstream{tag}.json').write_text(json.dumps({'meta': meta, 'rows': rows}, indent=1), encoding='utf-8')
    return down_summary(out, tag)


def down_summary(out, tag=''):
    D = json.loads((Path(out) / f'downstream{tag}.json').read_text(encoding='utf-8')); rows = D['rows']
    fwd = [r for r in rows if r['arm'] == 'FORWARD']; by = {}
    for r in rows:
        if r['arm'] != 'FORWARD': by.setdefault(r['task'], {})[r['arm']] = r
    S = {'tasks': D['meta']['tasks'], 'forward_valid': sum(r['valid'] for r in fwd), 'forward_solved': len(fwd), 'need_backward': len(by)}
    A = {}
    for a in DOWN_ARMS:
        V = [v[a] for v in by.values()]
        A[a] = {'valid_total': S['forward_valid'] + sum(r['valid'] for r in V), 'valid_backward': sum(r['valid'] for r in V),
                'valid_using_new': sum(r['valid'] and r['used_new'] for r in V),
                'gained_vs_BASE': sum(v[a]['valid'] and not v['BASE']['valid'] for v in by.values()),
                'lost_vs_BASE': sum(v['BASE']['valid'] and not v[a]['valid'] for v in by.values()),
                'per_op_backward_valid': {op: sum(v[a]['valid'] for v in by.values() if v[a]['op'] == op) for op in NEW_OPS}}
    A['new_witness_counts'] = {a: len(v) for a, v in D['meta']['new_witnesses'].items()}
    res = {'overall': S, 'arms': A}
    (Path(out) / f'downstream{tag}_summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res, indent=1)); return res


def main(argv):
    pulsar.profile('accelerated')  # so the parent's provenance stamp names the workers' profile
    opt = lambda k, dflt: argv[argv.index(k) + 1] if k in argv else dflt
    if argv[1] == 'discover':
        only = opt('--only', None)
        return discover(argv[2], int(opt('--cands', 20000)), int(opt('--ops', 200000)), int(opt('--k', 4)),
                        [int(s) for s in opt('--seeds', '0,1,2').split(',')], min(6, int(opt('--workers', 6))), only.split(',') if only else None)
    if argv[1] == 'downstream':
        return downstream(argv[2], int(opt('--cands', 20000)), int(opt('--ops', 200000)), int(opt('--tasks', 8)), min(6, int(opt('--workers', 6))),
                          tuple(int(x) for x in opt('--sizes', '3,4,5').split(',')), opt('--tag', ''))
    if argv[1] == 'summary':
        disc_summary(argv[2])
        if (Path(argv[2]) / 'downstream.json').exists(): down_summary(argv[2])


if __name__ == '__main__':
    main(sys.argv)
