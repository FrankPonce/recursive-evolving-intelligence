"""ORACLE-2 follow-up split, COUNTS ONLY, from the existing rows (no new run). CUSTODIAN-SIDE: reads the staged family
files to map tasks to concept labels; prints counts only (no concept, task or program content).

    python3 -I experiments/ORACLE-2/split_counts.py OUT FAMILIES_DIR [OUT.json]

For the U tasks (A hidden-unsolved) that D solves: how many use only concepts whose alone task A already solves
("learnable now"), only concepts whose alone task A fails ("needs easier lessons"), or a mix; and the same split by
the number of concepts per task. The U tasks D does not solve get the same split, for comparison.
"""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def main():
    import oracle2 as O
    from verdict_oracle2 import rows
    out, fam_dir = Path(sys.argv[1]), sys.argv[2]
    fams = O._families(fam_dir)
    alone = O.alone_tasks(fam_dir)
    A, D = rows(out, 'dev592', 'A'), rows(out, 'dev592', 'D')
    hv = lambda r: r is not None and r.get('hidden_kernel') is True
    solved_alone = {fc: any(hv(A.get(x)) for x in xs) for fc, xs in alone.items()}
    res = {'D_solved': collections.Counter(), 'D_unsolved': collections.Counter(),
           'D_solved_by_n': collections.defaultdict(collections.Counter),
           'D_unsolved_by_n': collections.defaultdict(collections.Counter)}
    for k, ra in A.items():
        if hv(ra) or not (ra.get('oracle2') or {}).get('task_found'):
            continue
        fk, rec = O.resolve(fams, k)
        cs = O.task_concepts(fams[fk], rec)
        flags = [solved_alone.get((fk, c), False) for c in cs]
        cls = 'no concepts' if not cs else ('only A-learnable' if all(flags) else ('only A-unsolved' if not any(flags) else 'mixed'))
        side = 'D_solved' if hv(D.get(k)) else 'D_unsolved'
        res[side][cls] += 1
        res[side + '_by_n'][len(cs)][cls] += 1
    rep = {'D_solved': dict(res['D_solved']), 'D_unsolved': dict(res['D_unsolved']),
           'D_solved_by_n_concepts': {n: dict(v) for n, v in sorted(res['D_solved_by_n'].items())},
           'D_unsolved_by_n_concepts': {n: dict(v) for n, v in sorted(res['D_unsolved_by_n'].items())}}
    print(json.dumps(rep, indent=1))
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_bytes((json.dumps(rep, indent=1) + '\n').encode())


if __name__ == '__main__':
    main()
