"""CURIOSITY (experiments/CURIOSITY/PLAN.md): what REI can see about her own practice, for choosing what to study.

Everything here uses only what she can know: a task's VISIBLE cases, her own solve result (a program fitting the
visible cases, or none) and her own library. No concept label, family id, task id or hidden case is read.

  topic(task)        a topic key from the visible cases: input kind, output kind, length relation (and whether the
                     length difference is constant), element relation (permutation, subset, new), sorted outputs
  similarity(o, y)   graded closeness of an output o to a target y in [0, 1]: 1 if equal; for two lists the share of
                     aligned positions that agree, over the longer length; otherwise 0
  partial(L, task)   for a task she did not solve: the best mean similarity over the visible cases reached by any of
                     her learned entries (rei/onerei.Learner), and which entry. Executions run through the metered kernel,
                     so under a work meter they are charged
  grade(solved, p)   the graded signal of one try: 1 for a visible fit, else min(p, 0.99)
"""
from __future__ import annotations

import json


def _kind(v):
    return 'bool' if type(v) is bool else 'int' if type(v) is int else 'list' if isinstance(v, list) else 'str' if isinstance(v, str) else 'other'


def topic(task):
    """visible features only: input kind, output kind, length relation (with 'c' when the length difference is the same on
    every case), element relation (perm: same multiset as the input; sub: every element from the input; new), and 'srt'
    when every list output is sorted"""
    cs = task['cases']
    ik = sorted({_kind(c['input']) for c in cs}); ok = sorted({_kind(c['output']) for c in cs})
    rel, deltas = set(), set()
    for c in cs:
        x, y = c['input'], c['output']
        if isinstance(x, list) and isinstance(y, list):
            rel.add('=' if len(y) == len(x) else '<' if len(y) < len(x) else '>'); deltas.add(len(y) - len(x))
        else:
            rel.add('n/a')
    rel = rel.pop() if len(rel) == 1 else 'mixed'
    if rel in ('<', '>') and len(deltas) == 1:
        rel += 'c'
    lists = [c for c in cs if isinstance(c['input'], list) and isinstance(c['output'], list)]
    if lists and len(lists) == len(cs):
        key = lambda v: sorted(json.dumps(e) for e in v)
        el = 'perm' if all(key(c['output']) == key(c['input']) for c in cs) else \
             'sub' if all(all(e in c['input'] for e in c['output']) for c in cs) else 'new'
        srt = all(c['output'] == sorted(c['output'], key=json.dumps) if not all(type(e) is int for e in c['output'])
                  else c['output'] == sorted(c['output']) for c in cs) and any(len(c['output']) > 1 for c in cs)
    else:
        el, srt = 'new', False
    return '|'.join(['+'.join(ik), '+'.join(ok), rel, el] + (['srt'] if srt else []))


def similarity(o, y):
    if json.dumps(o, sort_keys=True) == json.dumps(y, sort_keys=True):
        return 1.0
    if isinstance(o, list) and isinstance(y, list):
        n = max(len(o), len(y))
        return sum(1 for a, b in zip(o, y) if json.dumps(a) == json.dumps(b)) / n if n else 1.0
    return 0.0


def partial(learner, task):
    """(best mean similarity over the visible cases by any learned entry, that entry's name or None)"""
    from exnihilo import cosmos
    from rei.solver import ab_ctx
    rei = learner.rei; names = rei.names(); best, who = 0.0, None
    with ab_ctx(), rei._named():
        for n in sorted(learner.items):
            body = names.get(n)
            if body is None:
                continue
            tot = 0.0
            for c in task['cases']:
                try:
                    tot += similarity(cosmos.execute(body, c['input'], {}), c['output'])
                except Exception:  # noqa: BLE001  (an error scores 0 on that case)
                    pass
            s = tot / len(task['cases'])
            if s > best:
                best, who = s, n
    return round(best, 6), who


def grade(solved, p):
    return 1.0 if solved else min(float(p), 0.99)
