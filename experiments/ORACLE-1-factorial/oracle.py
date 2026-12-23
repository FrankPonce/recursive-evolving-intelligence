"""ORACLE-1: where is REI's bottleneck at L2/L3? Factorial oracle diagnostic (advisor's proposal; see PLAN.md).

Development families only. The authors' reference code is executed HERE, so run this with `python -I` from a folder
outside the repository (as materialize.py):
    python -I oracle.py FAMILY.json FAMILY-io.json OUT.json [--secs 10]

Phase 1: Rei (REI's default: named abstractions, memory, recursive library) learns L0 -> L1 -> L2 in order, exactly as
         the rei:named ablation arm.
Phase 2: no further learning. Every L2 and L3 task is solved under four conditions (same 10 s):
  A  current         her learned library, all entries offered
  B  acquisition     + the family's 6 ground-truth concepts as opaque operators (all offered; composition order not given)
  C  selection       only her OWN entries that match a concept the task uses (on the values the concept is applied to);
                     primitives and memory always available
  D  combined        the task's ground-truth concepts (+ C's matching entries), nothing else from the library
A solve = the first visible-fitting program also fits the 8 hidden cases.
"""
import json, re, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))


def main(fam_path, io_path, out_path, secs=10.0, debug=None):
    from rei.solver import Rei, language, ab_ctx, lib_name, ERR
    from exnihilo import cosmos
    from exnihilo.cosmos import execute, dump
    fam = json.load(open(fam_path, encoding='utf-8-sig')); d = json.load(open(io_path))
    env = {}
    for s in fam['concepts'].values():
        exec(s, env)
    code = {t['id']: t['code'] for t in fam['tasks']}
    cnames = sorted(fam['concepts'])

    def shape(tid):
        src = code[tid].strip()
        if re.fullmatch(r'def f\(xs\):\s*return (?:c\d\()+xs\)+', src): return 'chain'
        return 'zip' if 'zip' in src else ('concat' if ' + ' in src else 'other')

    def applied_values(tid, inputs):
        """The values each concept is applied to when the author's f runs on `inputs`."""
        log = {c: [] for c in cnames}; loc = dict(env)
        for c in cnames:
            loc[c] = (lambda c: lambda xs: (log[c].append(list(xs)), env[c](xs))[1])(c)
        exec(code[tid], loc)
        for x in inputs:
            loc['f'](list(x))
        return log

    def op_for(c):
        def fn(x):
            try:
                y = env[c](list(x))
            except Exception as e:  # noqa: BLE001  (author code: any failure is an operator error)
                raise ValueError(f'concept {c}: {type(e).__name__}')
            if not (isinstance(y, list) and all(type(v) is int for v in y)): raise ValueError('not an int list')
            return y
        return (('list',), 'list', fn)

    OPN = {c: f'd_oc{c[1:]}' for c in cnames}
    centry = {c: [OPN[c], ['input']] for c in cnames}
    rei = Rei()
    rows, phase1 = [], {}
    with language():
        for L in (0, 1, 2):
            for t in [t for t in d['tasks'] if t['level'] == L]:
                r = rei.solve(t, secs)
                if r['program'] is not None:
                    rei.learn(t, r['program'], r['via'], t['id'])
                phase1[t['id']] = bool(r['program'] is not None and r['ok'](t['hidden']))
            rei.consolidate()
        learned = list(rei.library)
        evals = [t for t in d['tasks'] if t['level'] in (2, 3) and (debug is None or t['id'] == debug)]
        matched = {}
        for t in evals:
            vals = applied_values(t['id'], [c['input'] for c in t['cases']])
            m = set()
            with ab_ctx(), rei._named():
                for c in [c for c in cnames if vals[c]]:
                    want = [env[c](list(v)) for v in vals[c]]
                    for e in learned:
                        try:
                            if all(dump(execute(e, v, {})) == dump(w) for v, w in zip(vals[c], want)): m.add(lib_name(e)); break
                        except ERR:
                            pass
            matched[t['id']] = (m, [c for c in cnames if vals[c]])
        for cond in ('A', 'B', 'C', 'D'):
            for t in evals:
                m, used = matched[t['id']]
                if cond in ('A', 'C'):
                    rei.library = list(learned)
                elif cond == 'B':
                    rei.library = list(learned) + [centry[c] for c in cnames]
                else:
                    rei.library = list(learned) + [centry[c] for c in used]
                chosen = None if cond in ('A', 'B') else (m if cond == 'C' else m | {lib_name(centry[c]) for c in used})
                rei.relevance = chosen is not None
                if chosen is not None:
                    rei.select = (lambda s: (lambda task: set(s)))(chosen)
                for c in (cnames if cond == 'B' else used if cond == 'D' else []):
                    cosmos.OPS[OPN[c]] = op_for(c)
                t0 = time.perf_counter()
                try:
                    r = rei.solve(t, secs); ok = bool(r['program'] is not None and r['ok'](t['hidden'])); fit = r['program'] is not None; via = r['via']
                except ERR as e:
                    ok, fit, via = False, False, f'error:{type(e).__name__}'
                finally:
                    for c in cnames: cosmos.OPS.pop(OPN[c], None)
                if debug: print(cond, sorted(chosen or []), used, via, ok, r.get('program') if fit else None, file=sys.stderr)
                rows.append({'cond': cond, 'task': t['id'], 'level': t['level'], 'shape': shape(t['id']), 'used': len(used),
                             'own matched': len(m), 'fit': fit, 'hidden_ok': ok, 'via': via, 'wall': round(time.perf_counter() - t0, 2)})
    summ = {c: {f'L{L}': sum(r['hidden_ok'] for r in rows if r['cond'] == c and r['level'] == L) for L in (2, 3)} for c in 'ABCD'}
    for c in 'ABCD':
        summ[c]['L3 chain'] = sum(r['hidden_ok'] for r in rows if r['cond'] == c and r['level'] == 3 and r['shape'] == 'chain')
    out = {'family': d['family'], 'source sha256': d['source sha256'], 'secs': secs, 'library learned': len(learned),
           'phase 1 (L0-L2) solved': sum(phase1.values()), 'n': {f'L{L}': sum(t['level'] == L for t in evals) for L in (2, 3)},
           'L3 chains': sum(1 for t in evals if t['level'] == 3 and shape(t['id']) == 'chain'),
           'L3 tasks with all used concepts matched by own entries': sum(1 for t in evals if t['level'] == 3 and len(matched[t['id']][0]) >= len(matched[t['id']][1])),
           'solved': summ, 'rows': rows}
    Path(out_path).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], a[2], float(a[a.index('--secs') + 1]) if '--secs' in a else 10.0,
         a[a.index('--debug') + 1] if '--debug' in a else None)
