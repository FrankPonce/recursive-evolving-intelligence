"""BARE-STEP case generator (PLAN.md). CUSTODIAN ONLY: executes the authors' concept code. Prints counts only.

    python -I experiments/BARE-STEP/generate.py --families DIR --io DIR --groups experiments/ASK1-PRETEST/groups.json
              --salt SECRET --out tasks.jsonl --key-out key.json
tasks.jsonl (staged, never in git): one task per line {id, src, concept (opaque), group (H12 / E12), set, arm, step, cases, hidden, alone}.
  REI sees `cases` only. `hidden` scores the answer; `alone` is the bare concept's output on the same hidden inputs.
key.json stays with the custodian. The same inputs serve the bare task and every wrapped task of a (concept, set).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'ASK1-PRETEST'))
SETS = (10, 11, 12)                 # set numbers the pre-test never used (it used 0, 1, 2): fresh inputs
N_VIS, N_HID, N_LOSSY = 8, 32, 3


def _unique(x):
    return list(dict.fromkeys(x))


def _runsum(x):
    out, s = [], 0
    for v in x:
        s += v; out.append(s)
    return out


# every step is ONE operator node of REI's language (name -> operator); I = the concept's output can be recovered, N = it cannot
STEPS = {'I': {'reverse': lambda x: x[::-1], 'd_scan': _runsum},
         'N': {'d_nsort': sorted, 'unique': _unique, 'd_tail': lambda x: x[1:], 'd_init': lambda x: x[:-1],
               'd_every2': lambda x: x[::2], 'delta': lambda x: [b - a for a, b in zip(x, x[1:])]}}


def usable(step, sets):
    """on the visible cases of every set: the step changes the concept's output on at least half, the concept matters under
    the step on at least half, and at least 3 outputs differ from each other"""
    for vis in sets:
        ys = [step(list(c['output'])) for c in vis]
        if 2 * sum(y != c['output'] for y, c in zip(ys, vis)) < len(vis) or \
           2 * sum(y != step(list(c['input'])) for y, c in zip(ys, vis)) < len(vis) or len({repr(y) for y in ys}) < 3:
            return False
    return True


def build(fns, group_of, prof_of, salt):
    import pretest as P
    h = lambda *a: hashlib.sha256('\x1f'.join(map(str, a)).encode()).hexdigest()
    order = sorted(fns, key=lambda k: h(salt, k)); tasks, key, info = [], {}, {'concepts': len(fns), 'dropped': 0, 'steps': {}}
    for i, k in enumerate(order):
        name = f'k{i:02d}'; key[name] = k
        data = {s: P.case_set(fns[k], k, s, prof_of(k), N_VIS, N_HID) for s in SETS}
        vis = [data[s][0] for s in SETS]
        chosen = [('I', n) for n in STEPS['I'] if usable(STEPS['I'][n], vis)]
        chosen += [('N', n) for n in sorted((n for n in STEPS['N'] if usable(STEPS['N'][n], vis)), key=lambda n: h('step', k, n))[:N_LOSSY]]
        if len(chosen) < 3 or {a for a, _ in chosen} != {'I', 'N'}:
            info['dropped'] += 1; continue
        for s in SETS:
            v, hid = data[s]
            for arm, st in [('B', 'none')] + chosen:
                f = (lambda x: x) if arm == 'B' else STEPS[arm][st]
                w = lambda cs: [{'input': c['input'], 'output': f(list(c['output']))} for c in cs]
                tasks.append({'id': f'{name}|{s}|{arm}|{st}', 'src': arm, 'concept': name, 'group': group_of[k], 'set': s, 'arm': arm, 'step': st,
                              'cases': w(v), 'hidden': w(hid), 'alone': [c['output'] for c in hid]})
        for _, st in chosen:
            info['steps'][st] = info['steps'].get(st, 0) + 1
    tasks.sort(key=lambda t: h('order', t['id']))          # so that no worker gets one arm only, and a smoke run sees all arms
    info['tasks'] = {a: sum(t['arm'] == a for t in tasks) for a in 'BIN'}
    return tasks, key, info


def main():
    ap = argparse.ArgumentParser()
    for a in ('--families', '--io', '--groups', '--salt', '--out', '--key-out'):
        ap.add_argument(a, required=True)
    a = ap.parse_args()
    import pretest as P
    g = json.loads(Path(a.groups).read_text(encoding='utf-8')); group_of = {k: n for n in ('H12', 'E12') for k in g[n]}
    fns = P.load_concepts(a.families, sorted(group_of)); profs = {}

    def prof_of(k):
        fk = k.split(':')[0]
        if fk not in profs:
            profs[fk] = P.io_profile(a.io, fk)
            assert profs[fk], 'no staged io for a family: the input distribution would differ from the pre-test'
        return profs[fk]
    tasks, key, info = build(fns, group_of, prof_of, a.salt)
    data = ''.join(json.dumps(t) + '\n' for t in tasks).encode()
    Path(a.out).write_bytes(data); Path(a.key_out).write_bytes((json.dumps(key, indent=1) + '\n').encode())
    print(json.dumps({**info, 'sha256': hashlib.sha256(data).hexdigest()}))


if __name__ == '__main__':
    main()
