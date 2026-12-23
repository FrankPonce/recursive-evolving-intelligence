"""AB-2 loop: AB-1 v2 with a choice of solver (solvers.py arms). Each arm label is SOLVER:LIBRARY.
AB-1 v2 original docstring follows.

AB-1 v2: recursive cumulative abstraction over a graded curriculum (ADR 0003). Engine enumerator (exnihilo.search via
CA2's `solve`) on substrate A4 (A3 + numeric sort, floor division, every-other) plus map/filter. AGGREGATES ONLY unless
--show (development families only).

Library rule (all arms): candidates are subtrees (size >= 3, list -> list, not redundant) of the arm's solved programs,
including whole solutions, scored by count x (size - 1); each update adds the top K new ones (K = 12).
Arms, per family:
  none       plain enumeration at every level
  onestep    lib0 = top-K from REI's own level-0 solutions, then frozen (one learning step, CA2-like)
  recursive  lib grows after every level from ALL its own solutions so far: lib_k = lib_{k-1} + top-K new
  onestep+   size control: the top-|recursive lib| candidates from the level-0 solutions only (frozen)
Levels run in order 0 -> 1 -> 2 -> 3 (each level's solutions feed the next level's libraries), controls last.
A task counts as solved if the first program fitting its 8 visible cases also fits its 8 hidden cases.
Recursion is measured directly: an entry added at round k is "built on" earlier entries if it contains one as a
proper subtree.

    python ab1v2.py IO1.json [IO2.json ...] --out OUT.json [--seconds 10] [--workers 18] [--show]
"""
from __future__ import annotations

import json, random, sys, time
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[1] / 'engine'
sys.path.insert(0, str(ENGINE)); sys.path.insert(0, str(ENGINE / 'examples')); sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'AB-1-recursive-abstraction'))
from exnihilo.cosmos import dump, infer, size, redundant, IDENT  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import HIGHER_OPS, higher_installed  # noqa: E402
from ca2_diag import solve, fits  # noqa: E402
import solvers as SV  # noqa: E402
A4 = SV.D.A5  # AB-2 substrate (A4 + cumulative sum)

K = 12
LIBS = ('none', 'onestep', 'recursive')
SOLVERS = ('ref', 'full')
ARMS = tuple(f'{s}:{l}' for s in SOLVERS for l in LIBS)


def job(a):
    fam, arm, task, lib, seconds = a; t0 = time.perf_counter(); sv = arm.split(':')[0]
    SV.setup(sv)
    with installed(A4), higher_installed(HIGHER_OPS):
        try:
            p = SV.solve(sv, task, lib, seconds)
        except SV.D.ERR:
            p = None
        ok = p is not None and fits(p, task['hidden'])
    return {'family': fam, 'arm': arm, 'task': task['id'], 'level': task['level'], 'fit': p is not None, 'hidden_ok': ok,
            'program': p, 'seconds': round(time.perf_counter() - t0, 2)}


def subtrees(q):
    yield q
    for c in q[1:]:
        if isinstance(c, list):
            yield from subtrees(c)


def candidates(programs):
    counts = {}
    for p in programs:
        for q in {dump(x): x for x in subtrees(p) if x != IDENT and size(x) >= 3 and not redundant(x)}.values():
            counts.setdefault(dump(q), [q, 0])[1] += 1
    out = []
    with installed(A4), higher_installed(HIGHER_OPS):
        for q, c in sorted(counts.values(), key=lambda x: (-x[1] * (size(x[0]) - 1), dump(x[0]))):
            try:
                if infer(q, 'list', {}) == 'list':
                    out.append(q)
            except (ValueError, TypeError, KeyError):
                pass
    return out


def add_new(lib, programs, k):
    have = {dump(b) for b in lib}
    return lib + [c for c in candidates(programs) if dump(c) not in have][:k]


def built_on(entry, earlier):
    keys = {dump(b) for b in earlier}
    return any(dump(s) in keys for s in list(subtrees(entry))[1:])


def run_round(jobs, workers, seed):
    random.Random(seed).shuffle(jobs)
    with Pool(workers) as pool:
        return list(pool.imap_unordered(job, jobs))


def main(argv):
    flagged = {i + 1 for i, a in enumerate(argv) if a.startswith('--')}
    files = [a for i, a in enumerate(argv) if i not in flagged and a.endswith('.json')]
    opt = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
    out_path, seconds, workers, show = opt('--out', 'ab2-loop-out.json'), opt('--seconds', 10.0), opt('--workers', 18), '--show' in argv
    solvers = opt('--solvers', ','.join(SOLVERS)).split(',')
    fams = {}
    for f in files:
        d = json.load(open(f))
        fams[d['family']] = {'sha': d['source sha256'], **{L: [t for t in d['tasks'] if t['level'] == L] for L in (0, 1, 2, 3, 'control')}}
    T0 = time.perf_counter(); rows = []
    arms = [f'{s}:{l}' for s in solvers for l in LIBS]
    lib = {fm: {a: [] for a in arms} for fm in fams}; sols = {fm: {a: [] for a in arms} for fm in fams}
    added = {fm: {s: [] for s in solvers} for fm in fams}
    for L in (0, 1, 2, 3):
        run_arms = [f'{s}:none' for s in solvers] if L == 0 else arms
        r = run_round([(fm, a, t, lib[fm][a], seconds) for fm, F in fams.items() for t in F[L] for a in run_arms], workers, 10 + L)
        rows += r
        for fm in fams:
            for a in run_arms:
                sols[fm][a] += [x['program'] for x in r if x['family'] == fm and x['arm'] == a and x['fit']]
            for s_ in solvers:
                if L == 0:   # each solver's own level-0 experience seeds its libraries
                    s0 = list(sols[fm][f'{s_}:none'])
                    sols[fm][f'{s_}:onestep'] = list(s0); sols[fm][f'{s_}:recursive'] = list(s0)
                    lib[fm][f'{s_}:onestep'] = add_new([], s0, K); lib[fm][f'{s_}:recursive'] = list(lib[fm][f'{s_}:onestep'])
                    added[fm][s_].append((0, list(lib[fm][f'{s_}:onestep'])))
                elif L < 3:
                    a = f'{s_}:recursive'; before = list(lib[fm][a])
                    lib[fm][a] = add_new(before, sols[fm][a], K); added[fm][s_].append((L, lib[fm][a][len(before):]))
    rows += run_round([(fm, a, t, lib[fm][a], seconds) for fm, F in fams.items() for t in F['control'] for a in arms], workers, 20)
    res = {}
    for fm, F in fams.items():
        R = [x for x in rows if x['family'] == fm]
        cnt = lambda L, a: sum(x['hidden_ok'] for x in R if x['level'] == L and x['arm'] == a)
        growth = {}
        for s_ in solvers:
            g = []
            for i, (rnd, ents) in enumerate(added[fm][s_]):
                earlier = [e for _, es in added[fm][s_][:i] for e in es]
                g.append({'round': rnd, 'added': len(ents), 'built on earlier': sum(built_on(e, earlier) for e in ents)})
            growth[s_] = g
        res[fm] = {'source sha256': F['sha'], 'n': {str(L): len(F[L]) for L in (0, 1, 2, 3, 'control')},
                   'solved': {str(L): {a: cnt(L, a) for a in arms if not (L == 0 and not a.endswith(':none'))} for L in (0, 1, 2, 3, 'control')},
                   'library sizes (final)': {a: len(lib[fm][a]) for a in arms}, 'recursive library growth': growth}
    def pair(a, b, levels):
        ok = {(x['family'], x['task'], x['arm']): x['hidden_ok'] for x in rows if x['level'] in levels}
        tasks = sorted({(f, t) for f, t, arm in ok if arm == a})
        diffs = [int(ok[(f, t, a)]) - int(ok[(f, t, b)]) for f, t in tasks]
        rng = random.Random(0); boots = sorted(sum(rng.choice(diffs) for _ in diffs) for _ in range(4000)) if diffs else [0]
        fam_d = {f: sum(int(ok[(f2, t, a)]) - int(ok[(f2, t, b)]) for f2, t in tasks if f2 == f) for f in fams}
        return {'diff': sum(diffs), 'n': len(diffs), 'wins': diffs.count(1), 'losses': diffs.count(-1),
                'boot95': [boots[100], boots[3899]] if len(boots) > 3899 else None, 'per family': fam_d}
    paired = {}
    comps = [('full:none', 'ref:none', (1,)), ('full:none', 'ref:none', (0, 1, 2, 3)), ('full:none', 'ref:none', ('control',)),
             ('full:recursive', 'full:onestep', (2, 3)), ('full:recursive', 'full:none', (2, 3)), ('full:recursive', 'ref:recursive', (1, 2, 3)),
             ('ref:recursive', 'ref:onestep', (2, 3)), ('full:recursive', 'full:none', ('control',))]
    for a, b, levels in comps:
        if a in arms and b in arms:
            paired[f"{a} - {b} (levels {','.join(map(str, levels))})"] = pair(a, b, levels)
    out = {'seconds per task': seconds, 'workers': workers, 'K': K, 'families': res, 'paired': paired, 'total s': round(time.perf_counter() - T0, 1)}
    if show:
        out['libraries'] = {fm: {a: [dump(x) for x in lib[fm][a]] for a in arms} for fm in fams}
    Path(out_path).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'libraries'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
