"""TEXT-ABILITIES: the writer's check of the task file (FORMAT.md). Prints counts, the SHA-256 and the position of faults, never a task.

    python -I check_tasks.py tasks.jsonl solutions.py
"""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

N_CONST = {'T1': 1, 'T2': 2, 'T3': 1, 'T4': 2}
EXTRA = {'T1': 1, 'T2': 2, 'T3': 1, 'T4': 2, 'T8': 1, 'T10': 1, 'T11': 1}     # arguments the control has more than the test


def args(t, x): return list(x) if t['types']['in'].startswith('Pack[') else [x]


def faults(tasks, functions):
    out = []
    try: C.check_design(tasks)
    except ValueError as e: out.append(str(e))
    for n, t in enumerate(tasks, 1):
        def bad(why): out.append(f'line {n}: {why}')
        if len(t['cases']) != 5 or len(t['hidden']) != 10: bad('5 visible and 10 unseen cases are needed')
        every = t['cases'] + t['hidden']; ins = [repr(c['input']) for c in every]
        if len(set(ins)) != len(ins): bad('an input occurs twice')
        if len({repr(c['output']) for c in t['cases']}) < 2: bad('all visible outputs are equal')
        f = functions.get(t['id'])
        if f is None: bad('no function')
        else:
            for k, c in enumerate(every, 1):
                try: y = f(*args(t, c['input']))
                except Exception as e: bad(f'case {k}: the function fails: {type(e).__name__}'); continue
                if type(y) is not type(c['output']) or y != c['output']: bad(f'case {k}: the function gives another output')
        for k, c in enumerate(every, 1):
            a = args(t, c['input']); texts = [len(x) for x in a if isinstance(x, str)]
            if not 1 <= len(a) <= (3 if t['role'] == 'test' else 5): bad(f'case {k}: number of arguments')
            if texts and not 3 <= max(texts) <= 30: bad(f'case {k}: text length')
        k = t['constants']
        if t['role'] == 'control':
            if k: bad('constants belong to the test')
            continue
        if any(not isinstance(x, str) or not 1 <= len(x) <= 5 for x in k): bad('fixed texts have 1 to 5 characters')
        want = N_CONST.get(t['ability'])
        if want is not None and (len(k) != want or len(set(k)) != want): bad(f'{want} different fixed text(s) needed')
        elif t['ability'] == 'T3' and (' ' in k[0] or any(not any(isinstance(x, str) and k[0] in x for x in args(t, c['input'])) or k[0] in str(c['output']) for c in t['cases'])):
            bad('T3: the delimiter must be in every visible input and in no visible output, and hold no space')
        elif t['ability'] == 'T4' and ' ' in k[0]: bad('T4: the first constant is the old text and holds no space')
    if not out:
        for i, p in enumerate(C.pairs(tasks).values(), 1):
            a, b = p['test'], p['control']; want = EXTRA.get(a['ability'])
            if want is not None and len(args(b, b['cases'][0]['input'])) != len(args(a, a['cases'][0]['input'])) + want:
                out.append(f'pair {i} ({a["ability"]}): the control needs {want} extra argument(s)')
    return out


if __name__ == '__main__':
    path, sol = sys.argv[1:3]
    tasks = C.load_tasks(path); bad = faults(tasks, runpy.run_path(sol)['FUNCTIONS'])
    print('\n'.join(bad) if bad else f'OK: {len(tasks)} tasks, sha256 {C.sha256(path)}')
    sys.exit(bool(bad))
