"""Synthetic world v2 for Gate 2 diagnostics (development only; no REI solver, no hidden data).

Strengthened after Astra's review of v1 (item 3). Independent SplitMix64 streams: task generation, reward
randomization and evaluation sets each have their own seed; exploration is the controller's own stream. Evaluation
sets are generated once from a fixed seed and shared by every arm.

Task types (balanced, one quarter each) and the planted useful memory:
    sort     y = sorted(x)[1:]              useful: sort       P(success | useful) 0.90, otherwise 0.10
    reverse  y = reversed(x) + [0]          useful: reverse    0.60 / 0.05
    dedupe   y = reversed(unique(x))        useful: unique     0.75 / 0.10
    drop     y = [2v for v in x[1:]]        useful: d_tail     0.45 / 0.00
Unequal difficulty separates RAW from ADV. Every task's shortlist holds three useless anchors and six eligible memories
(the four useful-for-some-type memories plus two distractors). The useful memory's CTX position cycles through all six
eligible positions (balanced); the others are shuffled. Memory references are fresh on every task, so learning must
generalize from structure and behavior.

Rule variants:
    stationary   the table above;
    reversal     after `switch` training tasks, sort and reverse swap their useful memories (observations unchanged);
    context      inputs come from two observable regimes (values 0-19, or 50-99); in the large-value regime the useful
                 memory for sort tasks is d_nsort instead of sort (observations otherwise alike).
Unseen structure: evaluation memories packaged as a call to a private named dependency whose body is the operator
(same behavior, never seen in training).
Feedback: optional symmetric noise (outcome flipped with probability `noise`). Delays are a later extension.
Nulls: 'random' (success drawn independently of the selection at the type's ACT base rate), 'zero_mean' (success with
probability 1/11, so the expected RAW reward is about 0), and 'permute' (real outcomes permuted across the decisions
of each block of 50 before the learner sees them).
"""
from __future__ import annotations

from fractions import Fraction

from rei.mbx.rng import SplitMix64, derive_seed
from rei.mbx.types import Candidate, CognitiveOutcome, LearnerTask, MemoryRecord

OPS = {
    'sort': lambda x: tuple(sorted(x)),
    'reverse': lambda x: tuple(reversed(x)),
    'unique': lambda x: tuple(dict.fromkeys(x)),
    'd_tail': lambda x: x[1:],
    'd_nsort': lambda x: tuple(sorted(x, reverse=True)),
    'd_every2': lambda x: x[::2],
    'd_init': lambda x: x[:-1],
}
TYPES = {
    'sort': (lambda x: tuple(sorted(x))[1:], 'sort', Fraction(9, 10), Fraction(1, 10)),
    'reverse': (lambda x: tuple(reversed(x)) + (0,), 'reverse', Fraction(6, 10), Fraction(1, 20)),
    'dedupe': (lambda x: tuple(reversed(tuple(dict.fromkeys(x)))), 'unique', Fraction(3, 4), Fraction(1, 10)),
    'drop': (lambda x: tuple(2 * v for v in x[1:]), 'd_tail', Fraction(9, 20), Fraction(0)),
}
TYPE_ORDER = ('sort', 'reverse', 'dedupe', 'drop')
ELIGIBLE = ('sort', 'reverse', 'unique', 'd_tail', 'd_nsort', 'd_every2')
ANCHORS = (('d_init', ('input',)), ('d_tail', ('d_init', ('input',))), ('d_nsort', ('d_init', ('input',))))


def _run(program, x):
    if program == ('input',):
        return x
    return OPS[program[0]](_run(program[1], x))


class World:
    def __init__(self, task_seed=1, reward_seed=2, rule='stationary', switch=150, noise=Fraction(0), null=None,
                 packaged=False):
        self.trng, self.rrng = SplitMix64(task_seed), SplitMix64(reward_seed)
        self.rule, self.switch, self.noise, self.null, self.packaged = rule, switch, Fraction(noise), null, packaged
        self.n = 0

    # ---- the planted rule ------------------------------------------------------------------------------------------
    def useful(self, kind, regime, t_index):
        u = TYPES[kind][1]
        if self.rule == 'reversal' and t_index >= self.switch and kind in ('sort', 'reverse'):
            u = 'reverse' if kind == 'sort' else 'sort'
        if self.rule == 'context' and regime == 1 and kind == 'sort':
            u = 'd_nsort'
        return u

    def p_success(self, kind, op, regime, t_index):
        _, _, p_right, p_other = TYPES[kind]
        return p_right if op == self.useful(kind, regime, t_index) else p_other

    # ---- tasks -----------------------------------------------------------------------------------------------------
    def task(self):
        """(LearnerTask, candidates, meta) with meta = {'kind', 'regime', 'index', 'p': {ref: P(success)}}."""
        rng, i = self.trng, self.n
        self.n += 1
        kind = TYPE_ORDER[i % 4]                         # balanced: every 24 tasks cover each type x position
        regime = rng.uniform(2) if self.rule == 'context' else 0
        lo = 50 if regime else 0
        xs = []
        for _ in range(3):
            n = 4 + rng.uniform(4)
            x = [lo + rng.uniform(20) for _ in range(n)]
            if kind == 'dedupe':
                x[rng.uniform(n)] = x[rng.uniform(n)]
            xs.append(tuple(x))
        make = TYPES[kind][0]
        task = LearnerTask(tuple((x, make(x)) for x in xs))
        u = self.useful(kind, regime, i)
        others = [o for o in ELIGIBLE if o != u]
        order = []
        while others:
            order.append(others.pop(rng.uniform(len(others))))
        pos = (i // 4) % len(ELIGIBLE)                  # balanced position of the useful memory
        order.insert(pos, u)
        progs = list(ANCHORS) + [(o, ('input',)) for o in order]
        cands = []
        for r, prog in enumerate(progs):
            deps = ()
            program = prog
            if self.packaged and r >= len(ANCHORS):
                name = 'd_l%08x' % (derive_seed('pkg', i, r) & 0xFFFFFFFF)
                deps, program = ((name, prog),), (name, ('input',))
            origin = (((4, 1, 3, 3), _run(prog, (4, 1, 3, 3))),)
            rec = MemoryRecord(ref=f'w{i:05d}-{r}', op_name='d_m%010x' % (i * 16 + r), program=program, deps=deps,
                               cases=origin, via='bidir')
            cands.append(Candidate(rec, tuple(_run(prog, x) for x, _ in task.cases), 0.5, r, len(progs)))
        p = {c.ref: (self.p_success(kind, progs[r][0], regime, i) if r >= len(ANCHORS) else Fraction(0))
             for r, c in enumerate(cands)}
        return task, cands, {'kind': kind, 'regime': regime, 'index': i, 'p': p,
                             'useful_ref': cands[len(ANCHORS) + pos].ref}

    def draw(self, meta, ref):
        """Outcome draw for the selected memory (reward stream only)."""
        if self.null == 'random':
            kind = meta['kind']
            base = (TYPES[kind][2] + 5 * TYPES[kind][3]) / 6     # ACT's expected rate with a uniformly placed useful memory
            ok = self.rrng.bernoulli(base.numerator, base.denominator)
        elif self.null == 'zero_mean':
            ok = self.rrng.bernoulli(1, 11)
        elif self.null in ('const_pos', 'const_neg'):
            ok = self.null == 'const_pos'
            self.rrng.next_u64()                          # keep stream consumption aligned with the other nulls
        else:
            p = meta['p'][ref]
            ok = self.rrng.bernoulli(p.numerator, max(p.denominator, 1))   # p = 0 still consumes one draw
        if self.noise and self.rrng.bernoulli(self.noise.numerator, self.noise.denominator):
            ok = not ok
        if self.null in ('const_pos', 'const_neg'):
            return ok, Fraction(3 if ok else 10)          # constant reward: +0.97 or -0.1, exactly
        work = Fraction(3 + self.rrng.uniform(4)) if ok else Fraction(10)
        return ok, work

    def outcome(self, decision, cands, meta, drawn=None):
        """Participation (solution_dependencies) is reported only in the honest world: under every null it is empty,
        so no information about the selection reaches the learner."""
        sel = next(c for c in cands if c.ref == decision.selected_ref)
        ok, work = drawn if drawn is not None else self.draw(meta, sel.ref)
        honest = self.null is None and ok and sel.ref == meta['useful_ref']
        deps = frozenset({sel.record.op_name}) if honest else frozenset()
        return CognitiveOutcome(decision.decision_id, sel.ref, available=True, accepted=ok, solution_dependencies=deps,
                                work_consumed=work, allowance=Fraction(10), via='bidir' if ok else None)


def eval_set(seed, n, rule='stationary', packaged=False, t_index=None):
    """A fixed evaluation set shared by all arms: n tasks from an independent stream. t_index fixes the rule phase."""
    w = World(task_seed=seed, reward_seed=derive_seed(seed, 'unused'), rule=rule, packaged=packaged,
              switch=0 if t_index else 10 ** 9)
    return [w.task() for _ in range(n)]


def train(controller, world, n, permute_block=50, delay_block=None):
    """n learning-mode decisions. world.null == 'permute' feeds outcomes permuted within blocks of `permute_block`;
    `delay_block` feeds REAL outcomes in their own order, but only after each block of decisions completes (the
    matched-delay control for the permutation null)."""
    if delay_block and world.null != 'permute':
        done = 0
        while done < n:
            block = []
            for _ in range(min(delay_block, n - done)):
                t, cands, meta = world.task()
                d = controller.choose_activation(t, cands, mode='learn')
                block.append((d, cands, meta, world.draw(meta, d.selected_ref)))
            for d, cands, meta, drawn in block:
                controller.observe(d, world.outcome(d, cands, meta, drawn))
            done += len(block)
        return
    if world.null != 'permute':
        for _ in range(n):
            t, cands, meta = world.task()
            d = controller.choose_activation(t, cands, mode='learn')
            controller.observe(d, world.outcome(d, cands, meta))
        return
    done = 0
    while done < n:
        block = []
        for _ in range(min(permute_block, n - done)):
            t, cands, meta = world.task()
            d = controller.choose_activation(t, cands, mode='learn')
            block.append((d, cands, meta, world.draw(meta, d.selected_ref)))
        draws = [b[3] for b in block]
        perm = list(range(len(draws)))
        for i in range(len(perm) - 1, 0, -1):            # Fisher-Yates on the reward stream
            j = world.rrng.uniform(i + 1)
            perm[i], perm[j] = perm[j], perm[i]
        for (d, cands, meta, _), k in zip(block, perm):
            controller.observe(d, world.outcome(d, cands, meta, draws[k]))
        done += len(block)


def evaluate(controller, tasks):
    """Read-only exam evaluation. Per task: greedy choice (with the prior), learned-only ranking (q_util alone, ties
    broken by CTX rank), pairwise accuracy of the useful memory against each other candidate (tie = 1/2), margin, and
    regret = P(success | best) - P(success | chosen)."""
    out = {'n': len(tasks), 'greedy_hits': 0, 'noprior_hits': 0, 'pair': Fraction(0), 'pairs': 0, 'ties': 0,
           'margin': Fraction(0), 'regret': Fraction(0), 'regret_noprior': Fraction(0), 'by_kind': {}, 'by_regime': {},
           'op_wins': {}}
    for t, cands, meta in tasks:
        d = controller.choose_activation(t, cands, mode='exam')
        q = {ref: Fraction(qu, 4096) for ref, qu, _, _, _ in d.predicted}
        rank = {c.ref: c.shortlist_rank for c in cands}
        u = meta['useful_ref']
        p = meta['p']
        best = max(p[r] for r in d.candidate_refs)
        noprior = max(d.candidate_refs, key=lambda r: (q.get(r, 0), -rank[r])) if q else d.greedy_ref
        out['greedy_hits'] += d.selected_ref == u
        out['noprior_hits'] += noprior == u
        out['regret'] += best - p[d.selected_ref]
        out['regret_noprior'] += best - p[noprior]
        best_refs = {r for r in d.candidate_refs if p[r] == best}
        k = out['by_kind'].setdefault(meta['kind'], [0, 0])
        k[0] += d.selected_ref in best_refs; k[1] += 1
        g = out['by_regime'].setdefault(meta.get('regime', 0), [0, 0, 0])
        g[0] += d.selected_ref in best_refs; g[1] += noprior in best_refs; g[2] += 1
        if q:
            ops = {c.ref: _op(c) for c in cands}
            for a in d.candidate_refs:
                for b in d.candidate_refs:
                    if a != b:
                        w = out['op_wins'].setdefault(ops[a], [Fraction(0), 0]); w[1] += 1
                        w[0] += 1 if q[a] > q[b] else (Fraction(1, 2) if q[a] == q[b] else 0)
        if q:
            others = [r for r in d.candidate_refs if r != u]
            for r in others:
                out['pairs'] += 1
                if q[u] > q[r]:
                    out['pair'] += 1
                elif q[u] == q[r]:
                    out['pair'] += Fraction(1, 2); out['ties'] += 1
            out['margin'] += q[u] - max(q[r] for r in others)
    n = len(tasks)
    opw = {k: a / b for k, (a, b) in sorted(out['op_wins'].items())}
    return {'op_winrate': opw, 'op_spread': (max(opw.values()) - min(opw.values())) if opw else None,
            'by_regime': {str(k): {'greedy': Fraction(a, c), 'noprior': Fraction(b, c)} for k, (a, b, c) in out['by_regime'].items()},
            'greedy_acc': out['greedy_hits'] / n, 'noprior_acc': out['noprior_hits'] / n,
            'pairwise': (out['pair'] / out['pairs']) if out['pairs'] else None,
            'tie_rate': (Fraction(out['ties'], out['pairs'])) if out['pairs'] else None,
            'margin': out['margin'] / n, 'regret': out['regret'] / n, 'regret_noprior': out['regret_noprior'] / n,
            'by_kind': {k: Fraction(a, b) for k, (a, b) in out['by_kind'].items()}}


def code_overlap(controller, tasks):
    """Representation diagnostics (MBX scorer only): mean fraction of shared active cells between candidates of one
    task; between the SAME memory operator on different tasks; between DIFFERENT operators on different tasks."""
    from rei.mbx import features as F
    from rei.mbx.budget import Ledger
    enc = controller.scorer.enc
    per = []
    for t, cands, meta in tasks:
        anchors, elig = cands[:3], cands[3:]
        tb, cb = F.task_block(t), F.context_block(t, anchors, len(elig), None, [])
        xs = [F.to_vector(tb, cb, F.memory_block(c.record), F.relation_block(t, c, anchors)) for c in elig]
        codes = enc.encode(F.to_vector(tb, cb), xs, Ledger())['codes']
        per.append({c.record.program[0] if not c.record.deps else c.record.deps[0][1][0]: set(K) for c, K in zip(elig, codes)})

    def ov(a, b):
        return Fraction(len(a & b), max(len(a), len(b), 1))
    within = [ov(a, b) for d in per for i, a in enumerate(d.values()) for j, b in enumerate(d.values()) if i < j]
    same, diff = [], []
    for i in range(len(per) - 1):
        a, b = per[i], per[i + 1]
        for oa, ka in a.items():
            for ob, kb in b.items():
                (same if oa == ob else diff).append(ov(ka, kb))
    mean = lambda v: sum(v, Fraction(0)) / len(v) if v else None  # noqa: E731
    return {'within_task': mean(within), 'across_same_op': mean(same), 'across_diff_op': mean(diff)}


def _op(c):
    """The operator a candidate applies (packaged memories: their dependency's operator)."""
    return c.record.deps[0][1][0] if c.record.deps else c.record.program[0]


# ---- candidate-pool perturbations (M3 stability; Astra's third review, item 1) -----------------------------------------
PERTURBATIONS = ('add_irrelevant', 'remove_unrelated', 'near_duplicate', 'reorder', 'shrink', 'grow')


def perturb(entry, kind, seed):
    """A perturbed copy of an evaluation entry (task, candidates, meta). The task and every kept memory (same reference)
    are unchanged; only the eligible pool changes. CTX positions are reassigned in the new order."""
    task, cands, meta = entry
    rng = SplitMix64(derive_seed('perturb', kind, seed, meta['index']))
    anchors, elig = list(cands[:3]), list(cands[3:])
    p = dict(meta['p'])
    i = meta['index']

    def mk(op, r, packaged=False):
        prog = (op, ('input',))
        deps, program = (), prog
        if packaged:
            name = 'd_l%08x' % (derive_seed('pkg2', i, r) & 0xFFFFFFFF)
            deps, program = ((name, prog),), (name, ('input',))
        origin = (((4, 1, 3, 3), _run(prog, (4, 1, 3, 3))),)
        rec = MemoryRecord(ref=f'w{i:05d}-x{r}-{kind}', op_name='d_m%010x' % (i * 16 + 13 + r), program=program,
                           deps=deps, cases=origin, via='bidir')
        return Candidate(rec, tuple(_run(prog, x) for x, _ in task.cases), 0.5, 0, 0)
    useful = meta['useful_ref']
    if kind == 'add_irrelevant':
        c = mk('d_init', 0); p[c.ref] = Fraction(0)
        elig.insert(rng.uniform(len(elig) + 1), c)
    elif kind == 'remove_unrelated':
        drop = [c for c in elig if c.ref != useful and _op(c) in ('d_every2', 'd_nsort')]
        elig.remove(drop[rng.uniform(len(drop))])
    elif kind == 'near_duplicate':
        src = next(c for c in elig if c.ref == useful)
        c = mk(_op(src), 1, packaged=True); p[c.ref] = p[useful]
        elig.insert(rng.uniform(len(elig) + 1), c)
    elif kind == 'reorder':
        order = []
        while elig:
            order.append(elig.pop(rng.uniform(len(elig))))
        elig = order
    elif kind == 'shrink':
        keep = [c for c in elig if c.ref == useful]
        rest = [c for c in elig if c.ref != useful]
        while len(keep) < 4:
            keep.append(rest.pop(rng.uniform(len(rest))))
        elig = [c for c in elig if c in keep]
    elif kind == 'grow':
        for r, op in enumerate(('d_init', 'd_every2', 'd_nsort')):
            c = mk(op, 2 + r, packaged=True); p[c.ref] = Fraction(0) if op != TYPES[meta['kind']][1] else p[useful]
            elig.insert(rng.uniform(len(elig) + 1), c)
    else:
        raise ValueError(kind)
    allc = anchors + elig
    out = [Candidate(c.record, c.outputs, c.ctx_score, r, len(allc)) for r, c in enumerate(allc)]
    return task, out, {**meta, 'p': {c.ref: p[c.ref] for c in out}}


def stability(controller, base, perturbed):
    """Prediction stability for memories present in both pools (same reference): mean |q - q'| (Q12 -> real), the
    fraction of tasks whose greedy and learned-only choices are unchanged, and (sparse scorers) mean code overlap of
    the same memory between the two pools."""
    dq, same_greedy, same_np, codes = [], 0, 0, []
    for e0, e1 in zip(base, perturbed):
        d0 = controller.choose_activation(*e0[:2], mode='exam')
        d1 = controller.choose_activation(*e1[:2], mode='exam')
        q0 = {r: qu for r, qu, *_ in d0.predicted}
        q1 = {r: qu for r, qu, *_ in d1.predicted}
        dq += [abs(q0[r] - q1[r]) / 4096 for r in q0 if r in q1]
        same_greedy += d0.selected_ref == d1.selected_ref
        rank0 = {c.ref: c.shortlist_rank for c in e0[1]}
        rank1 = {c.ref: c.shortlist_rank for c in e1[1]}
        np0 = max(q0, key=lambda r: (q0[r], -rank0[r])) if q0 else None
        np1 = max(q1, key=lambda r: (q1[r], -rank1[r])) if q1 else None
        same_np += np0 == np1
        if getattr(controller.scorer, 'enc', None) is not None:
            k0, k1 = _codes(controller, e0), _codes(controller, e1)
            codes += [Fraction(len(k0[r] & k1[r]), max(len(k0[r]), 1)) for r in k0 if r in k1]
    n = len(base)
    mean = lambda v: sum(v, Fraction(0)) / len(v) if v else None  # noqa: E731
    return {'mean_abs_dq': mean([Fraction(x) for x in dq]), 'same_greedy': Fraction(same_greedy, n),
            'same_noprior': Fraction(same_np, n), 'code_overlap_same_memory': mean(codes)}


def _codes(controller, entry):
    from rei.mbx import features as F
    from rei.mbx.budget import Ledger
    t, cands, meta = entry
    anchors, elig = cands[:3], cands[3:]
    tb, cb = F.task_block(t), F.context_block(t, anchors, len(elig), None, [])
    xs = [F.to_vector(tb, cb, F.memory_block(c.record), F.relation_block(t, c, anchors)) for c in elig]
    codes = controller.scorer.enc.encode(F.to_vector(tb, cb), xs, Ledger())['codes']
    return {c.ref: set(K) for c, K in zip(elig, codes)}
