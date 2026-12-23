"""OUROBOROS v0 development round 2 (design: docs/OURO_DEV2_DESIGN.md, committed at a31d8f6 before this runner existed).

Operators are SAMPLED from six family grammars (seed 2026, 4 per family) and substituted for PROP-1B's operator table
(prop1b_discover.NEW_OPS); PROP-1B's discovery machinery is otherwise unchanged, except arm D = forward search with the
CPU budget equal to B's measured CPU for that instance (Astra). Downstream: deterministic proxy of the frozen deployment.

  python examples/ouro_dev2.py run OUT [--workers 11]
  python examples/ouro_dev2.py summary OUT
"""
import json
import math
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import backward, pulsar, search  # noqa: E402
from exnihilo import witnesses as W  # noqa: E402
from exnihilo.cosmos import dump, infer  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.memory import sham_program  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import prop0_bidir as P0  # noqa: E402
import prop1_parity as PP  # noqa: E402
import prop1b_discover as B1  # noqa: E402
import pulsar_ob1 as PO  # noqa: E402
import sel0_selection as S0  # noqa: E402

SEED = 2026
C_CANDS, O_OPS, DOWN_OPS = 20_000, 200_000, 200_000
SAMPLE_SEEDS = (0, 1, 2)


# ------------------------------------------------------------------------------------------------ grammars
def _lst(x, n=0):
    if not isinstance(x, list) or len(x) < n: raise ValueError('domain')
    return x


def _num(*v):
    for a in v:
        if isinstance(a, bool) or not isinstance(a, int): raise TypeError('number')


STEPS = {  # name: (forward, inverse, minimum length)
    'rev': (lambda x: x[::-1], lambda y: y[::-1], 0),
    'rotl': (lambda x: x[1:] + x[:1], lambda y: y[-1:] + y[:-1], 1),
    'rotr': (lambda x: x[-1:] + x[:-1], lambda y: y[1:] + y[:1], 1),
    'swapends': (lambda x: x[-1:] + x[1:-1] + x[:1], lambda y: y[-1:] + y[1:-1] + y[:1], 2),
    'revtail': (lambda x: x[:1] + x[1:][::-1], lambda y: y[:1] + y[1:][::-1], 1),
    'rotl2': (lambda x: x[2:] + x[:2], lambda y: y[-2:] + y[:-2], 2)}


def compose(names):
    def f(x):
        _lst(x)
        for s in names: _lst(x, STEPS[s][2]); x = STEPS[s][0](x)
        return x
    def inv(y):
        _lst(y)
        for s in reversed(names): _lst(y, STEPS[s][2]); y = STEPS[s][1](y)
        return y
    return f, inv


def sample_ops():
    rng = random.Random(SEED); ops = {}; oracle = {}; family = {}; idx = [0]
    def add(fam, ins, out, f, orc):
        name = f'd_o{idx[0]:02d}'; idx[0] += 1; ops[name] = (ins, out, f); oracle[name] = orc; family[name] = fam
    steps = list(STEPS)
    for _ in range(4):  # F1 compositional bijections
        names = [rng.choice(steps) for _ in range(rng.choice([2, 3]))]; f, inv = compose(names)
        add('F1', ('list',), 'list', f, {('inverse', 0): inv})
    E = {'prepend': (lambda n, x: [n] + x, lambda y: y[0], lambda y: y[1:], 0), 'append': (lambda n, x: x + [n], lambda y: y[-1], lambda y: y[:-1], 0),
         'wrap': (lambda n, x: [n] + x + [n], lambda y: y[0], lambda y: y[1:-1], 0), 'ins1': (lambda n, x: x[:1] + [n] + x[1:], lambda y: y[1], lambda y: y[:1] + y[2:], 1)}
    for _ in range(4):  # F2 nested structural encodings
        e = rng.choice(list(E)); t = rng.choice(steps); (ef, nf, xf, mn), (tf, ti) = E[e], compose([t])
        def f(n, x, ef=ef, tf=tf, mn=mn): _num(n); _lst(x, mn); return ef(n, tf(x))
        add('F2', ('number', 'list'), 'list', f, {('decompose', None): (lambda y, nf=nf: nf(_lst(y, 1)), lambda y, xf=xf, ti=ti: ti(xf(_lst(y, 1)))),
                                                    ('one-sided', 0): lambda z, nf=nf: nf(_lst(z[0], 1)), ('one-sided', 1): lambda z, xf=xf, ti=ti: ti(xf(_lst(z[0], 1)))})
    for _ in range(4):  # F3 coupled arithmetic
        p = rng.choice([1, 2]); q = rng.choice([1, -1, 2]); k = rng.choice([v for v in range(-9, 10) if v])
        def f(a, b, p=p, q=q, k=k): _num(a, b); return p * a + q * b + k
        def r0(z, p=p, q=q, k=k):
            v = z[0] - q * z[1] - k
            if v % p: raise ValueError('not integral')
            return v // p
        def r1(z, p=p, q=q, k=k):
            v = z[0] - p * z[1] - k
            if v % q: raise ValueError('not integral')
            return v // q
        add('F3', ('number', 'number'), 'number', f, {('one-sided', 0): r0, ('one-sided', 1): r1})
    for _ in range(4):  # F4 mixed numeric/structural
        k = rng.choice([v for v in range(-9, 10) if v]); t = rng.choice(steps); tf, ti = compose([t])
        def f(x, k=k, tf=tf): _lst(x, 1); _num(x[0]); return [x[0] + k] + tf(x[1:])
        add('F4', ('list',), 'list', f, {('inverse', 0): lambda y, k=k, ti=ti: [_lst(y, 1)[0] - k] + ti(y[1:])})
    for i in range(4):  # F5 conditionally invertible
        if i % 2 == 0:
            k = rng.choice([v for v in range(-9, 10) if v])
            def f(a, b, k=k): _num(a, b); return 2 * a + b + k
            def r0(z, k=k):
                v = z[0] - z[1] - k
                if v % 2: raise ValueError('parity')
                return v // 2
            add('F5', ('number', 'number'), 'number', f, {('one-sided', 0): r0, ('one-sided', 1): lambda z, k=k: z[0] - 2 * z[1] - k})
        else:
            t = rng.choice(steps); tf, ti = compose([t])
            def f(x, tf=tf): _lst(x); return tf(x) + [sum(v for v in x if isinstance(v, int))]
            add('F5', ('list',), 'list', f, {('inverse', 0): lambda y, ti=ti: ti(_lst(y, 1)[:-1])})
    for i in range(4):  # F6 non-invertible controls (no oracle)
        t = rng.choice(steps); tf, _ = compose([t])
        if i % 3 == 0:
            def f(x, tf=tf): _lst(x); return sorted(v for v in tf(x))
            add('F6', ('list',), 'list', f, {})
        elif i % 3 == 1:
            k = rng.choice([v for v in range(-9, 10) if v])
            def f(a, b, k=k): _num(a, b); return max(a, b) + k
            add('F6', ('number', 'number'), 'number', f, {})
        else:
            def f(x, tf=tf): _lst(x); y = tf(x); return [v for j, v in enumerate(y) if v not in y[:j]]
            add('F6', ('list',), 'list', f, {})
    return ops, oracle, family


OPS, ORACLE, FAMILY = sample_ops()
B1.NEW_OPS.clear(); B1.NEW_OPS.update(OPS)  # PROP-1B's machinery now addresses the sampled operators


# ------------------------------------------------------------------------------------------------ discovery
def disc_job(a):
    slot, seed = a; pulsar.profile('accelerated')
    with installed(A3), higher_installed(HIGHER_OPS):
        cs = B1.samples(slot, random.Random(1000 * seed + B1.hash_slot(slot)))
        base = {'slot': list(slot), 'seed': seed, 'samples': len(cs)}
        if len(cs) < 5: return [dict(base, arm=x, program=None, cpu=0.0, reason='too few samples') for x in ('FWD', 'COSMOS', 'SHAM', 'D')]
        xs = [c['input'] for c in cs]; ys = [c['output'] for c in cs]
        c0 = time.process_time(); e = PO.make_engine(True, xs, ys); e.aim(ys, 'plain'); res = e.go(cands=C_CANDS)
        fcpu = time.process_time() - c0; fprog = res['found'] if res['found'] is not None and ca2_diag.fits(res['found'], cs) else None
        rows = [dict(base, arm='FWD', program=fprog, derivation='forward' if fprog else None, cpu=round(fcpu, 3))]
        Ws = B1.witness_sets(); tab = None; cosmos_cpu = fcpu
        for arm in ('COSMOS', 'SHAM'):
            if fprog is not None: rows.append(dict(rows[0], arm=arm)); continue
            if tab is None:
                c1 = time.process_time(); tab, nums, lists = P0.build_table(e); tcpu = time.process_time() - c1
            c1 = time.process_time(); Bk = B1.TagGen(tab, nums, lists, O_OPS, Ws[arm]); cand, how = Bk.run(ys, 3); bcpu = time.process_time() - c1
            ok = cand is not None and ca2_diag.fits(cand, cs)
            if ok: cand = Bk.prune(cand, cs)
            cpu = fcpu + tcpu + bcpu
            if arm == 'COSMOS': cosmos_cpu = cpu
            rows.append(dict(base, arm=arm, program=cand if ok else None, derivation=B1.label(Bk.steps(cand)) if ok else None,
                             witness_ops=Bk.steps(cand) if ok else None, ops=Bk.ops, cpu=round(cpu, 3)))
        if fprog is not None: rows.append(dict(rows[0], arm='D'))
        else:  # D: forward only with B's measured CPU (fresh engine)
            c0 = time.process_time(); e2 = PO.make_engine(True, xs, ys); e2.aim(ys, 'plain'); r2 = e2.go(cpu=cosmos_cpu); dcpu = time.process_time() - c0
            p2 = r2['found'] if r2['found'] is not None and ca2_diag.fits(r2['found'], cs) else None
            rows.append(dict(base, arm='D', program=p2, derivation='forward' if p2 else None, cpu=round(dcpu, 3), cpu_target=round(cosmos_cpu, 3)))
        return rows


# ------------------------------------------------------------------------------------------------ downstream
def gen_deep(n_per_op, seed=792):
    rng = random.Random(seed); probe = ca2_diag.inputs(random.Random(seed + 1), 12); out = []
    with installed(A3), higher_installed(HIGHER_OPS):
        def sub(kind, sizes):
            for _ in range(500):
                p = sham_program(rng, 'list', rng.choice(sizes))
                try:
                    if p is not None and infer(p, 'list', {}) == kind: return p
                except B1.ERR: pass
            return None
        for op, (ins, o, _) in OPS.items():
            got = 0; tries = 0
            while got < n_per_op and tries < 3000:
                tries += 1; args = [sub(k, (3, 4)) for k in ins]
                if any(a is None for a in args): continue
                core = [op] + args; w = rng.choice(['none', 'reverse', 'prepend', 'add'])
                if w == 'reverse' and o == 'list': p = ['reverse', core]
                elif w == 'prepend' and o == 'list': p = ['d_cons', sub('number', (2,)), core]
                elif w == 'add' and o == 'number': p = ['add', core, sub('number', (2,))]
                else: p = core
                if any(x is None for x in p[1:] if not isinstance(x, list) or True) and None in p: continue
                with installed(OPS):
                    if not ca2_diag.behaves(p, probe, o): continue
                    m = ca2_diag.make_task(f'{op}:deep{got}', p, rng)
                if m: out.append(dict(m, op=op, family=FAMILY[op], dist='deep')); got += 1
    return out


def first_generation():
    with W.substrate():
        return [backward.runtime(c['capability_id'], c['implementation']) for c in W.load_archive()]


def oracle_gen1():
    out = []
    for op, orc in ORACLE.items():
        ins, o, _ = OPS[op]
        for (form, j), fn in orc.items():
            w = {'op': op, 'ins': ins, 'out': o, 'form': form, 'arg': j, 'id': f'F:{op}:{form}:{j}', 'certified': True}
            if form == 'decompose': w['programs'] = tuple(PP._safe(g) for g in fn)
            else: w['program'] = PP._safe(fn)
            out.append(w)
    return out


def second_generation(R):
    sets = {}
    with installed(A3), higher_installed(HIGHER_OPS):
        for arm, src in (('B', 'COSMOS'), ('C', 'FWD'), ('D', 'D'), ('E', 'SHAM')):
            ws = [w for w in B1.best_new(R, src) if w['class'] == 'certified']
            sets[arm] = [dict(g, id=f'{arm}:{g["op"]}:{g["form"]}:{g["arg"]}', certified=True) for g in B1.as_gen1(ws)]
        key = lambda w: (w['op'], w['form'], w['arg'])
        other = {key(w) for w in sets['C'] + sets['D']}
        sets['BO'] = [w for w in sets['B'] if key(w) not in other]
    return sets


def down_job(a):
    task, sec_raw = a; pulsar.profile('accelerated')
    first = first_generation(); sec = second_generation(sec_raw)
    arms = {'A': first, 'B': first + sec['B'], 'C': first + sec['C'], 'D': first + sec['D'], 'E': first + sec['E'],
            'F': first + oracle_gen1(), 'G': sec['B'], 'A+BO': first + sec['BO']}
    with installed(OPS), W.substrate():
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        c0 = time.process_time(); e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.run(60.0, max_level=3); fcpu = time.process_time() - c0
        fwd = next((t['program'] for t in e.trials if ca2_diag.fits(t['program'], task['cases'])), None)
        base = {'task': task['id'], 'dist': task['dist'], 'op': task.get('op'), 'family': task.get('family'), 'forward_valid': fwd is not None and ca2_diag.fits(fwd, task['hidden'])}
        if fwd is not None: return [dict(base, arm=x, valid=base['forward_valid'], how='forward', cpu=round(fcpu, 3)) for x in arms]
        tab, nums, lists = backward.build_table(e); rows = []
        for arm, ws in arms.items():
            c1 = time.process_time()
            E = backward.Selective(tab, nums, lists, ws, ops=DOWN_OPS, progressive=False, index=True)
            (cand, path), how = E.run(ys, 3)
            vis = cand is not None and ca2_diag.fits(cand, task['cases'])
            rows.append(dict(base, arm=arm, valid=vis and ca2_diag.fits(cand, task['hidden']), visible=vis, how='backward' if vis else how,
                             ops=E.ops, cpu=round(fcpu + time.process_time() - c1, 3)))
        return rows


def run(out, workers):
    d = Path(out); d.mkdir(parents=True, exist_ok=True); t0 = time.perf_counter(); load0 = B1.machine_load()
    S = B1.slots(); jobs = [(s, sd) for s in S for sd in SAMPLE_SEEDS]
    with Pool(workers, initializer=B1.warm, initargs=(True,)) as p: R = [r for rr in p.imap_unordered(disc_job, jobs, chunksize=1) for r in rr]
    B1.classify_rows(R)
    (d / 'discovery.json').write_text(json.dumps({'ops': {k: {'ins': v[0], 'out': v[1], 'family': FAMILY[k]} for k, v in OPS.items()}, 'rows': R}, indent=1), encoding='utf-8')
    ts = gen_deep(8) + [dict(t, dist='ordinary') for t in S0.tasks_ca2((4,))]
    with Pool(workers, initializer=B1.warm, initargs=(True,)) as p: rows = [r for rr in p.imap_unordered(down_job, [(t, R) for t in ts], chunksize=1) for r in rr]
    (d / 'downstream.json').write_text(json.dumps({'rows': rows}, indent=1), encoding='utf-8')
    pulsar.profile('accelerated')
    meta = {'workers': workers, 'wall': round(time.perf_counter() - t0, 1), 'cpu_load_percent_start_end': [load0, B1.machine_load()],
            'stamp': pulsar.stamp(budget={'discovery_cands': C_CANDS, 'discovery_ops': O_OPS, 'down_ops': DOWN_OPS})}
    (d / 'meta.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    return summary(out)


def summary(out):
    d = Path(out); D = json.loads((d / 'discovery.json').read_text(encoding='utf-8')); R = D['rows']
    rows = json.loads((d / 'downstream.json').read_text(encoding='utf-8'))['rows']
    acq = {}
    for arm in ('FWD', 'COSMOS', 'SHAM', 'D'):
        A = [r for r in R if r['arm'] == arm]
        acq[arm] = {'certified_instances': sum(r['class'] == 'certified' for r in A), 'cpu': round(sum(r.get('cpu') or 0 for r in A), 1),
                    'per_family': {f: sum(r['class'] == 'certified' and FAMILY[r['slot'][0]] == f for r in A) for f in sorted(set(FAMILY.values()))}}
    inst = len({(dump(r['slot']), r['seed']) for r in R})
    res = {'operators': len(OPS), 'slot_instances': inst, 'acquisition': acq}
    arms = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'A+BO']
    for dist in ('deep', 'ordinary'):
        Rd = [r for r in rows if r['dist'] == dist]; by = {}
        for r in Rd: by.setdefault(r['task'], {})[r['arm']] = r
        need = [t for t, v in by.items() if not v['A']['forward_valid']]
        T = {'tasks': len(by), 'need_backward': len(need), 'valid': {a: sum(v[a]['valid'] for v in by.values()) for a in arms},
             'cpu_per_valid': {a: round(sum(v[a]['cpu'] for v in by.values()) / max(1, sum(v[a]['valid'] for v in by.values())), 3) for a in arms}}
        if dist == 'deep':
            T['H1_oracle_headroom'] = round((T['valid']['F'] - T['valid']['A']) / max(1, len(need)), 3)
            T['H2_B_only_headroom'] = round((T['valid']['A+BO'] - T['valid']['A']) / max(1, len(need)), 3)
            per = {}
            for op in OPS:
                ts = [v for v in by.values() if v['A']['op'] == op]
                per[op] = {'family': FAMILY[op], 'n': len(ts), **{a: sum(v[a]['valid'] for v in ts) for a in ('A', 'B', 'D', 'F')}}
            diffs = [(p['B'] - p['D']) / max(1, p['n']) for p in per.values() if p['n']]
            m = sum(diffs) / len(diffs); sd = math.sqrt(sum((x - m) ** 2 for x in diffs) / max(1, len(diffs) - 1))
            T['per_operator'] = per
            T['B_minus_D_per_operator_mean'] = round(m, 4); T['B_minus_D_between_operator_sd'] = round(sd, 4)
            T['operators_for_80pct_power'] = None if m <= 0 else math.ceil(((1.96 + 0.84) * sd / m) ** 2)
            T['per_family_B_minus_D'] = {f: sum(p['B'] - p['D'] for p in per.values() if p['family'] == f) for f in sorted(set(FAMILY.values()))}
        res[dist] = T
    res['decision_inputs'] = {'H1_pass': res['deep']['H1_oracle_headroom'] >= 0.15, 'H2_pass': res['deep']['H2_B_only_headroom'] >= 0.05,
                              'B_minus_D_dev': res['deep']['valid']['B'] - res['deep']['valid']['D']}
    (d / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res, indent=1)); return res


def main(argv):
    opt = lambda k, dflt: argv[argv.index(k) + 1] if k in argv else dflt
    if argv[1] == 'summary': return summary(argv[2])
    if argv[1] == 'ops':
        for k, v in OPS.items(): print(k, FAMILY[k], v[0], v[1], sorted(ORACLE[k]))
        return
    run(argv[2], int(opt('--workers', 11)))


if __name__ == '__main__':
    main(sys.argv)
