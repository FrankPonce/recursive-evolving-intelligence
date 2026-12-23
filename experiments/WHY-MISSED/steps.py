"""WHY-MISSED, custodian side: the steps of a task's reference solution, as values (PLAN.md). Reads the authors' reference
code (family files staged outside git, the format of experiments/ORACLE-2/oracle2.py) and executes it on the VISIBLE
inputs only. Never prints or writes code, names, values or cases: callers get values in memory and hand on counts.

    fams = families(root); steps = for_task(fams, task, witnesses)
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'ORACLE-2'))
import oracle2 as O  # noqa: E402

families = O._families


class NoSteps(Exception):
    """why a task has no usable step sequence (a fixed phrase, no content)"""


def load_witnesses(path):
    """{'FAMILY:label': program} from the custodian's witness file (ASK1-PRETEST's format), or {}"""
    return json.loads(Path(path).read_text(encoding='utf-8'))['witnesses'] if path else {}


def cid(fk, label):
    """an opaque id, so that one concept can be followed over tasks without its name"""
    return hashlib.sha256(f'why-missed\x1f{fk}\x1f{label}'.encode()).hexdigest()[:10]


def _calls(env, labels, code, x):
    """([(label, input, output)] in order of return, final output): concept calls made by the task code itself (a concept
    calling another concept is one step)"""
    log = []; loc = dict(env)
    for c in labels:
        def fn(xs, c=c):
            a = json.loads(json.dumps(xs)); y = env[c](xs)
            log.append((c, a, json.loads(json.dumps(y)))); return y
        loc[c] = fn
    exec(code, loc)  # noqa: S102  (custodian-side author code, as ORACLE-1 / ORACLE-2)
    y = loc['f'](json.loads(json.dumps(x)))
    return log, json.loads(json.dumps(y))


def for_task(fams, task, witnesses=None):
    """[step] for rei.whymissed (plus 'cid' and 'label', for the custodian's own use), or raises NoSteps"""
    fk, rec = O.resolve(fams, task['id'])
    if rec is None or not rec.get('code'): raise NoSteps('no reference solution')
    fam = fams[fk]; labels = sorted(fam['concepts']); logs, ys = [], []
    for c in task['cases']:
        try: log, y = _calls(fam['env'], labels, rec['code'], c['input'])
        except Exception:  # noqa: BLE001
            raise NoSteps('the reference failed on a visible case') from None
        if y != c['output']: raise NoSteps('the reference disagrees with a visible case')
        logs.append(log); ys.append(y)
    names = [[c for c, _, _ in log] for log in logs]
    if any(n != names[0] for n in names): raise NoSteps('the calls differ between cases')
    d = lambda v: json.dumps(v, sort_keys=True)  # noqa: E731
    xs = [c['input'] for c in task['cases']]; have = {d(xs)}; out = []
    for i, label in enumerate(names[0]):
        u = [log[i][1] for log in logs]; v = [log[i][2] for log in logs]
        if d(u) not in have:                                    # the task code itself made this value: a joining step
            out.append({'kind': 'join', 'u': None, 'v': u}); have.add(d(u))
        out.append({'kind': 'concept', 'u': u, 'v': v, 'label': label, 'cid': cid(fk, label),
                    'witness': (witnesses or {}).get(f'{fk}:{label}')})
        have.add(d(v))
    if not out or d(out[-1]['v']) != d(ys):
        out.append({'kind': 'join', 'u': None, 'v': ys})
    return out


def concepts(steps):
    """{label: [(input, output)]} with distinct inputs, over every call of the task's concepts"""
    out = {}
    for s in steps:
        if s['kind'] == 'concept':
            t = out.setdefault(s['label'], {})
            for a, b in zip(s['u'], s['v']): t.setdefault(json.dumps(a), (a, b))
    return {k: list(v.values()) for k, v in out.items()}
