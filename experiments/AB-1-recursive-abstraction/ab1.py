"""AB-1: recursive cumulative abstraction (ADR 0003). Uses the engine's own enumerator (exnihilo.search) and CA2's
compressor (examples/ca2_diag.compress, unchanged). AGGREGATES ONLY unless --show (development families only).

Per family, three rounds (REI's own experience feeds each next round):
  R1  level-1 tasks, plain enumeration                      -> solutions S1 -> lib1 = compress(S1, 8), lib1x = compress(S1, 16)
  R2  level-2 tasks with arms none / lib1                    -> solutions S2 (lib1 arm; REI's own) ->
      lib2 = lib1 + top-8 of compress(S1 + S2) not already in lib1      (the recursive library)
  R3  level-3 tasks with arms none / lib1 / lib1x / lib2; control tasks with none / lib1 / lib2
A task counts as solved if the first program that fits its 8 visible cases also fits its 8 hidden cases.
Equal wall-clock per task (--seconds); all jobs of a round run shuffled in one pool.
Recursion is measured directly: a lib2 entry is "built on" lib1 if it contains a lib1 body as a proper subtree.

    python ab1.py run IO1.json [IO2.json ...] --out OUT.json [--seconds 10] [--workers 18] [--show]
"""
from __future__ import annotations

import json, random, sys, time
from multiprocessing import Pool
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[2] / 'engine'
sys.path.insert(0, str(ENGINE)); sys.path.insert(0, str(ENGINE / 'examples'))
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
from ca2_diag import solve, fits, compress  # noqa: E402


def job(a):
    fam, arm, task, lib, seconds = a; t0 = time.perf_counter()
    with installed(A3), higher_installed(HIGHER_OPS):
        p = solve(task, [('list', b) for b in lib], seconds)
        ok = p is not None and fits(p, task['hidden'])
    return {'family': fam, 'arm': arm, 'task': task['id'], 'level': task['level'], 'fit': p is not None, 'hidden_ok': ok,
            'program': p, 'seconds': round(time.perf_counter() - t0, 2)}


def run_round(jobs, workers, seed):
    random.Random(seed).shuffle(jobs)
    with Pool(workers) as pool:
        return list(pool.imap_unordered(job, jobs))


def subtrees(q):
    yield q
    for c in q[1:]:
        if isinstance(c, list):
            yield from subtrees(c)


def built_on(entry, base):
    keys = {dump(b) for b in base}
    return any(dump(s) in keys for s in list(subtrees(entry))[1:])


def main(argv):
    flagged = {i + 1 for i, a in enumerate(argv) if a.startswith('--')}
    files = [a for i, a in enumerate(argv) if i >= 1 and i not in flagged and a.endswith('.json')]
    opt = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
    out_path, seconds, workers, show = opt('--out', ''), opt('--seconds', 10.0), opt('--workers', 18), '--show' in argv
    fams = {}
    for f in files:
        d = json.load(open(f)); out_path = out_path or 'ab1-out.json'
        lv = lambda L: [t for t in d['tasks'] if t['level'] == L]
        fams[d['family']] = {'sha': d['source sha256'], 'L1': lv(1), 'L2': lv(2), 'L3': lv(3), 'C': lv('control')}
    T0 = time.perf_counter(); rows = []
    # R1
    r = run_round([(fm, 'none', t, [], seconds) for fm, F in fams.items() for t in F['L1']], workers, 1); rows += r
    libs = {}
    for fm in fams:
        S1 = [x['program'] for x in r if x['family'] == fm and x['fit']]
        libs[fm] = {'S1': S1}
        libs[fm]['lib1'] = compress(S1, 8); libs[fm]['lib1x'] = compress(S1, 16)
    # R2
    jobs = [(fm, arm, t, libs[fm].get(arm, []), seconds) for fm, F in fams.items() for t in F['L2'] for arm in ('none', 'lib1')]
    r = run_round(jobs, workers, 2); rows += r
    for fm in fams:
        S2 = [x['program'] for x in r if x['family'] == fm and x['arm'] == 'lib1' and x['fit']]
        cand = compress(libs[fm]['S1'] + S2, 8 + len(libs[fm]['lib1']))
        have = {dump(b) for b in libs[fm]['lib1']}
        libs[fm]['lib2'] = libs[fm]['lib1'] + [c for c in cand if dump(c) not in have][:8]
        libs[fm]['n_S2'] = len(S2)
    # R3 + controls
    jobs = [(fm, arm, t, libs[fm][arm] if arm != 'none' else [], seconds) for fm, F in fams.items() for t in F['L3'] for arm in ('none', 'lib1', 'lib1x', 'lib2')]
    jobs += [(fm, arm, t, libs[fm][arm] if arm != 'none' else [], seconds) for fm, F in fams.items() for t in F['C'] for arm in ('none', 'lib1', 'lib2')]
    rows += run_round(jobs, workers, 3)
    # aggregate
    res = {}
    for fm, F in fams.items():
        R = [x for x in rows if x['family'] == fm]
        cnt = lambda lvl, arm: sum(x['hidden_ok'] for x in R if x['level'] == lvl and x['arm'] == arm)
        new2 = libs[fm]['lib2'][len(libs[fm]['lib1']):]
        res[fm] = {'source sha256': F['sha'], 'n': {k: len(F[k]) for k in ('L1', 'L2', 'L3', 'C')},
                   'L1 none': cnt(1, 'none'), 'L1 fit (S1)': len(libs[fm]['S1']),
                   'L2': {a: cnt(2, a) for a in ('none', 'lib1')}, 'L2 fit by lib1 (S2)': libs[fm]['n_S2'],
                   'L3': {a: cnt(3, a) for a in ('none', 'lib1', 'lib1x', 'lib2')},
                   'control': {a: cnt('control', a) for a in ('none', 'lib1', 'lib2')},
                   'library sizes': {'lib1': len(libs[fm]['lib1']), 'lib1x': len(libs[fm]['lib1x']), 'lib2': len(libs[fm]['lib2'])},
                   'lib2 new entries built on lib1': sum(built_on(e, libs[fm]['lib1']) for e in new2), 'lib2 new entries': len(new2)}
    paired = {}
    for a, b, lvl in (('lib2', 'lib1', 3), ('lib2', 'none', 3), ('lib1', 'none', 3), ('lib1x', 'lib1', 3), ('lib2', 'lib1x', 3), ('lib1', 'none', 2),
                      ('lib2', 'none', 'control'), ('lib1', 'none', 'control')):
        ok = {(x['family'], x['task'], x['arm']): x['hidden_ok'] for x in rows if x['level'] == lvl}
        tasks = sorted({(f, t) for f, t, _ in ok})
        diffs = [int(ok[(f, t, a)]) - int(ok[(f, t, b)]) for f, t in tasks]
        rng = random.Random(0); boots = sorted(sum(rng.choice(diffs) for _ in diffs) for _ in range(4000)) if diffs else [0]
        paired[f'{a} - {b} (level {lvl})'] = {'diff': sum(diffs), 'n': len(diffs), 'wins': diffs.count(1), 'losses': diffs.count(-1),
                                              'boot95': [boots[100], boots[3899]] if len(boots) > 3899 else None,
                                              'families positive': sum(sum(int(ok[(f, t, a)]) - int(ok[(f, t, b)]) for f2, t in tasks if f2 == f) > 0 for f in fams)}
    out = {'seconds per task': seconds, 'workers': workers, 'families': res, 'paired': paired, 'total s': round(time.perf_counter() - T0, 1)}
    if show:
        out['libraries'] = {fm: {k: [dump(x) for x in libs[fm][k]] for k in ('lib1', 'lib2')} for fm in fams}
    Path(out_path).write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k != 'libraries'}, indent=1))
    if show:
        print(json.dumps(out['libraries'], indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
