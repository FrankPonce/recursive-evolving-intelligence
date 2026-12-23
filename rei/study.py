"""Studying mode, first version (study-v1): a persistent queue of unresolved experiences, epistemic status, and a study
step that revisits them with extended budgets (docs/research/reasoning-studying-consolidation.md; advisor's review of
2026-12-18). Small on purpose: no multihole, no MBX, no new language.

Persistent state lives in REI's lineage, g.state['rei']['study'], and is committed with her:
  items      id -> {source, cases (VISIBLE cases only), status, attempts, hypotheses, compute, provenance}
  status     'unresolved'   nothing fits the visible cases yet
             'tentative'    exactly one fitting hypothesis, unchallenged (no competitor found; NOT evidence)
             'supported'    two or more DISTINCT fitting hypotheses agree on REI's own probe inputs (evidence, not
                            proof: agreement between programs does not establish the intended behaviour)
             'contested'    fitting hypotheses disagree on her probes: she knows she does not know which is right
             'verified'     confirmed through a legitimate channel (a teacher, an environment); never assumed
Hidden or evaluator information is never accepted: `enqueue` takes the visible cases only (tests/test_study.py).
Probes are inputs REI generates herself from the visible inputs (wider ranges included). She never knows their
correct outputs; probes only detect *disagreement* between her hypotheses.
"""
from __future__ import annotations

import hashlib
import random
import time

from rei import engine as _engine  # noqa: F401  (engine on sys.path)
from exnihilo.cosmos import dump  # noqa: E402

STATUSES = ('unresolved', 'tentative', 'supported', 'contested', 'verified')


def _state(rei):
    st = rei.g.state['rei'].setdefault('study', {'version': 'study-v1', 'items': {}})
    return st['items']


def item_id(cases):
    return 'st_' + hashlib.sha256(dump([[c['input'], c['output']] for c in cases]).encode()).hexdigest()[:12]


def enqueue(rei, task, source, attempt, status='unresolved'):
    """Remember an experience worth studying. Only task['cases'] (the visible examples) is stored."""
    cases = [{'input': c['input'], 'output': c['output']} for c in task['cases']]
    items = _state(rei); iid = item_id(cases)
    it = items.setdefault(iid, {'source': source, 'cases': cases, 'status': status, 'attempts': [], 'hypotheses': [],
                                'compute': {'reasoning_s': 0.0, 'studying_s': 0.0}, 'provenance': {'first_seen': source}})
    it['attempts'].append(attempt)
    it['compute']['reasoning_s' if attempt.get('mode') == 'reasoning' else 'studying_s'] += float(attempt.get('seconds') or 0)
    return iid


def probe_inputs(cases, n=40, seed=0):
    """Inputs REI makes up from the visible inputs: same shapes, values across and beyond the observed range."""
    xs = [c['input'] for c in cases if isinstance(c['input'], list)]
    vals = [v for x in xs for v in x if type(v) in (int, float)]
    if not vals:
        return []
    lo, hi = int(min(vals)), int(max(vals)); span = max(10, hi - lo)
    rng = random.Random(seed); out = []
    for i in range(n):
        wide = i % 2 == 1                                              # half inside the range, half well beyond it
        a, b = (lo - 2 * span - 10, 3 * max(hi, 1) + 2 * span + 10) if wide else (lo, hi)   # stress well beyond the range seen
        out.append([rng.randint(a, b) for _ in range(rng.randint(max(0, min(map(len, xs)) - 1), max(map(len, xs)) + 2))])
    return out


def judge(hyps, cases, run):
    """Epistemic status from a set of fitting hypotheses. run(program, x) -> output or raises."""
    if not hyps:
        return 'unresolved', None
    if len(hyps) == 1:
        return 'tentative', None                  # nothing competed: lack of disagreement is not evidence (2026-12-18)
    probes = probe_inputs(cases)
    sigs = []
    for h in hyps:
        sig = []
        for x in probes:
            try: sig.append(dump(run(h, x)))
            except Exception: sig.append('err')                   # noqa: BLE001  (an undefined output is a behaviour too)
        sigs.append(tuple(sig))
    return ('contested' if len(set(sigs)) > 1 else 'supported'), round(sum(len({s[j] for s in sigs}) > 1 for j in range(len(probes))) / max(1, len(probes)), 3)


def study(rei, budget_per_item, strategies, max_items=None, learn=True):
    """One study session: revisit unresolved and contested items, oldest first; every strategy gets the budget; all
    fitting hypotheses are kept and judged on REI's own probes. Supported findings are learned (memory now, library at
    the next consolidation); tentative and contested ones stay in the queue as hypotheses, not knowledge (STUDY-1 ran
    the earlier judge, where a single unchallenged hypothesis counted as supported). Returns a report."""
    items = _state(rei); todo = [k for k, v in items.items() if v['status'] in ('unresolved', 'contested')]
    if max_items is not None:
        todo = todo[:max_items]
    report = {'studied': 0, 'tentative': 0, 'supported': 0, 'contested': 0, 'unresolved': 0, 'seconds': 0.0}
    for iid in todo:
        it = items[iid]; task = {'cases': it['cases']}; found = []
        for strat in strategies:
            t0 = time.perf_counter()
            p, run = strat(rei, task, budget_per_item)
            secs = time.perf_counter() - t0; report['seconds'] += secs
            it['attempts'].append({'mode': 'studying', 'strategy': getattr(strat, '__name__', str(strat)), 'seconds': round(secs, 2), 'fit': p is not None})
            it['compute']['studying_s'] += secs
            if p is not None and dump(p) not in {dump(q) for q, _ in found}:
                found.append((p, run))
        runs = {dump(q): r for q, r in found}
        status, dis = judge([p for p, _ in found], it['cases'], lambda p, x: runs[dump(p)](x))
        it['status'] = 'verified' if it['status'] == 'verified' else status   # status in STATUSES
        it['hypotheses'] = [{'program': p, 'status': status} for p, _ in found] + [h for h in it['hypotheses'] if h.get('status') == 'verified']
        if dis is not None:
            it['disagreement'] = dis
        report['studied'] += 1; report[status if status in report else 'unresolved'] += 1
        if learn and status == 'supported':
            best = min((p for p, _ in found), key=lambda q: len(dump(q)))
            rei.learn(task, best, 'studying', f"study {it['source']}")
    report['seconds'] = round(report['seconds'], 1)
    return report


def verify(rei, task, program, channel):
    """A legitimate confirmation (teacher, environment). Marks the experience verified with its channel recorded."""
    items = _state(rei); iid = item_id(task['cases'])
    if iid in items:
        items[iid]['status'] = 'verified'
        items[iid]['hypotheses'].append({'program': program, 'status': 'verified', 'channel': channel})
    return iid
