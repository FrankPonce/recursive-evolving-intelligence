"""SM-0 task formats and conversion to REI's task format {id, level, cases, hidden} (sm-0-proposal.md section 2).

Every value is a flat list of small integers, so the kernel, deduce, the probes and the library apply unchanged.

  format  ability   input                         output                              hidden state?
  T       learn     actions a_1..a_n              states s_1..s_n                     no: every transition is supervised
  P       predict   actions a_1..a_n              [s_n]                               yes: intermediate states unseen
  O       predict   actions a_1..a_n              observations lam(s_1)..lam(s_n)     yes: states seen only through lam
  C1      plan      states s_1..s_n (reachable)   actions a_1..a_n, a_i the smallest  no (horizon-1 control: the inverse
                                                  action with delta(s_{i-1}, a_i)=s_i  model)
  C2      plan      [start, target]               canonical shortest plan (BFS order) no (multi-step planning)

The start state is always 0 and is not part of the input. T, P and O of one machine use IDENTICAL visible and hidden
action sequences, so the only difference between them is how much of the state is supervised. C1 uses the state traces
of the same sequences as inputs. Visible: 8 cases of length 4-9. Hidden (scored, never seen by REI): 12 NEW cases of
length 4-9. Long hidden (`sm.hidden_long`, reported separately): 12 cases of length 12-16, a length-generalization test
that the kernel's fuel (256 node visits per execution) caps for larger transition bodies (sm-0-proposal.md 3.2). Final
states are balanced across reachable states in every set. C2: all ordered pairs (s, t), s != t, with a
plan of at most 8 actions; 8 visible, the rest hidden (at most 12); only for machines with at least 4 states.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import machines as M  # noqa: E402

N_VIS, N_HID = 8, 12
# Generator version 2 (2026-12-20, after SM-0's RESULT, before any blind authoring): P and O get N_LAT visible cases
# (nested: T and C1 keep the first 8 of the same pool), and every hidden set is deduplicated on the CONVERTED input
# (C1's input is a state trace, which distinct action sequences can share). Version 1 is the material SM-0 screened
# (dev-v1/, reproducible with GEN_VERSION = 1).
GEN_VERSION = 2
N_LAT = 24
VIS_LEN, HID_LEN, LONG_LEN = (4, 9), (4, 9), (12, 16)
CLASS = {'parity': 'arith', 'modk': 'arith', 'symparity': 'cond', 'reset': 'cond', 'satreset': 'cond', 'track': 'cond',
         'lock': 'table', 'random': 'table'}
LEVEL = {'T': {'arith': 0, 'cond': 1, 'table': 2}, 'P': {'arith': 1, 'cond': 2, 'table': 3},
         'O': {'arith': 2, 'cond': 2, 'table': 3}, 'C1': {'arith': 1, 'cond': 2, 'table': 2},
         'C2': {'arith': 3, 'cond': 3, 'table': 3}}
ABILITY = {'T': 'learn', 'P': 'predict', 'O': 'predict', 'C1': 'plan', 'C2': 'plan'}


def balanced_sequences(m, n, lens, rng, max_draws=20000):
    """n random action sequences, lengths uniform in lens, final states as balanced as possible across reachable states
    (rejection against per-state quotas; then filled with unconstrained draws)."""
    reach = sorted(M.reachable(m['delta']))
    quota = {s: -(-n // len(reach)) for s in reach}
    out, draws = [], 0
    while len(out) < n and draws < max_draws:
        draws += 1
        a = [rng.randrange(m['A']) for _ in range(rng.randint(*lens))]
        f = M.run(m, a)[-1]
        if quota[f] > 0:
            quota[f] -= 1; out.append(a)
    while len(out) < n:
        out.append([rng.randrange(m['A']) for _ in range(rng.randint(*lens))])
    rng.shuffle(out)
    return out


def coverage(m, seqs):
    """Fraction of reachable (state, action) transitions exercised by the sequences."""
    reach = M.reachable(m['delta'])
    want = {(s, a) for s in reach for a in range(m['A'])}
    got = set()
    for a in seqs:
        s = 0
        for x in a:
            got.add((s, x)); s = M.step(m, s, x)
    return len(got & want) / len(want)


def evidence(m, rng, tries=200):
    """Visible sequences with full transition coverage when possible (best of `tries` draws), hidden and long hidden
    sequences (hidden never repeats a visible input). Version 1."""
    best, bc = None, -1.0
    for _ in range(tries):
        v = balanced_sequences(m, N_VIS, VIS_LEN, rng)
        c = coverage(m, v)
        if c > bc:
            best, bc = v, c
        if c == 1.0:
            break
    seen = {tuple(a) for a in best}
    hid = []
    while len(hid) < N_HID:
        for a in balanced_sequences(m, N_HID, HID_LEN, rng):
            if tuple(a) not in seen and len(hid) < N_HID:
                seen.add(tuple(a)); hid.append(a)
    return best, hid, balanced_sequences(m, N_HID, LONG_LEN, rng), bc


def evidence_v2(m, rng, tries=200):
    """Version 2: the 8 coverage-best visible sequences as in version 1, extended to N_LAT distinct balanced visible
    sequences; a hidden POOL (distinct from every visible sequence, in balanced batches of N_HID) from which each format
    takes its first N_HID cases with a converted input not seen before; long hidden as in version 1."""
    best, bc = None, -1.0
    for _ in range(tries):
        v = balanced_sequences(m, N_VIS, VIS_LEN, rng)
        c = coverage(m, v)
        if c > bc:
            best, bc = v, c
        if c == 1.0:
            break
    seen = {tuple(a) for a in best}
    vis = list(best)
    for _ in range(200):
        if len(vis) >= N_LAT:
            break
        for a in balanced_sequences(m, N_LAT - N_VIS, VIS_LEN, rng):
            if tuple(a) not in seen and len(vis) < N_LAT:
                seen.add(tuple(a)); vis.append(a)
    pool = []
    for _ in range(20):
        for a in balanced_sequences(m, N_HID, HID_LEN, rng):
            if tuple(a) not in seen:
                seen.add(tuple(a)); pool.append(a)
    return vis, pool, balanced_sequences(m, N_HID, LONG_LEN, rng), bc


def pick_hidden(fmt, m, vis_cases, pool):
    """The first N_HID pool sequences whose converted input differs from every visible input and earlier hidden input."""
    used = {json.dumps(c['input']) for c in vis_cases}
    out = []
    for c in convert(fmt, m, pool):
        k = json.dumps(c['input'])
        if k not in used:
            used.add(k); out.append(c)
        if len(out) == N_HID:
            break
    return out


def convert(fmt, m, seqs):
    cases = []
    for a in seqs:
        st = M.run(m, a)
        if fmt == 'T':
            cases.append({'input': a, 'output': st})
        elif fmt == 'P':
            cases.append({'input': a, 'output': [st[-1]]})
        elif fmt == 'O':
            cases.append({'input': a, 'output': [m['lam'][s] for s in st]})
        elif fmt == 'C1':
            prev = [0] + st[:-1]
            cases.append({'input': st, 'output': [M.inverse_action(m, p, s) for p, s in zip(prev, st)]})
    return cases


def plan_pairs(m, rng):
    pairs = [(s, t) for s in range(m['Q']) for t in range(m['Q']) if s != t and M.plan(m, s, t) is not None]
    rng.shuffle(pairs)
    mk = lambda st: {'input': [st[0], st[1]], 'output': M.plan(m, *st)}
    return [mk(p) for p in pairs[:N_VIS]], [mk(p) for p in pairs[N_VIS:N_VIS + N_HID]]


def tag(m):
    p = m['params']
    if m['family'] == 'random':
        return f"random{p['Q']}x{p['A']}s{p['seed']}"
    if m['family'] == 'lock':
        return f"lock{len(p['code'])}a{p['A']}"
    return m['family'] + ''.join(str(v) for v in p.values())


def tasks_for(fam, m, seed):
    rng = random.Random(seed)
    if GEN_VERSION == 2:
        vis, pool, long_, cov = evidence_v2(m, rng)
    else:
        vis, hid, long_, cov = evidence(m, rng)
    cls = CLASS[m['family']]
    fmts = ['T', 'P'] + (['O'] if m['lam'] is not None else []) + ['C1'] + (['C2'] if m['Q'] >= 4 else [])
    out = []
    for f in fmts:
        if f == 'C2':
            cv, ch = plan_pairs(m, rng)
            if len(ch) < 4:
                continue
            cl = []
        elif GEN_VERSION == 2:
            cv = convert(f, m, vis if f in ('P', 'O') else vis[:N_VIS])
            ch, cl = pick_hidden(f, m, cv, pool), convert(f, m, long_)
        else:
            cv, ch, cl = convert(f, m, vis), convert(f, m, hid), convert(f, m, long_)
        out.append({'id': f'SM0-{fam}-{tag(m)}-{f}', 'level': LEVEL[f][cls], 'cases': cv, 'hidden': ch,
                    'sm': {'format': f, 'ability': ABILITY[f], 'family': m['family'], 'class': cls, 'Q': m['Q'],
                           'A': m['A'], 'minimal_Q': M.minimal_size(m), 'coverage': round(cov, 3) if f in 'TPO' else None,
                           'machine': tag(m), 'hidden_long': cl, **({'gen_version': 2} if GEN_VERSION == 2 else {})}})
    return out


def dev_tasks():
    out, src = [], {}
    for i, (fam, m) in enumerate(M.dev_machines()):
        out += tasks_for(fam, m, 1000 + i)
        src[tag(m)] = dict(m, dev_family=fam)
    return out, src


if __name__ == '__main__':
    here = Path(__file__).resolve().parent
    if '--v1' in sys.argv:
        GEN_VERSION = 1
    ts, src = dev_tasks()
    d = here / ('dev-v1' if GEN_VERSION == 1 else 'dev'); d.mkdir(exist_ok=True)
    for fam in sorted({t['id'].split('-')[1] for t in ts}):
        tt = [t for t in ts if t['id'].split('-')[1] == fam]
        (d / f'SM0-{fam}-io.json').write_text(json.dumps({'family': f'SM0-{fam}', 'material': 'development', 'tasks': tt}, indent=None))
        (d / f'SM0-{fam}-src.json').write_text(json.dumps({'family': f'SM0-{fam}', 'material': 'development',
                                                           'machines': {k: v for k, v in src.items() if v['dev_family'] == fam}}, indent=1))
    print(len(ts), 'tasks;', {f: sum(t['sm']['format'] == f for t in ts) for f in ('T', 'P', 'O', 'C1', 'C2')}, file=sys.stderr)
