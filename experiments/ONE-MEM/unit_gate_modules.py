"""ONE-MEM rerun unit gate on experiments/NATIVE-LOOKUP/suite.py's output (one process per module, a failing module run
once more alone): passes if every module ran at least one test and none failed, apart from the known set.

    python3 -I experiments/ONE-MEM/unit_gate_modules.py SUITE_OUT.json [--no-git] [--no-numpy]
Known set: engine/tests/test_eh2a1.py (fails on main too); tests/test_paper_sources.py only with --no-git (an archive
without git history); test_eden1 / test_eden3d / test_liquid only with --no-numpy. suite.py treats a module that runs
nothing (exit 5) as passing; here a module with 0 tests run counts as FAILED. Exit 0 = the gate passes.
"""
import json
import sys


def main(argv):
    r = json.load(open(argv[0], encoding='utf-8'))
    known = {'engine/tests/test_eh2a1.py'}
    if '--no-git' in argv:
        known.add('tests/test_paper_sources.py')
    if '--no-numpy' in argv:
        known |= {'tests/test_eden1.py', 'tests/test_eden3d.py', 'tests/test_liquid.py'}
    failed = {m: v.get('bad') or ['ran 0 tests'] for m, v in r.items() if (v.get('bad') or not v.get('ran')) and m not in known}
    print(json.dumps({'modules': len(r), 'tests': sum(v.get('ran', 0) for v in r.values()), 'known set': sorted(known),
                      'known modules failing': sorted(m for m in known if m in r and (r[m].get('bad') or not r[m].get('ran'))),
                      'failed (gate)': failed}, indent=1))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
