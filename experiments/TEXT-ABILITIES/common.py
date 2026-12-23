"""TEXT-ABILITIES: the constants of the approved plan (PLAN.md, sections 1 to 5) and the reading of task files. Imports nothing of REI."""
import hashlib
import json

ABILITIES = tuple(f'T{i}' for i in range(1, 12))
PAIRS_PER_ABILITY = 4
ROLES = ('test', 'control')
GROUPS = {'constants': ('T2', 'T3', 'T4'), 'bodies': ('T5', 'T9'), 'conditions': ('T7', 'T8')}
NUMBER = 6                                       # net gap that justifies a build proposal; for the constants also the score of arm C
SECS = {'A': 10.0, 'B': 30.0, 'C': 10.0}         # reference seconds per task
# section 5: expected gaps of 4 (lowest, highest); None: left open
EXPECTED = {'T1': (0, 1), 'T11': (0, 1), 'T2': (3, 4), 'T3': (3, 4), 'T4': (3, 4), 'T5': (3, 4), 'T9': (3, 4), 'T10': (3, 4),
            'T6': None, 'T7': None, 'T8': None}
FIELDS = ('id', 'pair', 'ability', 'role', 'types', 'constants', 'cases', 'hidden')


def load_tasks(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def sha256(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def pairs(tasks):
    """{pair: {'test': task, 'control': task}}; ValueError without task contents if the file is not made of whole pairs."""
    out, ids = {}, set()
    for n, t in enumerate(tasks, 1):
        if any(k not in t for k in FIELDS): raise ValueError(f'line {n}: a field is missing')
        if t['id'] in ids: raise ValueError(f'line {n}: id used twice')
        ids.add(t['id'])
        if t['role'] not in ROLES or t['role'] in out.setdefault(t['pair'], {}): raise ValueError(f'line {n}: role')
        out[t['pair']][t['role']] = t
    for p in out.values():
        if set(p) != set(ROLES): raise ValueError('a pair is not complete')
        if p['test']['ability'] != p['control']['ability']: raise ValueError('a pair has two abilities')
    return out


def check_design(tasks):
    """The full design: 11 abilities, 4 pairs each."""
    n = {a: 0 for a in ABILITIES}
    for p in pairs(tasks).values():
        a = p['test']['ability']
        if a not in n: raise ValueError('unknown ability')
        n[a] += 1
    if any(v != PAIRS_PER_ABILITY for v in n.values()): raise ValueError(f'pairs per ability: {n}')


def select(tasks, arm, a_rows=()):
    """The tasks an arm runs: A all; B the tests that are gaps in A; C tests and controls of the constants group."""
    if arm == 'A': return list(tasks)
    if arm == 'C': return [t for t in tasks if t['ability'] in GROUPS['constants'] or t['ability'].startswith('toy')]
    by = {r['id']: r for r in a_rows}; ps = pairs(tasks)
    return [t for t in tasks if t['role'] == 'test' and is_gap(by[t['id']], by[ps[t['pair']]['control']['id']])]


def is_gap(test, control): return bool(control['right'] and not test['right'])
def is_reversed(test, control): return bool(test['right'] and not control['right'])
