"""WHY-MISSED control on MADE-UP families only: the whole chain (bench_mode with the tool off and on, the report, the kill test).

    python3 -I experiments/WHY-MISSED/control.py OUT --backend native3 [--seconds 3] [--workers 2]

Exit 1 unless: rows with the tool off and on are identical; every failure has one cause; the hard concept's task fails at
its first step and is not blamed on anything the tool cannot know; the why rows hold only the allowed keys and fixed
phrases; and the kill test runs, claims the hard concept, not the easy one, and opens its tasks.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
ARM = 'NEW+ALL+M2r+W2'
HARD = 'def hard(xs):\n    return [(3 * x * x + x + 11) % 23 for x in xs][::-1]'
FAMS = {'X0': {'family': 'X0', 'concepts': {'hard': HARD, 'easy': 'def easy(xs):\n    return sorted(xs)',
                                            'third': 'def third(xs):\n    return [x for x in xs if x % 3 == 1]'},
               'sessions': {'A': [{'id': 'X0-A-L0-01', 'level': 0, 'code': 'def f(xs):\n    return hard(xs)'},
                                  {'id': 'X0-A-L1-01', 'level': 1, 'code': 'def f(xs):\n    return hard(easy(xs))'},
                                  {'id': 'X0-A-L1-02', 'level': 1, 'code': 'def f(xs):\n    return third(xs)'},
                                  {'id': 'X0-A-L2-01', 'level': 2, 'code': 'def f(xs):\n    return hard(third(xs))'},
                                  {'id': 'X0-A-L2-02', 'level': 2, 'code': 'def f(xs):\n    return easy(third(xs)) + third(xs)'},
                                  {'id': 'X0-A-L0-02', 'level': 0, 'code': 'def f(xs):\n    return easy(xs)'}],
                            'B': [{'id': 'X0-B-L1-01', 'level': 1, 'code': 'def f(xs):\n    return easy(hard(xs)) + easy(xs)'}]}}}
XS = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6], [4, 6, 11, 5, 0]]
HID = [[4, 0, 6, 2], [1, 9], [8, 3, 3]]
ROW_KEYS = {'level', 'single_concept', 'stored', 'id', 'arm', 'solved', 'n_steps', 'n_produced', 'observer_errors', 'steps', 'first', 'inner', 'inner_reason', 'cause', 'reason', 'error'}
STEP_KEYS = {'called', 'not_offered', 'right_before', 'wrong_before', 'kind', 'produced', 'stages', 'owned', 'offered', 'buildable', 'asked_levels', 'needs_level', 'done_level', 'witness_level', 'cid'}
WORDS = re.compile(r'[A-Za-z0-9 ,:()+_-]*\Z')


def make(d):
    (d / 'families').mkdir(parents=True, exist_ok=True); (d / 'io').mkdir(exist_ok=True)
    for k, v in FAMS.items():
        (d / 'families' / f'{k}.json').write_text(json.dumps(v), encoding='utf-8')
        for s, ts in v['sessions'].items():
            out = []
            for t in ts:
                env = {}
                for c in v['concepts'].values(): exec(c, env)  # noqa: S102  (the made-up code above)
                exec(t['code'], env)  # noqa: S102
                out.append({'id': t['id'], 'level': t['level'], **{n: [{'input': x, 'output': env['f'](list(x))} for x in q] for n, q in (('cases', XS), ('hidden', HID))}})
            (d / 'io' / f'{k}{s}-io.json').write_text(json.dumps({'tasks': out}), encoding='utf-8')


def private(rows):
    """keys or strings a why row must not have"""
    bad = []
    for r in rows:
        bad += [k for k in r if k not in ROW_KEYS]
        bad += [k for s in r.get('steps') or [] for k in s if k not in STEP_KEYS]
        for v in [r.get('reason'), r.get('inner_reason'), r.get('stored')] + [x for s in r.get('steps') or [] for x in s['stages'] + [s.get('buildable'), s.get('not_offered')]]:
            if isinstance(v, str) and not WORDS.match(v): bad.append('string')
    return bad


def main(argv):
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--backend', default='native3')
    ap.add_argument('--seconds', type=float, default=3.0); ap.add_argument('--workers', type=int, default=2); a = ap.parse_args(argv)
    d = Path(a.out).resolve(); d.mkdir(parents=True, exist_ok=True); make(d)
    env = {k: v for k, v in os.environ.items() if not k.startswith('REI_')}; env.update(PYTHONIOENCODING='utf-8', OMP_NUM_THREADS='1')
    io = ['--io-dir', str(d / 'io'), '--io-glob', 'X0?-io.json']

    def run(*c, **extra):
        r = subprocess.run([sys.executable, '-I', *map(str, c)], cwd=ROOT, env={**env, **extra}, capture_output=True, text=True, encoding='utf-8')
        if r.returncode: print((r.stdout + r.stderr)[-3000:]); raise SystemExit(f'CONTROL FAILED: {Path(c[0]).name} exited {r.returncode}')
        return r.stdout
    BM = ROOT / 'experiments' / 'EXT-3' / 'bench_mode.py'
    opt = [*io, '--arms', ARM, '--budget', f'work:{a.seconds}', '--backend', a.backend, '--workers', a.workers, '--no-compile']
    run(BM, d / 'off', *opt)
    run(BM, d / 'on', *opt, REI_WHY_FAMILIES=str(d / 'families'), REI_WHY_CANDS='20000')
    run(ROOT / 'experiments' / 'FAILURE-PROFILER' / 'identity.py', d / 'off', d / 'on')
    run(HERE / 'predict.py', d / 'on', d / 'pred', *io, '--families', d / 'families', '--backend', a.backend, '--workers', a.workers, '--seconds', a.seconds)
    lo = ['--io-dir', d / 'io', '--arms', 'ON', '--budget', a.seconds, '--backend', a.backend, '--workers', 1]
    why = {'REI_WHY_STREAMS': 'X0', 'REI_WHY_FAMILIES': str(d / 'families'), 'REI_WHY_CANDS': '20000'}
    run(HERE / 'learn.py', d / 'learn', *lo, **why)
    run(HERE / 'learn.py', d / 'learn_off', *lo, REI_WHY_STREAMS='X0', REI_WHY_OFF='1')
    run(ROOT / 'experiments' / 'FAILURE-PROFILER' / 'identity.py', d / 'learn_off', d / 'learn')
    import why_report as WR
    rows = WR.load(d / 'on'); by = {k[1]: r for k, r in rows.items()}; rep = WR.count(rows); lrows = WR.load(d / 'learn'); lrep = WR.count(lrows); v = json.loads((d / 'pred' / 'verdict.json').read_text())
    pred = {r['id']: r for r in map(json.loads, (d / 'pred' / 'pred.jsonl').read_text().splitlines())}
    h, two, e = by['X0A:X0-A-L0-01'], by['X0A:X0-A-L1-01'], by['X0A:X0-A-L0-02']; p2 = pred.get('X0A:X0-A-L1-01', {})
    checks = {'all tasks recorded': len(rows) == 7 == len(lrows), 'one cause per failure': sum(rep['causes'].values()) == rep['failures'] and sum(lrep['causes'].values()) == lrep['failures'],
              'no tool error': all(x['tool_errors'] == x['observer_errors'] == 0 for x in (rep, lrep)),
              'easy task solved': e['solved'], 'hard task fails at step 0': not h['solved'] and h['first'] == 0 and h['cause'] == '?',
              'two-step task fails at the hard step': not two['solved'] and two['first'] == 1 and two['steps'][0]['produced'],
              'private': not private(rows.values()) and not private(lrows.values()),
              'learning run: every fitting answer has a stored record': all(r['stored'] for r in lrows.values() if r['solved'] or r.get('cause') == 'f'),
              'learning run: a concept right before is found again': any(s.get('right_before') for r in lrows.values() if r['level'] == 2 for s in r['steps']), 'kill test ran': v['errors'] == 0 and v['drawn'] >= 2,
              'claims only the hard concept, and it opens the task': p2.get('claimed') == 1 and p2.get('concepts') == 2 and p2.get('claim_opens') is True}
    print('\n'.join(WR.lines([('default', rep), ('learning', lrep)])))
    for k, ok in checks.items(): print(f"{'PASS' if ok else 'FAIL'}  {k}")
    ok = all(checks.values()); print('WHY-MISSED CONTROL', 'PASSED' if ok else 'FAILED', a.backend)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
