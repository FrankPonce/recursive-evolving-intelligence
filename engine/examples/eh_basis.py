"""EVENT HORIZON, operator acquisition B (docs/INVENTION_ENGINE.md 24.2 and 24.4): an unsupervised coordinate system
acquired from the organism's own observations, on EH2's poly environment. DEVELOPMENT ONLY (DEV part of the pools).

1. Observations: inputs and outputs of the acquisition tasks' cases (the values EH2-A already allows acquisition to
   see). No hidden reference, no latent coefficient, no judging task.
2. Basis functions: unary integer programs of position i built from {i, 1, 2, 3, +, -, *, //}, up to 9 nodes
   (taught grammar; the choice among them is the organism's). De-duplicated by values on positions 0..NP-1.
3. Selection: among candidates inside the span of the observations, a linearly independent set spanning it with the
   least total description length: program bits of the basis + coordinate bits of every observation (residual 0,
   since the set spans the observations exactly). Beam search, counted.
4. The acquired operator: E(x) = exact integer coordinates of x in that basis (Undecodable if x is outside the span or
   the coordinates are not integers), D(z) = the combination. Arithmetic per call recorded (r * NP multiply-adds).
5. Downstream: EH2's deployment path (`eh2a_lib.deploy`, 30 % raw share) on separate DEV evaluation tasks, against RAW,
   ORACLE (EH2's supplied encoder), MONO (the monomial basis given by us), NEWTON and SHIFTED (competing bases of the same span), SHAM (a random integer
   change of basis of the acquired one) and ACQ-OP (the acquired E and D installed as ordinary operators of search).

Usage: python examples/eh_basis.py OUT [--workers 12] [--acq 20] [--eval 20] [--secs 10]
"""
import argparse
import os
import itertools
import json
import math
import random
import sys
import time
from fractions import Fraction
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
import eh2_envs as EV  # noqa: E402
import eh2_pool as P  # noqa: E402
import eh2a_lib as L  # noqa: E402
import eh2a_run as R  # noqa: E402
from eh2_oracle import organism  # noqa: E402

NP = EV.NP; ENV = 'poly'; TRIM = os.environ.get('EH_TRIM', '1') == '1'; SEARCH = os.environ.get('EH_SEARCH', 'beam')
LEAVES = ['i', 1, 2, 3]; OPS = ['+', '-', '*', '//']; MAX_NODES = int(os.environ.get('EH_NODES', 9)); BITS_NODE = math.log2(len(LEAVES) + len(OPS))


# ------------------------------------------------------------------------------------------------ basis candidates
def ev(e, i):
    if e == 'i': return i
    if isinstance(e, int): return e
    op, a, b = e; x, y = ev(a, i), ev(b, i)
    if op == '+': return x + y
    if op == '-': return x - y
    if op == '*': return x * y
    if y == 0: raise ZeroDivisionError
    return x // y


def size(e): return 1 if not isinstance(e, tuple) else 1 + size(e[1]) + size(e[2])


def text(e): return str(e) if not isinstance(e, tuple) else f'({text(e[1])} {e[0]} {text(e[2])})'


def candidates():
    """All programs up to MAX_NODES, kept once per value vector (the smallest program wins). Counted."""
    by_size = {1: list(LEAVES)}; seen = {}; made = 0
    for s in range(1, MAX_NODES + 1, 2):
        if s > 1:
            by_size[s] = []
            for ls in range(1, s - 1, 2):
                for a in by_size[ls]:
                    for b in by_size[s - 1 - ls]:
                        for op in OPS: by_size[s].append((op, a, b))
        for e in by_size[s]:
            made += 1
            try: v = tuple(ev(e, i) for i in range(NP))
            except ZeroDivisionError: continue
            if any(abs(x) > 10 ** 6 for x in v) or len(set(v)) == 1 and v[0] == 0: continue
            if v not in seen: seen[v] = e
        by_size[s] = [e for e in by_size[s] if isinstance(e, (str, int)) or seen.get(_vec(e)) is e]
    return [(list(v), e) for v, e in seen.items()], made


def _vec(e):
    try: return tuple(ev(e, i) for i in range(NP))
    except ZeroDivisionError: return None


# --------------------------------------------------------------------------------------------------- linear algebra
def rref_rank(rows):
    M = [[Fraction(x) for x in r] for r in rows]; rank = 0; cols = len(M[0]) if M else 0
    for c in range(cols):
        p = next((r for r in range(rank, len(M)) if M[r][c] != 0), None)
        if p is None: continue
        M[rank], M[p] = M[p], M[rank]; pv = M[rank][c]; M[rank] = [x / pv for x in M[rank]]
        for r in range(len(M)):
            if r != rank and M[r][c] != 0: f = M[r][c]; M[r] = [a - f * b for a, b in zip(M[r], M[rank])]
        rank += 1
    return rank


def echelon(rows):
    """Reduced row echelon form of the rows' span: list of (pivot column, row with 1 at the pivot and 0 at other pivots)."""
    red = []
    for r in rows:
        v = _reduce(red, r)
        if v is None: continue
        c = next(i for i, x in enumerate(v) if x != 0); pv = v[c]; v = [x / pv for x in v]
        red = [(pc, [a - pr[c] * b for a, b in zip(pr, v)]) if pr[c] != 0 else (pc, pr) for pc, pr in red] + [(c, v)]
    return red


def _reduce(red, x):
    """x minus its projection on the echelon rows (exact); None if x lies in their span."""
    v = [Fraction(a) for a in x]
    for c, row in red:
        if v[c] != 0: f = v[c]; v = [a - f * b for a, b in zip(v, row)]
    return None if all(a == 0 for a in v) else v


def coords(B, x):
    """Exact coordinates of x in the basis B (list of vectors), or None if x is not in its span."""
    k = len(B); A = [[Fraction(B[j][t]) for j in range(k)] + [Fraction(x[t])] for t in range(NP)]
    row = 0; piv = []
    for c in range(k):
        p = next((r for r in range(row, NP) if A[r][c] != 0), None)
        if p is None: return None
        A[row], A[p] = A[p], A[row]; pv = A[row][c]; A[row] = [v / pv for v in A[row]]
        for r in range(NP):
            if r != row and A[r][c] != 0: f = A[r][c]; A[r] = [a - f * b for a, b in zip(A[r], A[row])]
        piv.append(c); row += 1
    if any(A[r][k] != 0 for r in range(row, NP)): return None
    return [A[i][k] for i in range(k)]


def bits(c): return sum(1 + 2 * math.log2(abs(v.numerator) + 1) + 2 * math.log2(v.denominator) for v in c)


# --------------------------------------------------------------------------------------------- the acquired operator
class BasisRep(L.Rep):
    def __init__(self, name, B, family='acquired'):
        self.B = [list(b) for b in B]
        super().__init__(name, self.enc, self.dec, self.dom, f'integer lists of length {NP} in a {len(B)}-dimensional span', family, provenance='acquired')

    def enc(self, x):
        if not isinstance(x, list) or len(x) != NP or not all(isinstance(v, int) for v in x): raise EV.Undecodable
        c = coords(self.B, x)
        if c is None or any(v.denominator != 1 for v in c): raise EV.Undecodable
        out = [int(v) for v in c]
        while TRIM and len(out) > 1 and out[-1] == 0: out.pop()         # taught convention, as EH2's oracle: trim trailing zeros
        return out

    def dec(self, z):
        if not isinstance(z, list) or not 1 <= len(z) <= len(self.B) or not all(isinstance(v, int) for v in z): raise EV.Undecodable
        z = z + [0] * (len(self.B) - len(z))
        return [sum(z[j] * self.B[j][t] for j in range(len(self.B))) for t in range(NP)]

    def dom(self, x):
        try: self.enc(x); return True
        except EV.Undecodable: return False


def select_basis(obs, cands, beam=300, sample=80):
    """Least total description length over independent spanning sets of in-span candidates (beam search). Counted."""
    # Span tests reduce against a precomputed echelon form: the same answers as rref_rank(rows + [v]), far fewer operations.
    red = echelon(obs); r = len(red); inspan = [(v, e) for v, e in cands if _reduce(red, v) is None]
    inspan.sort(key=lambda ve: (size(ve[1]), text(ve[1]))); work = {'span_checks': len(cands), 'sets_scored': 0}
    beams = [([], 0.0)]
    for _ in range(r):
        nxt = []
        for S, _ in beams:
            redS = echelon([inspan[i][0] for i in S])
            for j, (v, e) in enumerate(inspan):
                if S and j <= S[-1]: continue
                if _reduce(redS, v) is None: continue
                T = S + [j]; pb = sum(size(inspan[i][1]) for i in T) * BITS_NODE
                nxt.append((T, pb))
        nxt.sort(key=lambda t: (t[1], t[0])); beams = nxt[:beam]
    best = None; samp = obs[:: max(1, len(obs) // sample)]
    scored = []
    for S, pb in beams:
        B = [inspan[i][0] for i in S]; work['sets_scored'] += 1; t = pb; ok = True
        for x in samp:
            c = coords(B, x)
            if c is None: ok = False; break
            t += bits(c)
        if ok: scored.append((t, S, pb))
    scored.sort(key=lambda z: z[0])
    for _, S, pb in scored[:5]:                                         # full description length for the five best
        B = [inspan[i][0] for i in S]; tot = pb; ok = True
        for x in obs:
            c = coords(B, x)
            if c is None: ok = False; break
            tot += bits(c)
        if ok and (best is None or tot < best[0]): best = (tot, S, pb)
    tot, S, pb = best
    if SEARCH == 'exchange': S, tot, pb = exchange(obs, inspan, S, work)
    return {'rank': r, 'in_span': len(inspan), 'basis': [text(inspan[i][1]) for i in S], 'vectors': [inspan[i][0] for i in S],
            'bits_total': round(tot, 1), 'bits_basis_programs': round(pb, 1), 'work': work}


def _float_bits(B, obs):
    """Screening score over ALL observations: float least squares; a coordinate within 1e-6 of an integer is charged as
    that integer, any other as 24 bits (a non-integer needs a denominator). None if B is singular or misses x."""
    k = len(B); A = [[sum(B[i][t] * B[j][t] for t in range(NP)) for j in range(k)] for i in range(k)]
    inv = [[float(i == j) for j in range(k)] for i in range(k)]
    for c in range(k):
        p = max(range(c, k), key=lambda r: abs(A[r][c]))
        if abs(A[p][c]) < 1e-9: return None
        A[c], A[p] = A[p], A[c]; inv[c], inv[p] = inv[p], inv[c]; pv = A[c][c]
        A[c] = [v / pv for v in A[c]]; inv[c] = [v / pv for v in inv[c]]
        for r in range(k):
            if r != c and A[r][c] != 0: f = A[r][c]; A[r] = [a - f * b for a, b in zip(A[r], A[c])]; inv[r] = [a - f * b for a, b in zip(inv[r], inv[c])]
    t = 0.0
    for x in obs:
        bx = [sum(B[i][u] * x[u] for u in range(NP)) for i in range(k)]; c = [sum(inv[i][j] * bx[j] for j in range(k)) for i in range(k)]
        if max(abs(sum(c[i] * B[i][u] for i in range(k)) - x[u]) for u in range(NP)) > 1e-6: return None
        t += sum(1 + 2 * math.log2(abs(round(v)) + 1) if abs(v - round(v)) < 1e-6 else 24.0 for v in c)
    return t


def exchange(obs, inspan, S, work, max_passes=6):
    """Local search on the full description length over ALL observations: replace one member at a time by any in-span
    candidate when the total (program bits + coordinate bits) falls; a float screen ranks swaps and the best one is
    confirmed with exact rational coordinates before it is accepted. Counted. (Revision after DEV run 4, 24.6: a fixed
    sample of 40 observations contained no degree-5 case and hid the better basis.)"""
    def exact(T):
        B = [inspan[i][0] for i in T]; t = sum(size(inspan[i][1]) for i in T) * BITS_NODE
        for x in obs:
            c = coords(B, x); work['coordinate_solves'] = work.get('coordinate_solves', 0) + 1
            if c is None: return None
            t += bits(c)
        return t
    def screen(T):
        work['float_screens'] = work.get('float_screens', 0) + 1
        v = _float_bits([inspan[i][0] for i in T], obs)
        return None if v is None else v + sum(size(inspan[i][1]) for i in T) * BITS_NODE
    cur = list(S); best = exact(cur); work['passes'] = 0
    for _ in range(max_passes):
        work['passes'] += 1; improved = False
        for pos in range(len(cur)):
            cand = []
            for j in range(len(inspan)):
                if j in cur: continue
                T = cur[:pos] + [j] + cur[pos + 1:]; v = screen(T)
                if v is not None and v < best - 1e-6: cand.append((v, j, T))
            for v, j, T in sorted(cand)[:5]:
                e = exact(T)
                if e is not None and e < best - 1e-9: cur, best, improved = T, e, True; break
        if not improved: break
    tot = best; pb = sum(size(inspan[i][1]) for i in cur) * BITS_NODE
    return sorted(cur), tot, pb


def total_bits(B, obs, prog_bits):
    t = prog_bits
    for x in obs:
        c = coords(B, x)
        if c is None: return None
        t += bits(c)
    return round(t, 1)


# ------------------------------------------------------------------------------------------------------- evaluation
def eval_job(a):
    arm, task, org, rep_data, T = a; pulsar.profile('accelerated'); sub = L.warm(); t0 = time.perf_counter(); c0 = time.process_time()

    def done(fn):
        w = time.perf_counter() - t0; late = fn is not None and w > T * (1 + L.LATE_TOLERANCE)
        if late: fn = None
        return {'arm': arm, 'task': task['id'], 'level': task.get('level'), 'valid': fn is not None and L.fits(fn, task['hidden']), 'late': late,
                'answer_wall': round(w, 4), 'answer_cpu': round(time.process_time() - c0, 4), 'substrate_seconds': round(sub, 4)}
    if arm == 'RAW':
        p = L.reason_raw(org, task['cases'], T); return done(L.raw_fn(p) if p is not None else None)
    if arm == 'ORACLE':
        fn, _ = L.deploy(org, task, [R.lib()[rep_data]], T, L.RAW_FRACTION); return done(fn)
    rep = BasisRep(arm, rep_data)
    if arm == 'ACQ-OP':
        ops = {'d_acq_enc': (('list',), 'list', rep.E), 'd_acq_dec': (('list',), 'list', rep.D)}
        with installed(ops):
            sub += L.warm(); t0 = time.perf_counter(); c0 = time.process_time()
            p = L.reason_raw(org, task['cases'], T); return done(L.raw_fn(p) if p is not None else None)
    fn, _ = L.deploy(org, task, [rep], T, L.RAW_FRACTION); return done(fn)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--nodes', type=int, default=9); ap.add_argument('--trim', type=int, default=1); ap.add_argument('--search', choices=('beam', 'exchange'), default='beam')
    ap.add_argument('--acq', type=int, default=20); ap.add_argument('--eval', type=int, default=20); ap.add_argument('--secs', type=float, default=10.0)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    global MAX_NODES, TRIM, SEARCH
    SEARCH = a.search; os.environ['EH_SEARCH'] = a.search
    os.environ['EH_NODES'] = str(a.nodes); os.environ['EH_TRIM'] = str(a.trim); MAX_NODES = a.nodes; TRIM = a.trim == 1     # workers read the same settings
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    pulsar.profile('accelerated'); org = organism(out); L.install_null()
    pool = R.pool_job(ENV); dev = [o for o in pool[0] if o['part'] == 'dev']
    tasks, _ = P.draw(ENV, dev, a.acq + a.eval, 13, 'b'); acq, evl = tasks[:a.acq], tasks[a.acq:]
    obs = [list(v) for v in R.a1_values(acq)]
    obs = [v for v in obs if isinstance(v, list) and len(v) == NP and all(isinstance(x, int) for x in v)]
    uniq = [list(t) for t in sorted({tuple(v) for v in obs})]
    t0 = time.process_time(); cands, made = candidates(); sel = select_basis(uniq, cands); acq_cpu = round(time.process_time() - t0, 2)
    r = sel['rank']; mono = [[i ** k for i in range(NP)] for k in range(r)]; newton = [[math.comb(i, k) for i in range(NP)] for k in range(r)]
    shifted = [[(i - 1) ** k for i in range(NP)] for k in range(r)]
    rng = random.Random(5)
    while True:                                                               # sham: random unimodular-ish change of basis
        U = [[rng.randint(-2, 2) for _ in range(r)] for _ in range(r)]
        if rref_rank(U) == r: break
    sham = [[sum(U[j][k] * sel['vectors'][k][t] for k in range(r)) for t in range(NP)] for j in range(r)]
    raw_bits = round(sum(bits([Fraction(v) for v in x]) for x in uniq), 1)
    comp = {'raw (no basis)': raw_bits, 'acquired': sel['bits_total'],
            'monomial i^k (coordinates only)': total_bits(mono, uniq, 0), 'newton C(i,k) (coordinates only)': total_bits(newton, uniq, 0),
            'shifted (i-1)^k (coordinates only)': total_bits(shifted, uniq, 0), 'sham (coordinates only)': total_bits(sham, uniq, 0)}
    print('acquired basis', sel['basis'], 'rank', r, 'bits', comp, flush=True)
    arms = {'RAW': None, 'ORACLE': 'oracle-unused', 'MONO': mono, 'ACQ': sel['vectors'], 'ACQ-OP': sel['vectors'], 'NEWTON': newton, 'SHIFTED': shifted, 'SHAM': sham}
    lab = L.labels(R.lib().values()); arms['ORACLE'] = {v['name']: c for c, v in lab.items()}[f'oracle:{ENV}']
    jobs = [(arm, t, org, d, a.secs) for arm, d in arms.items() for t in evl]; random.Random(3).shuffle(jobs)
    with Pool(a.workers) as p: rows = p.map(eval_job, jobs, chunksize=1)
    S = {arm: {'valid': sum(r_['valid'] for r_ in rows if r_['arm'] == arm), 'of': len(evl), 'late': sum(r_['late'] for r_ in rows if r_['arm'] == arm),
               'mean_seconds_valid': (lambda v: round(sum(v) / len(v), 3) if v else None)([r_['answer_wall'] for r_ in rows if r_['arm'] == arm and r_['valid']])} for arm in arms}
    summ = {'status': 'EH-B unsupervised coordinate acquisition, poly, DEVELOPMENT ONLY', 'observations': len(obs), 'distinct_observations': len(uniq),
            'candidates_built': made, 'candidates_distinct': len(cands), 'selection': {k: v for k, v in sel.items() if k != 'vectors'}, 'acquisition_cpu_s': acq_cpu,
            'description_length_bits': comp, 'arithmetic_per_call': {'encode': f'exact rational elimination, about {NP} x {r} x {r} operations', 'decode': r * NP},
            'settings': {'max_nodes': MAX_NODES, 'trim_trailing_zeros': TRIM, 'basis_search': SEARCH}, 'downstream': S, 'stamp': pulsar.stamp(13, {'wall_seconds': a.secs})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1, default=str)); (out / 'rows.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in rows))
    print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, default=str))


if __name__ == '__main__':
    main()
