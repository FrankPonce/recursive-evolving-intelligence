"""SM-1 Stage B stream material (docs/research/sm-1-stage-b-draft.md section 3). DEVELOPMENT material, generated.

Writes experiments/SM-1/streams/S{0..3}{A,B}-io.json in the trajectory runner's layout (CARRY-1 / CTX-1b / cascade.py:
levels 0, 1, 2, 3 and 'control'; returning identity -> cold start of its L1-L3; learning L0 -> L2 with consolidation
after each level; evaluation of L3 + controls). The file names reuse the runner's DEV set names (S0-S3), so cascade.py
runs them with `--io experiments/SM-1/streams --sets DEV` and no runner change; every task id starts with 'SMS-'.

Families (identity -> machine family; 6 machines each, NEW seeds, none reused from SM-0/SM-1 Stage A tasks):
  S0  modk: (k, A) in (2,2) (3,2) (3,3) (4,2) (4,3) (5,2)          arithmetic
  S1  reset 3, 4, 5 and satreset 3, 4, 5                         conditional
  S2  track 4, 5, 6, 7 and symparity j = 0, 1                     conditional
  S3  lock (3 symbols; A 2, 2, 3, 3) and random 3x2, 3x3          table-like
Session A uses machines 0-2 of the family, session B machines 3-5 (B: returning family, new machines). In each session,
machines m1 and m2 are LEARNED and machine m3 is only EVALUATED:
  L0  T(m1), T(m2)            learn the transition function (state supervised)
  L1  C1(m1), C1(m2)          horizon-1 control on the same machines
  L2  P(m1), P(m2)            prediction with latent state (24 visible cases)
  L3  O(m1), O(m2) (P with a fresh draw where a machine has no non-injective lambda), P(m3), T(m3)      EXAM
  control  T, P and C1 of one machine of a held-out family (s' = (s + 2x) mod k), a different machine per session
Planning variant (`--plan`, streams_plan/): the same sessions plus C2 exams (L3) on the LEARNED machines m1, m2 with at
least 4 states, so planning over acquired transition programs is measured inside trajectories.
Generator: SM-0 tasks.py version 2 (P/O 24 visible cases, hidden deduplicated on the converted input).
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'SM-0'))
import machines as M  # noqa: E402
import tasks as TK  # noqa: E402

TK.GEN_VERSION = 2
TK.CLASS.setdefault('modk2', 'arith')            # the held-out control family (not in the SM-0 dev set)
SEED = 7000


def modk2(k, A):
    """Held-out control family: increments of 2 per action unit."""
    return M.machine('modk2', {'k': k, 'A': A}, [[(s + 2 * x) % k for x in range(A)] for s in range(k)],
                     [int(s == 0) for s in range(k)])


def families():
    rng = random.Random(SEED)
    locks = [M.lock([rng.randrange(a) for _ in range(3)], a) for a in (2, 2, 3, 3)]
    return {
        'S0': [M.modk(k, a) for k, a in ((2, 2), (3, 2), (3, 3), (4, 2), (4, 3), (5, 2))],
        'S1': [M.reset(k) for k in (3, 4, 5)] + [M.satreset(k) for k in (3, 4, 5)],
        'S2': [M.track(k) for k in (4, 5, 6)] + [M.symparity(0)] + [M.track(7), M.symparity(1)],
        'S3': locks[:2] + [M.random_machine(3, 2, SEED + 1)] + locks[2:] + [M.random_machine(3, 3, SEED + 2)],
    }


CONTROLS = [modk2(k, a) for k, a in ((3, 2), (5, 2), (5, 3), (7, 2), (7, 3), (4, 3), (6, 2), (6, 3))]


def gen(m, seed):
    """All formats of one machine (SM-0 generator v2), by format."""
    return {t['sm']['format']: t for t in TK.tasks_for('SMS', m, seed)}


def relabel(t, sid, role, level):
    t = json.loads(json.dumps(t))
    t['id'] = f"SMS-{sid}-{role}-{t['sm']['machine']}-{t['sm']['format']}"
    t['level'] = level
    t['sm']['stream_role'] = role
    return t


def session(sid, ms, ctl, seed, plan=False):
    m1, m2, m3 = ms
    g1, g2, g3 = gen(m1, seed), gen(m2, seed + 1), gen(m3, seed + 2)
    out = []
    for g, role in ((g1, 'm1'), (g2, 'm2')):
        out.append(relabel(g['T'], sid, role, 0))
    for g, role in ((g1, 'm1'), (g2, 'm2')):
        out.append(relabel(g['C1'], sid, role, 1))
    for g, role in ((g1, 'm1'), (g2, 'm2')):
        out.append(relabel(g['P'], sid, role, 2))
    for m, g, role, k in ((m1, g1, 'm1', 3), (m2, g2, 'm2', 4)):
        if 'O' in g and m['Q'] >= 3:
            out.append(relabel(g['O'], sid, role, 3))
        else:                                         # no non-injective lambda: P again, from a fresh draw
            t = relabel(gen(m, seed + 10 + k)['P'], sid, role, 3); t['id'] += '-fresh'; out.append(t)
    out.append(relabel(g3['P'], sid, 'm3', 3)); out.append(relabel(g3['T'], sid, 'm3', 3))
    if plan:                                          # planning variant: C2 exams on the LEARNED machines (Q >= 4)
        for g, role in ((g1, 'm1'), (g2, 'm2')):
            if 'C2' in g:
                out.append(relabel(g['C2'], sid, role, 3))
    gc = gen(ctl, seed + 3)
    for f in ('T', 'P', 'C1'):
        out.append(relabel(gc[f], sid, 'control', 'control'))
    return out


def build(plan=False):
    fams, out = families(), {}
    for fi, (fam, ms) in enumerate(sorted(fams.items())):
        for si, part in enumerate('AB'):
            sid = f'{fam}{part}'
            out[sid] = session(sid, ms[3 * si:3 * si + 3], CONTROLS[2 * fi + si], SEED + 100 * (2 * fi + si), plan)
    return out


if __name__ == '__main__':
    plan = '--plan' in sys.argv                       # the planning variant (approved 2026-12-20): streams_plan/
    d = HERE / ('streams_plan' if plan else 'streams'); d.mkdir(exist_ok=True)
    for sid, ts in build(plan).items():
        (d / f'{sid}-io.json').write_text(json.dumps({'family': f'SMS-{sid[:2]}', 'session': sid, 'material': 'development',
                                                     'generator': 'SM-0 tasks.py v2 + SM-1 streams.py', 'tasks': ts}))
        print(sid, len(ts), {L: sum(t['level'] == L for t in ts) for L in (0, 1, 2, 3, 'control')}, file=sys.stderr)
