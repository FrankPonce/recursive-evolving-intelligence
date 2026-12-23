"""FAILURE-PROFILER planted validation (PLAN.md, step 2): tasks built so that one labelled cause holds, solved through the
same harness as the real run (bench_mode, REI_OBSERVE=DETAILED, same arm and budget), then labelled by profiler.py.
The real dev592 traces are read only after this check passes.

    python3 -I experiments/FAILURE-PROFILER/planted.py write DIR          # DIR/P0-io.json (the planted tasks)
    python3 -I experiments/FAILURE-PROFILER/planted.py check RUN_DIR DIR  # label RUN_DIR's planted rows; exit 1 on a miss

Causes whose conditions a real solve cannot be steered into on purpose (C4 knowledge not offered, C5 a fit discarded by
the acceptance guard or an MH2 hidden-valid group not chosen, C6 every stage's space ended, C8 a capped stage with
allowance left) are planted as synthetic traces in tests/test_failure_profiler.py instead.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profiler as P  # noqa: E402


def _noise(rng, lens, same_len=True):
    return [{'input': [rng.randint(1, 9) for _ in range(n)],
             'output': [rng.randint(20, 60) for _ in range(n if same_len else rng.randint(1, 5))]} for n in lens]


def tasks():
    rng = random.Random(20261222)
    out = []
    # C1: degenerate inputs (all zeros, even lengths): far more candidates repeat a behaviour than usual; outputs arbitrary
    out.append({'id': 'dup', 'cases': [{'input': [0] * n, 'output': o} for n, o in
                                       ((2, [5, 1, 4]), (4, [2]), (6, [6, 6, 3, 8]))],
                'hidden': [{'input': [0] * 8, 'output': [9, 1]}]})
    # C2 + C6 'search ran out': arbitrary outputs of varying length; no program fits, every search runs to its allowance
    cs = _noise(rng, [3, 4, 2, 5, 3], same_len=False)
    out.append({'id': 'noise', 'cases': cs[:4], 'hidden': cs[4:]})
    # C3: sorting fits 3 of the 4 visible cases; nothing fits all four
    out.append({'id': 'partial', 'cases': [{'input': [3, 1, 2], 'output': [1, 2, 3]}, {'input': [9, 4], 'output': [4, 9]},
                                           {'input': [5, 7, 6], 'output': [5, 6, 7]}, {'input': [8, 2, 5, 1], 'output': [0, 0, 0, 0]}],
                'hidden': [{'input': [6, 3], 'output': [3, 6]}]})
    # C7: three failed tasks with one visible signature ('len=' only: arbitrary outputs of the input's length)
    for k in 'abc':
        cs = _noise(rng, [3, 4, 2, 5, 3])
        out.append({'id': f'cluster-{k}', 'cases': cs[:4], 'hidden': cs[4:]})
    # control: solved (must not appear among the failed)
    out.append({'id': 'control', 'cases': [{'input': [3, 1, 2], 'output': [1, 2, 3]}, {'input': [9, 4], 'output': [4, 9]},
                                           {'input': [5, 7, 6], 'output': [5, 6, 7]}],
                'hidden': [{'input': [8, 2, 5, 1], 'output': [1, 2, 5, 8]}]})
    return out


# expected label per planted task (dev and REI views alike; ids carry bench_mode's 'P0:' session prefix)
EXPECT = {'P0:dup': {P.CAUSES[0]: 'present'},
          'P0:noise': {P.CAUSES[1]: 'present', P.CAUSES[5]: 'search ran out'},
          'P0:partial': {P.CAUSES[2]: 'present'},
          'P0:cluster-a': {P.CAUSES[6]: 'present'}, 'P0:cluster-b': {P.CAUSES[6]: 'present'},
          'P0:cluster-c': {P.CAUSES[6]: 'present'}}
SOLVED = ('P0:control',)


def check(run_dir, io_dir):
    rows = P.load_rows(run_dir); eps, libs = P.load_episodes(run_dir); tk = P.load_tasks(io_dir, 'P0-io.json')
    out, dev, rv = P.profile(rows, eps, tk, libs)
    miss = []
    for t in SOLVED:
        if t in dev:
            miss.append(f'{t}: expected solved, failed')
    for t, exp in EXPECT.items():
        for view, lab in (('dev', dev), ('rei', rv)):
            got = lab.get(t)
            if got is None:
                miss.append(f'{t} [{view}]: not among the failed'); continue
            for c, v in exp.items():
                if got.get(c) != v:
                    miss.append(f'{t} [{view}] {c}: expected {v}, got {got.get(c)}')
    rep = {'integrity': out['integrity'], 'expected_labels': sum(len(e) for e in EXPECT.values()) * 2 + len(SOLVED),
           'misses': miss, 'pass': not miss}
    print(json.dumps(rep, indent=1))
    return rep


def main(argv):
    if argv[0] == 'write':
        d = Path(argv[1]); d.mkdir(parents=True, exist_ok=True)
        (d / 'P0-io.json').write_text(json.dumps({'tasks': tasks()}), encoding='utf-8')
        print(f'{len(tasks())} planted tasks -> {d / "P0-io.json"}')
    elif argv[0] == 'check':
        rep = check(argv[1], argv[2])
        if len(argv) > 3:
            Path(argv[3]).write_text(json.dumps(rep, indent=1), encoding='utf-8')
        sys.exit(0 if rep['pass'] else 1)


if __name__ == '__main__':
    main(sys.argv[1:])
