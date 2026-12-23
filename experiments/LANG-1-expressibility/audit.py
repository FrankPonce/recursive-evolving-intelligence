"""LANG-1: expressibility audit of the authors' concepts (development families; see PLAN.md). Run with `python -I` from
a folder outside the repository; the authors' code is executed here.
    python -I audit.py FAMILY.json FAMILY-io.json OUT.json
For each concept c1..c6:
  in_library   after REI (default Rei) learns L0 -> L2 as in ORACLE-1 phase 1, one of her entries equals the concept
               on 50 random inputs
  alone_10     a fresh REI without a library, given the concept as a task (8 random visible cases), finds a program
               that is right on 50 random hidden inputs within 10 s
  alone_120    the same with 120 s
The found program (if any) and the concept's source go to OUT.json (outside the repository; development material)."""
import json, random, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def inputs(seed, n):
    rng = random.Random(seed); out, seen = [], set()
    while len(out) < n:
        x = [rng.randrange(100) for _ in range(rng.randint(3, 9))]
        if tuple(x) not in seen: seen.add(tuple(x)); out.append(x)
    return out


def main(fam_path, io_path, out_path):
    from rei.solver import Rei, language, ab_ctx, ERR
    from exnihilo.cosmos import execute, dump
    fam = json.load(open(fam_path, encoding='utf-8-sig')); d = json.load(open(io_path)); env = {}
    for s in fam['concepts'].values(): exec(s, env)
    learner = Rei(); fresh = Rei(library=False)
    res = {}
    with language():
        for L in (0, 1, 2):
            for t in [t for t in d['tasks'] if t['level'] == L]:
                r = learner.solve(t, 10.0)
                if r['program'] is not None: learner.learn(t, r['program'], r['via'], t['id'])
            learner.consolidate()
        for c in sorted(fam['concepts']):
            vis, hid = inputs(f'{c}:v', 8), inputs(f'{c}:h', 50)
            try:
                task = {'cases': [{'input': x, 'output': env[c](list(x))} for x in vis]}
                hidden = [{'input': x, 'output': env[c](list(x))} for x in hid]
            except Exception as e:  # noqa: BLE001
                res[c] = {'error': type(e).__name__}; continue
            inlib = False
            with ab_ctx(), learner._named():
                for e in learner.library:
                    try:
                        if all(dump(execute(e, h['input'], {})) == dump(h['output']) for h in hidden + task['cases']): inlib = True; break
                    except ERR: pass
            row = {'in_library': inlib, 'source': fam['concepts'][c]}
            for secs in (10.0, 120.0):
                t0 = time.perf_counter(); r = fresh.solve(task, secs)
                ok = bool(r['program'] is not None and r['ok'](hidden))
                row[f'alone_{int(secs)}'] = ok; row[f'program_{int(secs)}'] = r['program'] if r['program'] is not None else None
                row[f'fit_visible_{int(secs)}'] = r['program'] is not None; row[f'wall_{int(secs)}'] = round(time.perf_counter() - t0, 1)
                if ok: break                                  # found at 10 s: no need for 120 s
            res[c] = row
    Path(out_path).write_text(json.dumps({'family': d['family'], 'concepts': res}, indent=1))
    print(json.dumps({'family': d['family'], **{c: [int(v.get('in_library', 0)), int(v.get('alone_10', 0)), int(v.get('alone_120', v.get('alone_10', 0)))] for c, v in res.items()}}))


if __name__ == '__main__':
    main(*sys.argv[1:4])
