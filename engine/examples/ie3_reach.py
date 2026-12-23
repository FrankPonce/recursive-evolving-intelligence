"""REACH-0: which true encodings become constructible at a fixed budget when adopted representations become
constructor steps (docs/INVENTION_ENGINE.md sections 15.5 to 15.7). Deterministic counting diagnostic; development only.

Nothing here is timed and nothing is probed. The only question is reachability: is a candidate equal to the true
encoding (on every acquisition value and every independent draw) constructed before the budget runs out?

The constructor is examples/eh2a1_build.construct with one addition: a MACRO move applies a whole stored composition
(an adopted representation, or its inverse) as one step. Candidates stay flat compositions of the nine trusted
primitives, so validation, probing and adoption are untouched. The budget is counted in primitive step applications
per attempt: a base step costs 1, a macro of n steps costs n. With an empty library the constructor reproduces
eh2a1_build.construct candidate for candidate (tests/test_ie3.py), except that a candidate whose values exceed a
resource bound (400 items, magnitude 10**6; see `_small`) is charged and dropped, in every arm alike.

POSITIVE CONTROL BY CONSTRUCTION. Worlds are generated so that later codings are compositions of earlier ones:
    generation 1   coding = one hidden theme (a depth-2 coding)                       -> true encoding has depth 2
    generation 2   coding = theme i then theme j                                      -> depth 4
    generation 3   coding = theme i then theme j then theme k                         -> depth 6
MATCHED PROBES THE LINEAGE NEVER MET. Each world also has environments from the same pool, depths and validity
checks whose parts were not offered at generation 1:
    mix2           one theme and one unmet piece (half of the parts met)
    off2, off3     two, three unmet pieces (none met)
They are never adopted. They measure what a library costs where the world does not reuse it.

NO SINGLE BUDGET DECIDES. The first version ran library arms at one cap (5,000), and its no-library arm reached every
recorded generation-2 environment inside that cap, so reach could not differ there (section 15.5). Here every
(environment, library) pair is constructed once up to TOP and its cost recorded; "reached at budget b" is cost <= b,
which is exact because construction is deterministic and a smaller cap only stops it earlier (tests). A strict
developmental simulation is derived for every budget b of LADDER:
    stage 1   no library, generation 1; what is reached within b is adopted                       -> A1(b)
    stage 2   library = moves of A1(b); generation 2 (and mix2, off2) within b; reached = adopted  -> A2(b)
    stage 3   library = moves of A1(b) and A2(b); generation 3 (and off3) within b
Acquisition is an upper bound: a true encoding that is constructed counts as adopted (IE-2 measured what probing
really adopts: 15 of 19 found). The no-library arm runs to BIG on generations 2 and 3, to express a library's effect
as the budget multiple plain construction needs.

  python examples/ie3_reach.py OUT [--worlds 8] [--workers 12] [--first 10]
"""
import argparse
import hashlib
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
import eh2_envs as V  # noqa: E402
import eh2a1_build as B  # noqa: E402
import ie_envs as IEV  # noqa: E402

CAP = 5000
LADDER = (250, 500, 1000, 2000, 4000, 8000, 16000); TOP = LADDER[-1]; BIG = 4 * TOP
FIRST_WORLD = 10                  # worlds 0 to 5 were touched by the interrupted first run; 100+ are calibration
N_ACQ, N_EXTRA = 40, 60
MAX_LEN, MAX_ABS = 400, 10 ** 6   # candidate values: `group`'s own length bound and the environments' magnitude bound
STAGE2, STAGE3 = ('g2', 'mix2', 'off2'), ('g3', 'off3')
# the true encodings of the four human-authored EH2 environments (bits, runs, perm, grid), as found in IE-2
HAND = [[['fst', 'i', {'mode': 'const', 'c': 1}], ['nz', 'i', {'L': 12}], ['enum', 'i', {}]],
        [['group', 'f', {}]],
        [['enum', 'f', {}], ['swap', 'f', {}], ['sortp', 'f', {'idx': 1}], ['enum', 'i', {}]],
        [['enum', 'f', {}], ['nz', 'f', {'L': 16}], ['fst', 'f', {'mode': 'const', 'c': 1}], ['divmod', 'f', {'k': 4}]]]


def inverse(spec): return [[n, 'i' if d == 'f' else 'f', dict(p)] for n, d, p in reversed(spec)]


def macros(adopted):
    """An adopted representation gives two moves: its encoder and its decoder. Duplicates removed, order kept."""
    out, seen = [], set()
    for a in adopted:
        for m in (a, inverse(a)):
            k = json.dumps(m, sort_keys=True)
            if m and k not in seen: seen.add(k); out.append(m)
    return out


def shape_moves(adopted):
    """REACH-1A: an adopted representation gives two SHAPE moves, the (primitive, direction) sequences of its encoder
    and of its decoder. Parameters are not kept: each step refits them where the move is used."""
    out, seen = [], set()
    for a in adopted:
        for m in (a, inverse(a)):
            s = [[n, d] for n, d, _ in m]; k = json.dumps(s)
            if s and k not in seen: seen.add(k); out.append(s)
    return out


def _h(s): return hashlib.md5(s.encode()).digest()


def lkey(library): return hashlib.md5(json.dumps(library, sort_keys=True).encode()).hexdigest()[:12]


def _apply(vals, spec):
    out = []
    for v in vals:
        try: out.append(B.encode(spec, v))
        except V.Undecodable: return None
    return out


def _small(vals):
    """Resource bound on a candidate's values (every arm alike): lists of at most MAX_LEN items, integers of at most
    MAX_ABS in magnitude. Without it `nz^-1` zero-fills up to the largest index, which nothing limits beyond the
    5,000-step cap of eh2a1_build (4,786 items at 12,000 steps on a calibration world; MemoryError at 64,000)."""
    for v in vals:
        if len(v) > MAX_LEN: return False
        for a in v:
            if type(a) is list:
                if abs(a[0]) > MAX_ABS or abs(a[1]) > MAX_ABS: return False
            elif abs(a) > MAX_ABS: return False
    return True


def bits(vals):
    """Description length of a list of values, fixed in section 16.2: each integer costs 2 bits plus the bit length
    of its magnitude."""
    n = 0
    for v in vals:
        for a in v:
            if type(a) is list: n += 4 + abs(a[0]).bit_length() + abs(a[1]).bit_length()
            else: n += 2 + abs(a).bit_length()
    return n


def _delta(v):
    if not v: return v
    if type(v[0]) is list: return [v[0]] + [[b[0] - a[0], b[1] - a[1]] for a, b in zip(v, v[1:])]
    return [v[0]] + [b - a for a, b in zip(v, v[1:])]


def bits_generic(vals):
    """Description length under the best of three FIXED coders: plain, delta and second-order delta. An encoding gets
    no credit for a saving that delta coding gives on almost any data (the first ladder run kept "true stone, then
    diff"; the second still kept one "then diff" where second differences were shorter)."""
    d1 = [_delta(v) for v in vals]
    return min(bits(vals), bits(d1), bits([_delta(v) for v in d1]))


def construct(values, extra=(), library=(), cap=CAP, max_depth=8, target=None, keep=True, shapes=(), measure=False, precheck=False):
    """Breadth-first construction with macro moves. Returns (candidates, report). If `target` (a signature hash) is
    given, stops when it is constructed; report['target'] = {'cost', 'moves', 'spec'} or None. keep=False does not
    store candidates (large budgets). An attempt whose values exceed the resource bound is charged and dropped.
    shapes (REACH-1A): moves whose steps refit their parameters from the values in front of them, by each
    primitive's own option rule (no reference or label is consulted); every primitive step applied is charged, over
    all option combinations tried.
    measure (REACH-1B): each kept candidate also records the cost at which it was constructed and the description
    length of its values. precheck (REACH-1B, minimal selective access): a library move whose first step does not
    accept the values is charged 1 step instead of its whole length. Both default off."""
    rep = {'used': 0, 'attempts': 0, 'macro_attempts': 0, 'shape_attempts': 0, 'oversize': 0, 'prechecked': 0, 'cap_hit': False, 'by_moves': {}, 'target': None}
    # The frontier keeps specs only; a node's values are recomputed when it is expanded (same values, one encoding per
    # node). Keeping the values cost about 1 GB per 64,000-step construction, too much for parallel workers.
    ident = B._sig([], values, extra); seen = {_h(ident)}; frontier = [[]]; out = []

    def admit(cand, new, moves, nxt):
        s = B._sig(cand, new, extra)
        if s == ident: return False
        h = _h(s)
        if h in seen: return False
        seen.add(h); nxt.append(cand)
        if keep: out.append({'spec': cand, 'depth': moves, 'cost': rep['used'], 'dl': bits(new), 'dlg': bits_generic(new)} if measure else {'spec': cand, 'depth': moves})
        if target is not None and h == target: rep['target'] = {'cost': rep['used'], 'moves': moves, 'spec': cand}; return True
        return False

    def expand(spec, vals, sh, i, steps, moves, nxt):
        """Depth-first over the parameter options of shape `sh` from step i. True when the target is constructed."""
        if i == len(sh): return admit(spec + steps, vals, moves, nxt)
        name, d = sh[i]; P = B.PRIMS[name]
        if d == 'i' and 'iopts' not in P: return False
        t = 'L' if all(B.is_L(v) for v in vals) else ('P' if all(B.is_P(v) for v in vals) else None)
        if (P['src'] if d == 'f' else P['dst']) != t: return False
        for p in (P['opts'] if d == 'f' else P['iopts'])(vals) or ():
            step = [name, d, p]
            if i == 0 and B._cancels(spec[-1] if spec else None, step): continue
            if rep['used'] >= cap: rep['cap_hit'] = True; return False
            rep['used'] += 1; _, _, dom, fwd, _, _ = B._ops(step)
            if not all(dom(v, p) for v in vals): continue
            if name == 'nz' and d == 'i' and p['L'] > MAX_LEN: rep['oversize'] += 1; continue
            new = [fwd(v, p) for v in vals]
            if not _small(new): rep['oversize'] += 1; continue
            if expand(spec, new, sh, i + 1, steps + [step], moves, nxt): return True
            if rep['cap_hit']: return False
        return False

    for moves in range(1, max_depth + 1):
        nxt = []; stop = False
        for spec in frontier:
            vals = _apply(values, spec) if spec else list(values)
            if vals is None: continue
            t = 'L' if all(B.is_L(v) for v in vals) else ('P' if all(B.is_P(v) for v in vals) else None)
            for name in B.ORDER:
                for d in ('f', 'i'):
                    P = B.PRIMS[name]
                    if d == 'i' and 'iopts' not in P: continue
                    if (P['src'] if d == 'f' else P['dst']) != t: continue
                    options = (P['opts'] if d == 'f' else P['iopts'])(vals)
                    for p in options or ():
                        step = [name, d, p]
                        if B._cancels(spec[-1] if spec else None, step): continue
                        if rep['used'] >= cap: rep['cap_hit'] = True; break
                        rep['used'] += 1; rep['attempts'] += 1; _, _, dom, fwd, _, _ = B._ops(step)
                        if not all(dom(v, p) for v in vals): continue
                        if name == 'nz' and d == 'i' and p['L'] > MAX_LEN: rep['oversize'] += 1; continue   # before it is built
                        new = [fwd(v, p) for v in vals]
                        if not _small(new): rep['oversize'] += 1; continue
                        if admit(spec + [step], new, moves, nxt): stop = True; break
                    if stop or rep['cap_hit']: break
                if stop or rep['cap_hit']: break
            if stop or rep['cap_hit']: break
            for m in library:
                if B._ops(m[0])[0] != t or B._cancels(spec[-1] if spec else None, m[0]): continue
                if precheck and not all(B._ops(m[0])[2](v, m[0][2]) for v in vals):
                    if rep['used'] + 1 > cap: rep['cap_hit'] = True; break
                    rep['used'] += 1; rep['prechecked'] += 1; continue
                if rep['used'] + len(m) > cap: rep['cap_hit'] = True; break
                rep['used'] += len(m); rep['attempts'] += 1; rep['macro_attempts'] += 1
                new = _apply(vals, m)
                if new is None: continue
                if not _small(new): rep['oversize'] += 1; continue
                if admit(spec + [list(s) for s in m], new, moves, nxt): stop = True; break
            if stop or rep['cap_hit']: break
            for sh in shapes:
                rep['shape_attempts'] += 1
                if expand(spec, vals, sh, 0, [], moves, nxt): stop = True; break
                if rep['cap_hit']: break
            if stop or rep['cap_hit']: break
        rep['by_moves'][str(moves)] = len(nxt); frontier = nxt
        if stop or rep['cap_hit'] or not nxt: break
    rep['distinct'] = len(seen) - 1
    return out, rep


# ------------------------------------------------------------------------------------------------- worlds
def _ok(C, zs):
    try: xs = [B.encode(C, z) for z in zs]
    except V.Undecodable: return None
    if not all(IEV._bounded(x) for x in xs) or len({dump(x) for x in xs}) < 40: return None
    if sum(dump(x) != dump(z) for x, z in zip(xs, zs)) < 84: return None                     # the raw form must differ from the latent
    return xs


def _probes(w, th, pool, zs, per=4):
    """Environments of the same pool, depths and checks whose parts the lineage does not meet at generation 1.
    A separate seeded stream, so the themes and generations of a world do not depend on it."""
    r = random.Random(900001 + w); rest = [p for p in pool if p not in th]
    for _ in range(300):
        if len(rest) < 3: break
        off = r.sample(rest, 3)
        o2 = [[off[i], off[j]] for i in range(3) for j in range(3) if i != j and _ok(off[i] + off[j], zs)]
        o3 = [[off[i], off[j], off[k]] for i in range(3) for j in range(3) for k in range(3) if i != j and j != k and _ok(off[i] + off[j] + off[k], zs)]
        m2 = [[a, b] for t in th for o in off for a, b in ((t, o), (o, t)) if _ok(a + b, zs)]
        if len(o2) >= 2 and len(o3) >= 2 and len(m2) >= 2:
            r.shuffle(m2)
            return [{'name': f'w{w}_{g}_{n}', 'grp': g, 'gen': gen, 'coding': sum(parts, [])}
                    for g, gen, items in (('mix2', 2, m2), ('off2', 2, o2), ('off3', 3, o3)) for n, parts in enumerate(items[:per])]
    return []


def world(w, max_g3=8):
    """A seeded world: three hidden themes, every valid composition of two and of three of them, and matched probes."""
    r = random.Random(700001 + w); kind = r.choice(IEV.KINDS); n = r.randint(8, 12); lat = IEV._latent(kind, n)
    zs = [lat(r) for _ in range(N_ACQ + N_EXTRA)]
    cands, _ = B.construct(zs[:N_ACQ], zs[N_ACQ:], max_depth=2)
    pool = [c['spec'] for c in cands if c['depth'] == 2 and _ok(c['spec'], zs) and all(B.is_L(B.encode(c['spec'], z)) for z in zs)]
    for tries in range(1, 301):
        if len(pool) < 3: break
        th = r.sample(pool, 3)
        g2 = [(i, j) for i in range(3) for j in range(3) if i != j and _ok(th[i] + th[j], zs)]
        g3 = [(i, j, k) for i in range(3) for j in range(3) for k in range(3) if i != j and j != k and _ok(th[i] + th[j] + th[k], zs)]
        if len(g2) >= 4 and len(g3) >= 4:
            envs = [{'name': f'w{w}_g1_{i}', 'gen': 1, 'parts': [i]} for i in range(3)]
            envs += [{'name': f'w{w}_g2_{i}{j}', 'gen': 2, 'parts': [i, j]} for i, j in g2]
            envs += [{'name': f'w{w}_g3_{i}{j}{k}', 'gen': 3, 'parts': [i, j, k]} for i, j, k in g3[:max_g3]]
            for e in envs: e['grp'] = f"g{e['gen']}"; e['coding'] = sum((th[i] for i in e['parts']), [])
            envs += _probes(w, th, pool, zs)
            for e in envs: e['coding_text'] = B.text(e['coding'])
            return {'world': w, 'kind': kind, 'n': n, 'themes': th, 'theme_text': [B.text(t) for t in th], 'tries': tries, 'pool': len(pool),
                    'envs': envs, 'latents': zs}
    return None


def reach(W, env, library, cap):
    """Is the true encoding of `env` constructed from its raw values within `cap`? -> report['target'] plus counts."""
    zs = W['latents']; xs = [B.encode(env['coding'], z) for z in zs]
    target = _h('|'.join(dump(z) for z in zs))
    _, rep = construct(xs[:N_ACQ], xs[N_ACQ:], library, cap, target=target, keep=False)
    return {'found': rep['target'] is not None, 'cost': rep['target'] and rep['target']['cost'], 'moves': rep['target'] and rep['target']['moves'],
            'spec': rep['target'] and rep['target']['spec'], 'used': rep['used'], 'distinct': rep['distinct'], 'macro_attempts': rep['macro_attempts'],
            'oversize': rep['oversize']}


def rand_pool(W):
    """Executable compositions valid on this world's data, by length: candidates constructed from the raw values of
    its first environment."""
    e = W['envs'][0]; xs = [B.encode(e['coding'], z) for z in W['latents']]
    cands, _ = B.construct(xs[:N_ACQ], xs[N_ACQ:], max_depth=3); by = {}
    for c in cands: by.setdefault(len(c['spec']), []).append(c['spec'])
    return by


def random_library(by, like, seed):
    """Random executable compositions matched to `like` in number and length, drawn from rand_pool."""
    r = random.Random(seed); out = []
    for a in like:
        n = len(a); pool = by.get(n)
        if pool: out.append(r.choice(pool))
        else:
            parts = []
            while len(parts) < n: parts += r.choice(by[min(by, key=lambda k: abs(k - 2))])
            out.append(parts[:n])
    return out


# ------------------------------------------------------------------------------------------------- the run
def job(a):
    W, env, library, cap = a
    return {'env': env['name'], 'grp': env['grp'], 'lib': lkey(library), 'cap': cap, 'library': len(library), **reach(W, env, library, cap)}


def run(pool, f, done, jobs):
    """Each (environment, library) pair once, at the largest cap asked for. A row is appended when its job finishes,
    so an interrupted run resumes. A recorded row serves if it found the target or went at least as far."""
    need = {}
    for W, env, lib, cap in jobs:
        k = (env['name'], lkey(lib))
        if k not in need or cap > need[k][3]: need[k] = (W, env, lib, cap)
    todo = [j for k, j in need.items() if not (k in done and (done[k]['found'] or done[k]['cap'] >= j[3]))]
    print(f'{len(need)} pairs, {len(need) - len(todo)} already recorded', flush=True)
    for r in pool.imap_unordered(job, sorted(todo, key=lambda j: -j[3]), chunksize=1):
        done[(r['env'], r['lib'])] = r; f.write(json.dumps(r) + '\n'); f.flush()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--worlds', type=int, default=8)
    ap.add_argument('--workers', type=int, default=12); ap.add_argument('--first', type=int, default=FIRST_WORLD)
    ap.add_argument('--ladder', default=None, help='comma-separated budgets (smoke tests only)'); ap.add_argument('--big', type=int, default=None)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    ladder = tuple(int(x) for x in a.ladder.split(',')) if a.ladder else LADDER; top = ladder[-1]; big = a.big or 4 * top
    pulsar.profile(pulsar.dev_default()); part = out / 'rows.partial.jsonl'; done = {}
    if part.exists():
        for ln in part.read_text().splitlines():
            r = json.loads(ln); done[(r['env'], r['lib'])] = r
    with Pool(a.workers) as pool, part.open('a') as f:
        Ws = [W for W in pool.map(world, range(a.first, a.first + a.worlds * 3)) if W is not None][:a.worlds]
        K = range(len(Ws)); by = lambda W, *g: [e for e in W['envs'] if e['grp'] in g]
        row = lambda e, lib: done[(e['name'], lkey(lib))]
        hit = lambda e, lib, b: bool(row(e, lib)['found'] and row(e, lib)['cost'] <= b)
        # stage 1: no library, every environment; the lineage's own generations 2 and 3 run on to BIG
        run(pool, f, done, [(W, e, [], big if e['grp'] in ('g2', 'g3') else top) for W in Ws for e in W['envs']])
        A1 = {(k, b): [row(e, [])['spec'] for e in by(Ws[k], 'g1') if hit(e, [], b)] for k in K for b in ladder}
        rp = {k: rand_pool(Ws[k]) for k in K}; R1 = {(k, b): random_library(rp[k], A1[k, b], 31 * Ws[k]['world'] + 1) for k in K for b in ladder}
        # stage 2: the library is what generation 1 gave; the unrelated library is the next world's, same procedure
        L2 = {(k, b): {'NONE': [], 'G': macros(A1[k, b]), 'UNREL': macros(A1[(k + 1) % len(Ws), b]), 'RAND': macros(R1[k, b]), 'HAND': macros(HAND)}
              for k in K for b in ladder}
        run(pool, f, done, [(Ws[k], e, lib, top) for (k, b), arms in L2.items() for lib in arms.values() for e in by(Ws[k], *STAGE2)])
        A2 = {(k, b): [row(e, L2[k, b]['G'])['spec'] for e in by(Ws[k], 'g2') if hit(e, L2[k, b]['G'], b)] for k in K for b in ladder}
        # stage 3: first- and second-generation moves together (G), first-generation moves alone (G1)
        L3 = {}
        for k in K:
            u = (k + 1) % len(Ws)
            for b in ladder:
                L3[k, b] = {'NONE': [], 'G': macros(A1[k, b] + A2[k, b]), 'G1': macros(A1[k, b]), 'UNREL': macros(A1[u, b] + A2[u, b]),
                            'RAND': macros(R1[k, b] + random_library(rp[k], A2[k, b], 31 * Ws[k]['world'] + 2)), 'HAND': macros(HAND)}
        run(pool, f, done, [(Ws[k], e, lib, top) for (k, b), arms in L3.items() for lib in arms.values() for e in by(Ws[k], *STAGE3)])

    # ------------------------------------------------------------------------------------------ summary (counts only)
    libs = lambda g: L2 if g in STAGE2 else L3
    summ = {'reach': {}, 'ladder_reach': {}, 'ladder_reach_by_world': {}}
    for g in STAGE2 + STAGE3:
        n = {k: len(by(Ws[k], g)) for k in K}; tot = sum(n.values())
        for arm in libs(g)[0, ladder[0]]:
            got = {b: [sum(hit(e, libs(g)[k, b][arm], b) for e in by(Ws[k], g)) for k in K] for b in ladder}
            summ['reach'].setdefault(g, {})[arm] = {'of': tot, **{str(b): sum(v) for b, v in got.items()}}
            summ['ladder_reach'].setdefault(g, {})[arm] = round(sum(sum(v) for v in got.values()) / max(1, tot * len(ladder)), 4)
            summ['ladder_reach_by_world'].setdefault(g, {})[arm] = [round(sum(got[b][k] for b in ladder) / max(1, n[k] * len(ladder)), 4) for k in K]
    summ['generation_1'] = {str(b): {'reached': sum(len(A1[k, b]) for k in K), 'of': sum(len(by(Ws[k], 'g1')) for k in K)} for b in ladder}
    # the budget plain construction needs: no-library cost over library cost, for what the full lineage library reaches
    summ['multiplier'] = {}
    for g, L in (('g2', L2), ('g3', L3)):
        ratios = []; cens = 0
        for k in K:
            for e in by(Ws[k], g):
                if not hit(e, L[k, top]['G'], top): continue
                c = row(e, L[k, top]['G'])['cost']; r0 = row(e, [])
                if not r0['found']: cens += 1
                ratios.append((r0['cost'] if r0['found'] else big) / c)
        ratios.sort()
        summ['multiplier'][g] = {'environments': len(ratios), 'censored_at_big': cens, 'median': ratios and round(ratios[len(ratios) // 2], 2),
                                 'quartiles': ratios and [round(ratios[len(ratios) // 4], 2), round(ratios[(3 * len(ratios)) // 4], 2)]}
    # equal total compute for generation 3: the lineage's acquisition work is given to plain construction, spread over the targets
    summ['equal_compute_g3'] = {}
    for b in ladder:
        G = N0 = NA = N4 = of = 0; works = []
        for k in K:
            spent = lambda e, lib: min(row(e, lib)['cost'], b) if row(e, lib)['found'] else b
            work = sum(spent(e, []) for e in by(Ws[k], 'g1')) + sum(spent(e, L2[k, b]['G']) for e in by(Ws[k], 'g2'))
            g3 = by(Ws[k], 'g3'); works.append(work); of += len(g3)
            G += sum(hit(e, L3[k, b]['G'], b) for e in g3); N0 += sum(hit(e, [], b) for e in g3)
            NA += sum(hit(e, [], b + work / max(1, len(g3))) for e in g3); N4 += sum(hit(e, [], 4 * b) for e in g3)
        summ['equal_compute_g3'][str(b)] = {'of': of, 'G': G, 'NONE_same_budget': N0, 'NONE_plus_amortised_acquisition': NA, 'NONE_4x_budget': N4,
                                            'mean_acquisition_work_per_world': round(sum(works) / len(works))}
    plan = [{'world': Ws[k]['world'], 'budget': b, 'A1': [B.text(s) for s in A1[k, b]], 'A2': [B.text(s) for s in A2[k, b]],
             'stage2': {arm: {'key': lkey(lib), 'moves': len(lib)} for arm, lib in L2[k, b].items()},
             'stage3': {arm: {'key': lkey(lib), 'moves': len(lib)} for arm, lib in L3[k, b].items()}} for k in K for b in ladder]
    for W in Ws: W.pop('latents')
    (out / 'worlds.json').write_text(json.dumps(Ws, indent=1)); (out / 'plan.json').write_text(json.dumps(plan, indent=1))
    (out / 'rows.json').write_text(json.dumps(sorted(done.values(), key=lambda r: (r['env'], r['lib'])), indent=1))
    (out / 'summary.json').write_text(json.dumps({'status': 'deterministic reachability diagnostic; positive control by construction; development only',
                                                   'ladder': list(ladder), 'top': top, 'big': big, 'worlds': [W['world'] for W in Ws],
                                                   'environments': {g: sum(len(by(W, g)) for W in Ws) for g in ('g1',) + STAGE2 + STAGE3},
                                                   'summary': summ, 'stamp': pulsar.stamp(a.first, top)}, indent=1))
    for g in STAGE2 + STAGE3: print(g, json.dumps(summ['ladder_reach'][g]))
    print('multiplier', json.dumps(summ['multiplier']))


if __name__ == '__main__':
    main()
