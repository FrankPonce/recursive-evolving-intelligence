"""ONE-MEM STAGE 2 verdict (STAGE2.md, frozen before it runs): experiments/ONE-MEM/verdict.py's rule and reports, unchanged,
on the 2 spent F streams (F0-F3:XYZW, F4-F7:XYZW), ONE run on the same tree. Only the expected stream count (2) and the
wording of the outcome differ.

    python -I experiments/ONE-MEM/stage2_verdict.py --runs RUNS --det DET --ref ONE_DIR [--unit-ok 1] [--out v.json] [--smoke]
Outcomes: STAGE 2 PASSES (net > 0 and the distinct-task sign test p < 0.05), PROMISING (net > 0, p >= 0.05),
NOT CONFIRMED (net <= 0), or NO VERDICT (a gate failed).
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    smoke = '--smoke' in argv
    argv = [a for a in argv if a != '--smoke']
    spec = importlib.util.spec_from_file_location('one_mem_verdict_stage2', HERE / 'verdict.py')
    V = importlib.util.module_from_spec(spec); spec.loader.exec_module(V)
    if not smoke:
        V.N_STREAMS = 2                                  # stage 2's design: 2 streams x 8 sessions
    out = argv[argv.index('--out') + 1] if '--out' in argv else str(HERE / '_stage2_verdict.json')
    if '--out' not in argv:
        argv += ['--out', out]
    rc = V.main(argv + ['--same-tree'] + ([] if smoke else ['--n-streams', '2', '--n-sessions', '8']))
    r = json.loads(Path(out).read_text(encoding='utf-8'))
    v = r['verdict']
    v = (v.replace('GOES FORWARD: ONE+MEMORY to stage 2 (spent F0-F7, custodian-run)', 'STAGE 2 PASSES: ONE+MEMORY confirmed on the spent F streams')
          .replace('DROPPED (net not above 0)', 'NOT CONFIRMED (net not above 0)'))
    r['verdict'] = v
    Path(out).write_text(json.dumps(r, indent=1, default=str), encoding='utf-8')
    print(f'\nSTAGE 2 VERDICT: {v}')
    return rc


if __name__ == '__main__':
    sys.exit(main())
