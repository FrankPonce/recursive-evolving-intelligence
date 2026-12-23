"""External evaluation harness: an independent evaluator runs the FROZEN engine on PRIVATE tasks.

The development agents (the user, Claude, Astra) never see the tasks. This script never prints task contents. Its output
file holds only engine fingerprints, the task file's sha256, task ids replaced by salted hashes (unless --show-ids), and
per-arm, per-seed solved counts with paired bootstrap intervals. See REPLICATION.md.

  python examples/external_eval.py fingerprint
  python examples/external_eval.py check TASKS.json [--cases CASES.json]
  python examples/external_eval.py run TASKS.json OUT.json [--cases CASES.json] [--arms none,random6]
                                     [--memory STORE.json] [--seeds 10] [--trials 3000] [--workers 4] [--show-ids]

TASKS.json: [{"id": "...", "root": "text"|"list"|"records" (or a root of CASES.json),
              "cases": [{"input": <JSON>, "output": <JSON>}, ...]}, ...]   (2..64 cases per task)
CASES.json (optional): exploration roots {"name": {"train": [...], "probe": [...]}}; default: the built-in synthetic roots.
Arms: none (portfolio, empty library), random (blind), random6 (strong blind control), memory (portfolio + memory.POLICY
warm start from --memory), sham (same count/size/kind random programs), allmem (carry everything up to 48, no selection).
"""
import hashlib
import json
import random
import secrets
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path
from statistics import mean
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from exnihilo import memory as M  # noqa: E402
from exnihilo.cosmos import new_state, initial_cases, step, task_witnesses, bounded, kind, digest  # noqa: E402

ARMS = ('none', 'random', 'random6', 'memory', 'sham', 'allmem')


def fingerprint():
    try: commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip() or None
    except OSError: commit = None
    try: dirty = bool(subprocess.run(['git', 'status', '--porcelain', '--', 'exnihilo', 'examples/external_eval.py'], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    except OSError: dirty = None
    files = sorted((ROOT / 'exnihilo').glob('*.py')) + [Path(__file__)]
    return {'git_commit': commit, 'engine_modified_since_commit': dirty, 'python': sys.version.split()[0],
            'sha256': {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}


def load(tasks_path, cases_path=None):
    raw = Path(tasks_path).read_bytes(); tasks = json.loads(raw)
    cases = json.loads(Path(cases_path).read_text(encoding='utf-8')) if cases_path else initial_cases()
    s = new_state(0, cases); problems = []
    seen = {digest(x) for v in cases.values() for x in v['train'] + v['probe']}
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= 200: problems.append('need a list of 1..200 tasks')
    ids = set()
    for i, t in enumerate(tasks if isinstance(tasks, list) else []):
        tag = f'task #{i}'
        try:
            if t['id'] in ids: problems.append(f'{tag}: duplicate id')
            ids.add(t['id'])
            if t['root'] not in s['worlds']: problems.append(f'{tag}: root not among exploration roots {sorted(s["worlds"])}'); continue
            if not 2 <= len(t['cases']) <= 64: problems.append(f'{tag}: needs 2..64 cases')
            want = s['worlds'][t['root']]['kind']
            for e in t['cases']:
                bounded(e['input']); bounded(e['output'])
                if kind(e['input']) != want: problems.append(f'{tag}: input kind must be {want}'); break
            if len({digest(e['input']) for e in t['cases']}) != len(t['cases']): problems.append(f'{tag}: duplicate inputs')
            if any(digest(e['input']) in seen for e in t['cases']): problems.append(f'{tag}: an input equals an exploration input (the engine would have seen it)')
        except (KeyError, TypeError, ValueError) as err: problems.append(f'{tag}: malformed ({type(err).__name__})')
    return tasks, cases, hashlib.sha256(raw).hexdigest(), problems


def _job(a):
    arm, seed, trials, tasks, cases, store = a
    mode = {'random': 'random', 'random6': 'random6'}.get(arm, 'portfolio')
    s = new_state(seed, cases); s['mode'] = mode; imported = 0
    if arm in ('memory', 'sham', 'allmem'):
        kinds = {w['kind'] for w in s['worlds'].values()}
        pol = M.policy(M.RAW, budget=48) if arm == 'allmem' else M.POLICY
        chosen = M.select(store, kinds, 'external-eval', random.Random(seed), pol)
        imported = len(M.warm_start(s, store, chosen, pol, seed + 777 if arm == 'sham' else None))
    t0 = time.perf_counter()
    for _ in range(trials): step(s, mode=mode)
    seconds = time.perf_counter() - t0
    solved = sorted(task_witnesses(s, tasks))
    return {'arm': arm, 'seed': seed, 'solved': solved, 'n_solved': len(solved), 'imported': imported, 'seconds': seconds,
            'work': sum(t['work']['units'] for t in s['trials'])}


def boot(values):
    rng = random.Random(0); b = sorted(mean(rng.choices(values, k=len(values))) for _ in range(4000))
    return {'mean': mean(values), 'ci95': [b[99], b[3899]], 'n': len(values), 'positive': sum(v > 0 for v in values), 'negative': sum(v < 0 for v in values)}


def run(tasks_path, out, cases_path=None, arms=('none', 'random6'), memory=None, seeds=10, trials=3000, workers=4, show_ids=False):
    tasks, cases, task_sha, problems = load(tasks_path, cases_path)
    if problems: raise SystemExit('task file problems (contents not shown):\n  ' + '\n  '.join(problems))
    if Path(out).exists(): raise SystemExit('REFUSING: output exists (one-shot evaluation)')
    for a in arms:
        if a not in ARMS: raise SystemExit(f'unknown arm {a}')
    store = M.load(memory) if memory else None
    if any(a in ('memory', 'sham', 'allmem') for a in arms) and store is None: raise SystemExit('--memory STORE.json required')
    salt = secrets.token_hex(8); hide = (lambda i: i) if show_ids else (lambda i: hashlib.sha256(f'{salt}:{i}'.encode()).hexdigest()[:12])
    jobs = [(a, 7_000_000 + s, trials, tasks, cases, store) for a in arms for s in range(seeds)]
    t0 = time.perf_counter()
    with Pool(workers) as pool: rows = pool.map(_job, jobs)
    for r in rows: r['solved'] = [hide(i) for i in r['solved']]
    per_arm = {a: {'mean_solved': mean(r['n_solved'] for r in rows if r['arm'] == a),
                   'mean_seconds': mean(r['seconds'] for r in rows if r['arm'] == a),
                   'mean_work': mean(r['work'] for r in rows if r['arm'] == a)} for a in arms}
    paired = {}
    for a in arms:
        for b in arms:
            if a < b:
                d = [next(r['n_solved'] for r in rows if r['arm'] == a and r['seed'] == s) - next(r['n_solved'] for r in rows if r['arm'] == b and r['seed'] == s)
                     for s in sorted({r['seed'] for r in rows})]
                paired[f'{a}-minus-{b}'] = boot(d)
    result = {'schema': 'exnihilo-external-eval-v1', 'engine': fingerprint(), 'tasks_sha256': task_sha, 'n_tasks': len(tasks),
              'memory_sha256': hashlib.sha256(Path(memory).read_bytes()).hexdigest() if memory else None,
              'arms': list(arms), 'seeds': seeds, 'trials': trials, 'ids': 'plain' if show_ids else 'salted hashes (salt not stored)',
              'per_arm': per_arm, 'paired': paired, 'rows': rows, 'seconds': time.perf_counter() - t0}
    Path(out).write_text(json.dumps(result, indent=1), encoding='utf-8')
    return {k: result[k] for k in ('engine', 'tasks_sha256', 'n_tasks', 'per_arm', 'paired')}


def main(argv):
    if not argv: raise SystemExit(__doc__)
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    cmd = argv[0]
    if cmd == 'fingerprint': out = fingerprint()
    elif cmd == 'check':
        tasks, cases, sha, problems = load(argv[1], opt('--cases', None))
        out = {'tasks_sha256': sha, 'n_tasks': len(tasks) if isinstance(tasks, list) else None, 'problems': problems,
               'ok': not problems, 'note': 'Record tasks_sha256 publicly (e.g. an OSF preregistration) BEFORE running.'}
    elif cmd == 'run':
        out = run(argv[1], argv[2], opt('--cases', None), tuple(opt('--arms', 'none,random6').split(',')), opt('--memory', None),
                  int(opt('--seeds', 10)), int(opt('--trials', 3000)), int(opt('--workers', 4)), '--show-ids' in argv)
    else: raise SystemExit(__doc__)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
