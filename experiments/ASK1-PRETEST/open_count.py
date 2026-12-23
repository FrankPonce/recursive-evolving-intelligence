"""ASK-1 pre-test item 4, COUNTS ONLY: H12 concepts per task (the concepts a task lacks after ordinary lifelong learning,
which can reach E12 on its own), from ORACLE-2's existing rows. CUSTODIAN-SIDE (reads the staged family files).

    python3 -I experiments/ASK1-PRETEST/open_count.py ORACLE2_OUT FAMILIES_DIR GROUPS.json [OUT.json]
"""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments' / 'ORACLE-2'))


def main():
    import oracle2 as O
    from verdict_oracle2 import rows
    out, fam_dir, groups = Path(sys.argv[1]), sys.argv[2], json.loads(Path(sys.argv[3]).read_text(encoding='utf-8'))
    H = set(groups['H12'])
    fams = O._families(fam_dir)
    A, D = rows(out, 'dev592', 'A'), rows(out, 'dev592', 'D')
    hv = lambda r: r is not None and r.get('hidden_kernel') is True
    res = {'U_by_H12_count': collections.Counter(), 'D_solved_U_by_H12_count': collections.Counter(),
           'U_no_resolvable_concepts': 0}
    for k, ra in A.items():
        if hv(ra) or not (ra.get('oracle2') or {}).get('task_found'):
            continue
        fk, rec = O.resolve(fams, k)
        cs = O.task_concepts(fams[fk], rec)
        if not cs:
            res['U_no_resolvable_concepts'] += 1
        nh = sum(1 for c in cs if f'{fk}:{c}' in H)
        b = str(nh) if nh < 3 else '3+'
        res['U_by_H12_count'][b] += 1
        if hv(D.get(k)):
            res['D_solved_U_by_H12_count'][b] += 1
    rep = {k: (dict(sorted(v.items())) if isinstance(v, collections.Counter) else v) for k, v in res.items()}
    print(json.dumps(rep, indent=1))
    if len(sys.argv) > 4:
        Path(sys.argv[4]).write_bytes((json.dumps(rep, indent=1) + '\n').encode())


if __name__ == '__main__':
    main()
