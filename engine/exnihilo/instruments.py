"""Gen 24/25: invent instruments and units, then calibrate against hidden physics.

A family of laboratory worlds shares one action space and differs only in hidden law
parameters (gain, memory, delay). The engine never reads those parameters. An
instrument is (action, observer program); applied to every world it induces a
partition of the family. Search is rewarded only for new partitions.

From its archive the engine selects, without labels, a *factor basis*: coarse
instruments that are pairwise orthogonal (every combination of readings occurs),
i.e. candidate independent units of measurement. Only afterwards, for evaluation,
calibration compares those factors with the true hidden parameters.
"""
from __future__ import annotations
import copy
import itertools
import random
from . import laboratory as lab
from .cosmos import IDENT, dump, wrap, infer, execute

PARAMETERS = {'gain': (1, 2, 3), 'memory': (0, 0.5, 1), 'delay': (0, 1, 2)}
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)


def hidden_family(base=None):
    base = base or {'family': 'schedule', 'n': 4, 'k': 2, 'law': {'gain': 1, 'memory': 0, 'delay': 0}, 'depth': 0, 'parents': []}
    worlds = []
    for g, m, d in itertools.product(*PARAMETERS.values()):
        w = copy.deepcopy(base); w['law'] = {'gain': g, 'memory': m, 'delay': d}; lab.validate_world(w); worlds.append(w)
    return worlds


def canonical(labels):
    first = {}; return tuple(first.setdefault(x, len(first)) for x in labels)


def reading(world, action, observer):
    try: return dump(lab.observe_action(world, action, observer, {}))
    except ERR: return 'undefined'


def measure(worlds, action, observer):
    return canonical([reading(w, action, observer) for w in worlds])


def classes(p): return len(set(p))


def orthogonal(p, q):
    return len(set(zip(p, q))) == classes(p) * classes(q)


def factor_basis(partitions, max_classes=4, max_factors=3, pool_cap=150):
    """Unsupervised: the set of up to 3 coarse, pairwise-orthogonal partitions that jointly
    separate the most worlds; ties prefer fewer total classes (simplest units), then
    canonical order. Exact search over the pool (greedy selection failed in the pilot)."""
    order = list(dict.fromkeys(partitions))
    pool = [p for p in order if 2 <= classes(p) <= max_classes][:pool_cap]
    best = ((0, 0, ()), [])
    def joint(ps): return classes(canonical(list(zip(*ps))))
    for r in range(1, max_factors + 1):
        for combo in itertools.combinations(pool, r):
            if r > 1 and not all(orthogonal(a, b) for a, b in itertools.combinations(combo, 2)): continue
            key = (joint(combo), -sum(classes(p) for p in combo), tuple(sorted(combo)))
            if key > best[0]: best = (key, list(combo))
    return best[1]


def truth(worlds):
    return {name: canonical([w['law'][name] for w in worlds]) for name in PARAMETERS}


def calibrate(basis, worlds):
    """Evaluation only: which hidden parameters does the self-chosen basis isolate exactly?"""
    t = truth(worlds); joint = canonical(list(zip(*basis))) if basis else ()
    return {'isolated': sorted(name for name, p in t.items() if p in basis),
            'basis_size': len(basis), 'basis_classes': [classes(b) for b in basis],
            'joint_separation': classes(joint) if basis else 0, 'worlds': len(worlds)}


def search(rounds=400, seed=0, mode='adaptive', consilience=1):
    """adaptive: archive observers that produced new partitions and mutate them.
    random: a fresh 1-3 operator observer every round. Same budget, same scoring."""
    rng = random.Random(seed); worlds = hidden_family(); actions = lab.actions(worlds[0])
    seen = {}; bank = [IDENT]; found = []; witnesses = {}
    for n in range(rounds):
        action = rng.choice(actions)
        if mode == 'adaptive':
            observer = copy.deepcopy(rng.choice(bank))
            for _ in range(rng.randint(1, 2)):
                try: observer = wrap(rng, observer, 'list', {}, bank + [observer])
                except ERR: break
        else:
            observer = IDENT
            for _ in range(rng.randint(1, 3)):
                try: observer = wrap(rng, observer, 'list', {}, [IDENT, observer])
                except ERR: break
        p = measure(worlds, action, observer)
        if classes(p) > 1: witnesses.setdefault(p, set()).add(dump(action))
        if classes(p) > 1 and p not in seen:
            seen[p] = {'action': action, 'observer': observer, 'round': n}; found.append(p)
            if mode == 'adaptive' and observer not in bank and len(bank) < 64: bank.append(observer)
    # Consilience (Gen 25): a factor counts only if instruments using at least
    # `consilience` different interventions (actions) agree on it. Label-free.
    basis = factor_basis([p for p in found if len(witnesses[p]) >= consilience])
    return {'mode': mode, 'seed': seed, 'rounds': rounds, 'partitions': len(found), 'consilience': consilience,
            'consilient_partitions': sum(len(witnesses[p]) >= consilience for p in found),
            'basis': [seen[b] for b in basis], 'calibration': calibrate(basis, worlds)}
