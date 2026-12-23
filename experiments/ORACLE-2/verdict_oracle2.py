"""ORACLE-2 frozen verdict (experiments/ORACLE-2/PLAN.md; rule written before any result). CUSTODIAN-SIDE: reads the
staged family files only to map tasks to concept labels for COUNTS; prints keys, counts and flags only.

    python3 -I experiments/ORACLE-2/verdict_oracle2.py OUT FAMILIES_DIR [--unit-ok 0|1]

OUT/ss_<SET>_<ARM>/rows-w*.jsonl from bench_mode (SET: dev592, oracle1; ARM: A, D, B, P). U = tasks A leaves
hidden-unsolved (pooled over every staged set; each set also reported).
  BUILD  D solves >= 30 % of U, D - P on U >= 20 % of U, and D's wrong fits exceed A's by at most 2 % of all tasks
  DROP   D solves < 15 % of U
  MIXED  otherwise (stop there)
D is an UPPER BOUND on perfect teaching (the exact concepts, as opaque operators), not evidence that REI can name what
she lacks. Integrity: any worker error or any row error aborts as INCOMPLETE; tasks without a family record are counted
and excluded from U.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SETS = ['dev592', 'oracle1']
ARMS = ['A', 'D', 'B', 'P']


def rows(out, s, arm):
    d = out / f'ss_{s}_{arm}'
    if not d.exists():
        return None
    summ = d / 'summary.json'
    if summ.exists() and any('error' in w for w in json.loads(summ.read_text(encoding='utf-8')).get('workers', [])):
        raise SystemExit(f'INCOMPLETE: worker error in {d}')
    rs = {}
    for f in sorted(d.glob('rows-w*.jsonl')):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l); rs[r['id']] = r
    return rs


def main():
    import oracle2 as O
    out, fam_dir = Path(sys.argv[1]), sys.argv[2]
    unit_ok = '--unit-ok' not in sys.argv or sys.argv[sys.argv.index('--unit-ok') + 1] == '1'
    fams = O._families(fam_dir)
    alone = O.alone_tasks(fam_dir)
    R = {s: {a: rows(out, s, a) for a in ARMS} for s in SETS}
    staged = [s for s in SETS if all(R[s][a] is not None for a in ARMS)]
    if not staged or any(R[s][a] is None for s in staged for a in ARMS):
        print('INCOMPLETE: missing arms'); return 2
    errs = sum(1 for s in staged for a in ARMS for r in R[s][a].values() if 'error' in r)
    if errs:
        print(f'INCOMPLETE: {errs} row errors'); return 2
    hv = lambda r: r is not None and r.get('hidden_kernel') is True
    wrong = lambda r: r is not None and r.get('fit') is True and r.get('hidden_kernel') is False
    report = {}
    pool = {'N': 0, 'U': 0, 'no_family': 0, **{f'{a}_on_U': 0 for a in ARMS}, **{f'wrong_{a}': 0 for a in ARMS},
            **{f'loss_{a}': 0 for a in ARMS}}
    concept_rows = {}
    for s in staged:
        A = R[s]['A']; st = dict.fromkeys(pool, 0)
        for k, ra in A.items():
            info = (ra.get('oracle2') or {})
            if not info.get('task_found'):
                st['no_family'] += 1; continue
            st['N'] += 1
            for a in ARMS:
                st[f'wrong_{a}'] += wrong(R[s][a].get(k))
                if hv(ra) and not hv(R[s][a].get(k)):
                    st[f'loss_{a}'] += 1
            if not hv(ra):
                st['U'] += 1
                for a in ARMS:
                    st[f'{a}_on_U'] += hv(R[s][a].get(k))
                fk, rec = O.resolve(fams, k)                       # what a lesson could teach from (counts only)
                cs = O.task_concepts(fams[fk], rec) if rec else []
                for c in cs:
                    al = alone.get((fk, c), [])
                    solved = [x for x in al if hv(A.get(x))]
                    concept_rows.setdefault((fk, c), {'alone_tasks': len(al), 'alone_solved_by_A': len(solved), 'in_U_tasks': 0})
                    concept_rows[(fk, c)]['in_U_tasks'] += 1
        report[s] = st
        for kk in pool:
            pool[kk] += st[kk]
    U, N = pool['U'], pool['N']
    d_u, p_u = pool['D_on_U'], pool['P_on_U']
    checks = {'D solves >= 30% of U': d_u >= 0.30 * U, 'D - P on U >= 20% of U': (d_u - p_u) >= 0.20 * U,
              "D's wrong fits - A's <= 2% of tasks": (pool['wrong_D'] - pool['wrong_A']) <= 0.02 * N, 'unit gate': unit_ok}
    if not unit_ok:
        verdict = 'INVALID (unit gate failed)'
    elif d_u < 0.15 * U:
        verdict = 'DROP'
    elif all(checks.values()):
        verdict = 'BUILD'
    else:
        verdict = 'MIXED'
    cr = list(concept_rows.values())
    lesson = {'concepts_in_U_tasks': len(cr), 'with_an_alone_task': sum(1 for c in cr if c['alone_tasks']),
              'alone_task_solved_by_A': sum(1 for c in cr if c['alone_solved_by_A']),
              'alone_task_exists_but_A_fails_it': sum(1 for c in cr if c['alone_tasks'] and not c['alone_solved_by_A']),
              'no_alone_task': sum(1 for c in cr if not c['alone_tasks'])}
    print('| set | N | U | D on U | B on U | P on U | wrong A / D / B / P | losses vs A: D / B / P | no family |')
    print('|---|---|---|---|---|---|---|---|---|')
    for s, st in list(report.items()) + [('pooled', pool)]:
        print(f"| {s} | {st['N']} | {st['U']} | {st['D_on_U']} | {st['B_on_U']} | {st['P_on_U']} | "
              f"{st['wrong_A']} / {st['wrong_D']} / {st['wrong_B']} / {st['wrong_P']} | {st['loss_D']} / {st['loss_B']} / {st['loss_P']} | {st['no_family']} |")
    print('\nconcepts of the U tasks (what a lesson could teach from):', json.dumps(lesson))
    for k, v in checks.items():
        print(f'- {k}: {"PASS" if v else "FAIL"}')
    if U:
        print(f'- D on U {d_u}/{U} = {d_u / U:.1%}; D - P = {d_u - p_u} = {(d_u - p_u) / U:.1%}; B on U {pool["B_on_U"] / U:.1%}')
    print('\nD is an upper bound on perfect teaching (exact concepts as opaque operators), not evidence that REI can name '
          'what she lacks.')
    print(f'\nVERDICT: {verdict}')
    (out / 'verdict.json').write_bytes((json.dumps({'sets': report, 'pooled': pool, 'checks': checks, 'lesson': lesson,
                                                    'verdict': verdict}, indent=1) + '\n').encode())
    return 0


if __name__ == '__main__':
    sys.exit(main())
