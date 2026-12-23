"""ORACLE-2 concept injection (experiments/ORACLE-2/PLAN.md). CUSTODIAN ONLY: reads the authors' reference concepts.

Used by experiments/EXT-3/bench_mode.py when REI_ORACLE2_FAMILIES is set (a directory of family JSON files, staged
outside git). For every task, REI_ORACLE2_ARM selects what is injected for that one solve:
  A  nothing (the current default)
  D  the task's own reference concepts
  B  all of the task's family's concepts
  P  placebo: as many concepts as D, drawn from OTHER families' concepts, each behaviourally distinct from every one of
     the task's own concepts on 12 deterministic probe inputs (so a gain cannot come from an equivalent operator)
Each injected concept is an opaque list -> list operator (cosmos.OPS, name 'd_oc' + digest of family, label and source)
plus a named library entry calling it, exactly as ORACLE-1 injected them. Under native3 the native enumerator runs every
operator it does not know through the operator's own Python function (rei.native_enum.python_only), so injected
operators are exact; their executions are charged like any operator's (controls: oracle2_check.py). The injection is
installed for the whole of bench_mode's per-task block (the charged solve and the uncharged hidden check that follows)
and removed afterwards; REI's own library entries (e.g. TEACH's taught store) are left as they were.

Family formats (as experiments/MBX-A0-S0-diagnostics/analyst.py): custodian {'family', 'concepts': {label: code},
'sessions': {'A': [task], 'B': [task]}} with tasks {'id', 'level', 'uses', 'code'}; ORACLE-1 {'concepts', 'tasks':
[{'id', 'code'}]}. A bench task 'S0A:S0-A-L0-05' (session S0A) is looked up in S0.json, session A; a task 'G0:...' in
G0.json. The task's concepts are its 'uses' when present, else the labels its code calls.

Outputs (the row's 'oracle2' field): arm, family key, counts and flags only. No code, programs, values or labels' meaning.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import random
import re
from pathlib import Path

VERSION = 'oracle2-v1'
N_PROBES = 12
_CACHE = {}


def op_id(family, label, src):
    return hashlib.sha256(f'oracle2-concept\x1f{family}\x1f{label}\x1f{src}'.encode()).hexdigest()[:16]


def _families(root):
    if root in _CACHE:
        return _CACHE[root]
    fams = {}
    for f in sorted(Path(root).glob('*.json')):
        d = json.loads(f.read_text(encoding='utf-8-sig'))
        if 'concepts' not in d:
            continue
        env = {}
        ok = {}
        for label, src in sorted(d['concepts'].items()):
            try:
                exec(src, env)  # noqa: S102  (custodian-side author code, as ORACLE-1 / analyst.py)
                ok[label] = src
            except Exception:  # noqa: BLE001
                continue
        if 'sessions' in d:
            by = {str(k): {t['id']: t for t in v} for k, v in d['sessions'].items()}
        else:
            by = {'': {t['id']: t for t in d.get('tasks', [])}}
        fams[f.stem] = {'concepts': ok, 'env': env, 'by': by}
    _CACHE[root] = fams
    return fams


def resolve(fams, bench_id):
    """(family key, task record or None) for a bench task id 'SESSION:TASKID'."""
    session, _, tid = bench_id.partition(':')
    if session[:-1] in fams and session[-1:] in fams[session[:-1]]['by']:
        fk = session[:-1]
        return fk, fams[fk]['by'][session[-1:]].get(tid)
    if session in fams:
        for v in fams[session]['by'].values():
            if tid in v:
                return session, v[tid]
        return session, None
    return None, None


def task_concepts(fam, rec):
    if rec is None:
        return []
    labels = sorted(fam['concepts'])
    uses = [c for c in (rec.get('uses') or []) if c in fam['concepts']]
    if uses:
        return sorted(set(uses))
    code = rec.get('code') or ''
    return [c for c in labels if re.search(rf'\b{re.escape(c)}\(', code)]


def probes(seed='oracle2', n=N_PROBES):
    rng = random.Random(seed)
    return [[rng.randrange(0, 20) for _ in range(rng.randrange(3, 9))] for _ in range(n)]


def behaviour(env, label, xs):
    out = []
    for x in xs:
        try:
            out.append(repr(env[label](list(x))))
        except Exception:  # noqa: BLE001
            out.append('err')
    return tuple(out)


def placebo(fams, fk, own, bench_id):
    """len(own) concepts from other families, behaviourally distinct from each own concept on the probes.
    Returns ([(family, label)], number of candidates rejected as equivalent)."""
    xs = probes()
    own_b = {behaviour(fams[fk]['env'], c, xs) for c in own}
    pool = [(f, c) for f in sorted(fams) if f != fk for c in sorted(fams[f]['concepts'])]
    rng = random.Random(hashlib.sha256(f'oracle2-placebo\x1f{bench_id}'.encode()).hexdigest())
    rng.shuffle(pool)
    out, rejected, seen = [], 0, set(own_b)
    for f, c in pool:
        if len(out) >= len(own):
            break
        b = behaviour(fams[f]['env'], c, xs)
        if b in seen:
            rejected += 1
            continue
        seen.add(b); out.append((f, c))
    return out, rejected


def concept_op(env, label):
    def fn(x):
        try:
            y = env[label](list(x))
        except Exception as e:  # noqa: BLE001  (author code: any failure is an operator error)
            raise ValueError(f'concept failure: {type(e).__name__}')
        if not (isinstance(y, list) and all(type(v) is int for v in y)):
            raise ValueError('not an int list')
        return y
    return (('list',), 'list', fn)


@contextlib.contextmanager
def injected(rei, items):
    """items: [(family key, label, env, src)]. Installs operators + library entries; removes exactly those afterwards."""
    from exnihilo import cosmos
    from exnihilo.cosmos import dump
    names, bodies = [], []
    for fk, label, env, src in items:
        n = 'd_oc' + op_id(fk, label, src)[:10]
        if n in cosmos.OPS:
            continue
        cosmos.OPS[n] = concept_op(env, label); names.append(n)
        bodies.append([n, ['input']])
    keys = {dump(b) for b in bodies}
    rei.library = list(rei.library) + [b for b in bodies if dump(b) not in {dump(x) for x in rei.library}]
    try:
        yield names
    finally:
        for n in names:
            cosmos.OPS.pop(n, None)
        rei.library = [b for b in rei.library if dump(b) not in keys]


@contextlib.contextmanager
def ctx(rei, task, arm=None, root=None):
    """The per-task injection for bench_mode; yields the row's 'oracle2' record (counts and flags only)."""
    arm = arm or os.environ.get('REI_ORACLE2_ARM', 'A')
    root = root or os.environ['REI_ORACLE2_FAMILIES']
    if arm not in ('A', 'D', 'B', 'P'):
        raise ValueError(f'REI_ORACLE2_ARM {arm!r}: expected A, D, B or P')
    fams = _families(root)
    fk, rec = resolve(fams, task['id'])
    info = {'version': VERSION, 'arm': arm, 'family': fk, 'task_found': rec is not None}
    if fk is None or rec is None:
        info.update(injected=0, own=0)
        yield info
        return
    fam = fams[fk]
    own = task_concepts(fam, rec)
    info.update(own=len(own), family_concepts=len(fam['concepts']), level=rec.get('level'),
                uses_source='uses' if rec.get('uses') else 'code')
    if arm == 'A':
        items = []
    elif arm == 'D':
        items = [(fk, c, fam['env'], fam['concepts'][c]) for c in own]
    elif arm == 'B':
        items = [(fk, c, fam['env'], fam['concepts'][c]) for c in sorted(fam['concepts'])]
    else:
        pl, rej = placebo(fams, fk, own, task['id'])
        info['placebo_rejected_equivalent'] = rej
        items = [(f, c, fams[f]['env'], fams[f]['concepts'][c]) for f, c in pl]
    with injected(rei, items) as names:
        info['injected'] = len(names)
        yield info


def alone_tasks(root):
    """Per (family, concept label): tasks whose concepts are exactly that one concept -> list of bench-style keys
    ('SESSION:TASKID' when sessions exist, else 'FAMILY:TASKID'). Custodian-side; used by the verdict for counts."""
    fams = _families(root)
    out = {}
    for fk, fam in fams.items():
        for letter, tasks in fam['by'].items():
            for tid, rec in tasks.items():
                cs = task_concepts(fam, rec)
                if len(cs) == 1:
                    out.setdefault((fk, cs[0]), []).append(f'{fk}{letter}:{tid}')
    return out
