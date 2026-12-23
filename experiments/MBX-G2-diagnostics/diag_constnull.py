import sys, json
from fractions import Fraction
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[2]))
from multiprocessing import get_context

def one(args):
    enc, sign, s = args
    from rei.mbx import MBXConfig, MBXController
    from rei.mbx import synthetic2 as W
    from rei.mbx.rng import derive_seed
    from rei.mbx.types import CognitiveOutcome
    c = MBXController(MBXConfig(encoder=enc, exploration_seed=derive_seed('explore', s), projection_seed=derive_seed('projection', s)))
    w = W.World(task_seed=derive_seed('task', s), reward_seed=derive_seed('reward', s))
    hits = {}
    for _ in range(300):
        t, cands, meta = w.task()
        d = c.choose_activation(t, cands, mode='learn')
        op = next(x for x in cands if x.ref == d.selected_ref).record.program[0]
        hits[op] = hits.get(op, 0) + 1
        c.observe(d, CognitiveOutcome(d.decision_id, d.selected_ref, accepted=(sign > 0), work_consumed=Fraction(3 if sign > 0 else 10), allowance=Fraction(10)))
    sup = {}
    wins = {}
    for t, cands, meta in W.eval_set(9001, 96):
        d = c.choose_activation(t, cands, mode='exam')
        q = {r: qu for r, qu, _, _, _ in d.predicted}; su = {r: s_ for r, _, _, s_, _ in d.predicted}
        op = {x.ref: x.record.program[0] for x in cands[3:]}
        for a in q:
            sup.setdefault(op[a], []).append(su[a])
            for b in q:
                if a != b:
                    ww = wins.setdefault(op[a], [0, 0]); ww[1] += 1; ww[0] += 1 if q[a] > q[b] else (0.5 if q[a] == q[b] else 0)
    return enc, sign, s, {k: round(v[0] / v[1], 2) for k, v in sorted(wins.items())}, {k: round(sum(v) / len(v)) for k, v in sorted(sup.items())}, hits

if __name__ == '__main__':
    jobs = [(e, sg, s) for e in ('M0', 'M3') for sg in (1, -1) for s in range(2)]
    with get_context('spawn').Pool(5) as p:
        for r in p.imap_unordered(one, jobs):
            print(json.dumps(r), flush=True)
