"""The unit suites of a tree, one process per module (NATIVE-LOOKUP; PLAN.md).

    python suite.py TREE OUT.json JOBS [LIMIT] [--check LOG]      --check: REI_KERNEL_LOOKUP=check, violations and counts appended to LOG
A module that fails is run once more with nothing else running; the second outcome counts (a loaded machine can break a timing test)."""
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LIMIT_S = 1500


def main():
    tree, out, jobs = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), int(sys.argv[3])
    log = Path(sys.argv[sys.argv.index('--check') + 1]).resolve() if '--check' in sys.argv else None
    limit = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4].isdigit() else 0
    env = {k: v for k, v in os.environ.items() if not k.startswith('REI_')}
    if log: env.update(REI_KERNEL_LOOKUP='check', REI_KERNEL_LOOKUP_LOG=str(log))
    mods = [('tests', f.name) for f in sorted((tree / 'tests').glob('test_*.py'))] + [('engine/tests', f.name) for f in sorted((tree / 'engine/tests').glob('test_*.py'))]
    if limit: mods = [m for m in mods if m[1] in ('test_solver.py', 'test_native_lookup.py', 'test_seq_limits.py', 'test_work.py', 'test_strict.py', 'test_pulsar.py')][:limit]

    def run(m):
        engine = m[0] == 'engine/tests'                 # both suites as README.md runs them: the engine's from its own folder
        e = dict(env, PYTHONIOENCODING='utf-8')
        try:
            p = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', m[1]],
                               cwd=tree / 'engine' if engine else tree, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=LIMIT_S)
        except subprocess.TimeoutExpired:
            return {'ran': 0, 'bad': ['TIMEOUT']}
        text = p.stdout.decode('utf-8', 'replace'); ran = re.search(r'^Ran (\d+) test', text, re.M)
        bad = sorted(set(re.findall(r'^(?:FAIL|ERROR): (.+)$', text, re.M))) or ([] if p.returncode in (0, 5) else [f'exit {p.returncode}'])
        return {'ran': int(ran.group(1)) if ran else 0, 'bad': bad, **({'tail': text[-1500:]} if bad else {})}
    with ThreadPoolExecutor(jobs) as ex: R = dict(zip(['/'.join(m) for m in mods], ex.map(run, mods)))
    for m in mods:
        k = '/'.join(m)
        if R[k]['bad'] and R[k]['bad'] != ['TIMEOUT']: R[k] = dict(run(m), first=R[k]['bad'])
    out.write_text(json.dumps(R, indent=1), encoding='utf-8')
    print(out.name, 'modules', len(R), 'tests', sum(r['ran'] for r in R.values()), 'modules with failures', sum(bool(r['bad']) for r in R.values()))


if __name__ == '__main__': main()
