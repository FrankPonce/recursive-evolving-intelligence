"""AB-1 v2: recursive cumulative abstraction over a graded curriculum (ADR 0003). Engine enumerator (exnihilo.search via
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
sys.path.insert(0, str(ENGINE)); sys.path.insert(0, str(ENGINE / 'examples')); sys.path.insert(0, str(HERE))
from exnihilo.cosmos import dump, infer, size, redundant, IDENT  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import HIGHER_OPS, higher_installed  # noqa: E402
from ca2_diag import solve, fits  # noqa: E402
from substrate_a4 import A4  # noqa: E402

K = 12
ARMS = ('none', 'onestep', 'recursive', 'onestep+')


def job(a):
    fam, arm, task, lib, seconds = a; t0 = time.perf_counter()
    with installed(A4), higher_installed(HIGHER_OPS):
        p = solve(task, [('list', b) for b in lib], seconds)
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
    out_path, seconds, workers, show = opt('--out', 'ab1v2-out.json'), opt('--seconds', 10.0), opt('--workers', 18), '--show' in argv
    fams = {}
    for f in files:
        d = json.load(open(f))
        fams[d['family']] = {'sha': d['source sha256'], **{L: [t for t in d['tasks'] if t['level'] == L] for L in (0, 1, 2, 3, 'control')}}
    T0 = time.perf_counter(); rows = []
    lib = {fm: {a: [] for a in ARMS} for fm in fams}; sols = {fm: {a: [] for a in ARMS} for fm in fams}
    added = {fm: [] for fm in fams}   # recursive arm: list of (round, entries added)
    s0 = {fm: [] for fm in fams}      # level-0 solutions (shared starting experience)
    for L in (0, 1, 2, 3):
        arms = ('none',) if L == 0 else ARMS
        r = run_round([(fm, a, t, lib[fm][a], seconds) for fm, F in fams.items() for t in F[L] for a in arms], workers, 10 + L)
        rows += r
        for fm in fams:
            for a in arms:
                sols[fm][a] += [x['program'] for x in r if x['family'] == fm and x['arm'] == a and x['fit']]
            if L == 0:
                s0[fm] = list(sols[fm]['none']); sols[fm]['onestep'], sols[fm]['recursive'], sols[fm]['onestep+'] = list(s0[fm]), list(s0[fm]), list(s0[fm])
                lib[fm]['onestep'] = add_new([], s0[fm], K); lib[fm]['recursive'] = list(lib[fm]['onestep'])
                added[fm].append((0, list(lib[fm]['onestep'])))
            elif L < 3:
                before = list(lib[fm]['recursive'])
                lib[fm]['recursive'] = add_new(before, sols[fm]['recursive'], K)
                added[fm].append((L, lib[fm]['recursive'][len(before):]))
            # size control tracks the recursive library's size, drawn from level-0 solutions only
            lib[fm]['onestep+'] = add_new([], s0[fm], len(lib[fm]['recursive']))
    rows += run_round([(fm, a, t, lib[fm][a], seconds) for fm, F in fams.items() for t in F['control'] for a in ('none', 'onestep', 'recursive')], workers, 20)
    res = {}
    for fm, F in fams.items():
        R = [x for x in rows if x['family'] == fm]
        cnt = lambda L, a: sum(x['hidden_ok'] for x in R if x['level'] == L and x['arm'] == a)
        depth = []
        for i, (rnd, ents) in enumerate(added[fm]):
            earlier = [e for _, es in added[fm][:i] for e in es]
            depth.append({'round': rnd, 'added': len(ents), 'built on earlier': sum(built_on(e, earlier) for e in ents)})
        res[fm] = {'source sha256': F['sha'], 'n': {str(L): len(F[L]) for L in (0, 1, 2, 3, 'control')},
                   'solved': {str(L): {a: cnt(L, a) for a in (('none',) if L == 0 else ARMS if L != 'control' else ('none', 'onestep', 'recursive'))}
                              for L in (0, 1, 2, 3, 'control')},
                   'library sizes (final)': {a: len(lib[fm][a]) for a in ARMS}, 'recursive library growth': depth}
    paired = {}
    for a, b, levels in (('recursive', 'onestep', (2, 3)), ('recursive', 'onestep+', (2, 3)), ('recursive', 'none', (2, 3)),
                         ('onestep', 'none', (1, 2, 3)), ('recursive', 'onestep', (3,)), ('recursive', 'none', ('control',)), ('onestep', 'none', ('control',))):
        ok = {(x['family'], x['task'], x['arm']): x['hidden_ok'] for x in rows if x['level'] in levels}
        tasks = sorted({(f, t) for f, t, arm in ok if arm == a})
        diffs = [int(ok[(f, t, a)]) - int(ok[(f, t, b)]) for f, t in tasks]
        rng = random.Random(0); boots = sorted(sum(rng.choice(diffs) for _ in diffs) for _ in range(4000)) if diffs else [0]
        fam_d = {f: sum(int(ok[(f2, t, a)]) - int(ok[(f2, t, b)]) for f2, t in tasks if f2 == f) for f in fams}
        paired[f"{a} - {b} (levels {','.join(map(str, levels))})"] = {
            'diff': sum(diffs), 'n': len(diffs), 'wins': diffs.count(1), 'losses': diffs.count(-1),
            'boot95': [boots[100], boots[3899]] if len(boots) > 3899 else None, 'per family': fam_d}
    out = {'seconds per task': seconds, 'workers': workers, 'K': K, 'families': res, 'paired': paired, 'total s': round(time.perf_counter() - T0, 1)}
    if show:
        out['libraries'] = {fm: {a: [dump(x) for x in lib[fm][a]] for a in ARMS} for fm in fams}
        out['solved ids'] = {fm: {a: sorted(x['task'] for x in rows if x['family'] == fm and x['arm'] == a and x['hidden_ok']) for a in ARMS} for fm in fams}
    Path(out_path).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k not in ('libraries', 'solved ids')}, indent=1))
    if show:
        print(json.dumps({'libraries': out['libraries'], 'solved ids': out['solved ids']}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
