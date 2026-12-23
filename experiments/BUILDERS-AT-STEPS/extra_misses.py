"""BUILDERS-AT-STEPS step 3, the 9 F misses and the 8 pre-test misses. CUSTODIAN ONLY; reported apart, decides nothing.

    py -3.12 experiments/BUILDERS-AT-STEPS/extra_misses.py OUT_F.json --f PROGRAMS KEY A0_OUT_F FULL
    py -3.12 experiments/BUILDERS-AT-STEPS/extra_misses.py OUT_P.json --pretest FAMILIES_DIR IO_DIR KEYS
    py -3.12 experiments/BUILDERS-AT-STEPS/extra_misses.py OUT.json --check          (made-up rows only)

Added by the custodian after the freeze; the frozen files are used unchanged (ceiling.one, ceiling.finish). It replaces the plan's
EXTRA.jsonl, which would have written a new copy of protected code: rows are built in memory and never stored. Committed before it
reads anything. Totals only; errors by built-in type name.

Rules fixed here before any count:
- F: selected as in FORM-CHECK (never held, reached by nothing, verified again on concept_screen.make_task, 6 to 11 nodes); 9 expected.
  The cases are that task's own (up to 8 visible, 12 hidden).
- Pre-test: the 8 concepts named by KEYS on ASK1-PRETEST's case set 0; its first 8 visible cases and all 32 hidden ones.
- The entry point is wrapped, because ceiling.py takes the last function of a source as the reference.
- Another number of rows than expected: counts are reported and marked so.
"""
import collections
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / 'experiments' / 'ASK1-PRETEST'), str(ROOT / 'experiments' / 'MBX-A0-S0-diagnostics')]
import ceiling as C  # noqa: E402
import steps as P  # noqa: E402


def wrap(source, name): return source + f'\n\ndef entry_point(xs):\n    return {name}(xs)\n'


def f_rows(programs, key, a0, full, n):
    import classify_aggregate as CA, concept_screen as CS, verify_programs as VP
    from rei import solver
    load = lambda p: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
    src = {r['id']: r['source'] for r in load(key)}; grp, rch = CA.groups_of(a0), CA.reached(a0, full); out = []
    for r in load(programs):
        if grp.get(r['id']) != 'never held' or rch.get(r['id']): continue
        try:
            env = {}; exec(src[r['id']], env)  # noqa: S102  (spent author code, custodian side)
            name = re.search(r'^def\s+(\w+)', src[r['id']], re.M).group(1); task = CS.make_task(env[name], int(r['id'][:8], 16))
            if task is None: n['selection: no task'] += 1; continue
            with solver.ab_ctx(), VP.rei_best_ops(), VP.a2_installed(): res, sz = VP.verify(r['program'], task)
        except Exception as e: n[f'selection error {P.error_name(e)}'] += 1; continue  # noqa: BLE001
        if res == 'hidden' and 6 <= sz <= 11: out.append(({'cases': task['cases'], 'hidden': task['hidden']}, [], wrap(src[r['id']], name)))
    return out


def pretest_rows(families, io, keys, n):
    import pretest as T
    keys = keys.split(','); fns = T.load_concepts(families, keys); out = []
    for k in keys:
        fam, label = k.split(':'); vis, hid = T.case_set(fns[k], k, 0, T.io_profile(io, fam))
        con = json.loads((Path(families) / f'{fam}.json').read_text(encoding='utf-8-sig'))['concepts']
        out.append(({'cases': vis[:8], 'hidden': hid}, [s for _, s in sorted(con.items())], f'def entry_point(xs):\n    return {label}(xs)\n'))
    return out


def made_up_rows():
    import made_up as M
    return [(t, list(M.CONCEPTS.values()), wrap(M.CODE[k], 'solve')) for k, t in M.tasks().items()]


def main(out, mode, *a):
    rei = P.ready(); n = collections.Counter()
    with P.solver.language():
        with P.silent(): rows = {'--f': f_rows, '--pretest': pretest_rows}[mode](*a, n) if mode != '--check' else made_up_rows()
        want = {'--f': 9, '--pretest': 8, '--check': 4}[mode]
        if len(rows) != want: n[f'rows are not the {want} expected'] += 1
        for task, sources, code in rows:
            try:
                with P.silent(): n.update(C.one(rei, task, sources, code))
            except (Exception, P.W.WorkExhausted, SystemExit, P.Stop) as e:  # noqa: BLE001
                n[f'error {P.error_name(e)}'] += 1
    C.finish(n, len(rows), False, out)


if __name__ == '__main__':
    try: main(*sys.argv[1:])
    except BaseException as e: sys.exit(f'stopped: {P.error_name(e)}')  # noqa: BLE001
