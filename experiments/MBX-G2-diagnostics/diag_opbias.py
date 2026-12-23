"""Null-trained learners: within-task pairwise accuracy for EVERY operator as a pseudo-target (is the excess specific to
the planted memory, or an operator preference?). Development diagnostic."""
import sys, json
from fractions import Fraction
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[2]))
from multiprocessing import get_context

def one(args):
    enc, null, s = args
    from rei.mbx import MBXConfig, MBXController
    from rei.mbx import synthetic2 as W
    from rei.mbx.rng import derive_seed
    c = MBXController(MBXConfig(encoder=enc, exploration_seed=derive_seed('explore', s), projection_seed=derive_seed('projection', s)))
    W.train(c, W.World(task_seed=derive_seed('task', s), reward_seed=derive_seed('reward', s), null=null), 300)
    ev = W.eval_set(9001, 96)
    wins = {}; useful_pw = [0, 0]
    for t, cands, meta in ev:
        d = c.choose_activation(t, cands, mode='exam')
        q = {ref: qu for ref, qu, _, _, _ in d.predicted}
        op = {x.ref: x.record.program[0] for x in cands[3:]}
        for a in q:
            for b in q:
                if a != b:
                    w = wins.setdefault(op[a], [0, 0]); w[1] += 1
                    w[0] += 1 if q[a] > q[b] else (0.5 if q[a] == q[b] else 0)
    return enc, null, s, {k: round(v[0] / v[1], 3) for k, v in wins.items()}

if __name__ == '__main__':
    jobs = [(e, n, s) for e in ('M0', 'M3') for n in ('zero_mean', 'permute', None) for s in range(3)]
    with get_context('spawn').Pool(5) as p:
        for r in p.imap_unordered(one, jobs):
            print(json.dumps(r), flush=True)
