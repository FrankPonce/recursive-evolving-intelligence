"""Domain adapter: Gen 17 on real data — find the differences existing metrics ignore.

Give the engine situations (customers, sites, load profiles, transactions...) as JSON
values of one kind, plus the baseline metrics a market already uses (DSL programs).
Baselines partition the situations; pairs that every baseline treats as identical are
the "lumped" pairs. The engine runs its normal discovery on a training split, then on
held-out situations reports discovered measurements that *separate lumped pairs*:
candidate unpriced dimensions (segmentation, product or pricing opportunities).

What it does not do: it cannot tell whether a dimension matters to anyone. Every
output is a hypothesis with an executable witness; value needs real users/buyers.
Optional domain operators are trusted local Python functions (not sandboxed).
"""
from __future__ import annotations
import contextlib
import itertools
import json
import random
from . import cosmos
from .cosmos import (new_state, step, dump, kind, bounded, infer, execute, compose_world, compact, size,
                     redundant, partition, replay_program)

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)


@contextlib.contextmanager
def installed(operators):
    """Temporarily add trusted domain operators {name: (input_kinds, output_kind, fn)}."""
    added = []
    for name, (ins, out, fn) in (operators or {}).items():
        if name in cosmos.OPS or not name.startswith('d_'): raise ValueError('domain operators need a new d_ name')
        cosmos.OPS[name] = (tuple(ins), out, fn); added.append(name)
    try: yield
    finally:
        for name in added: cosmos.OPS.pop(name, None)


def split(situations, seed=0, train=0.4, probe=0.2):
    if not isinstance(situations, list) or len(situations) < 12: raise ValueError('need at least 12 situations')
    for x in situations: bounded(x)
    if len({kind(x) for x in situations}) != 1: raise ValueError('situations must share one kind')
    if len({dump(x) for x in situations}) != len(situations): raise ValueError('duplicate situations')
    xs = list(situations); random.Random(seed).shuffle(xs)
    a = max(3, int(len(xs) * train)); b = max(3, int(len(xs) * probe))
    return xs[:a], xs[a:a + b], xs[a + b:]


def lumped_pairs(baselines, xs):
    sig = []
    for x in xs:
        row = []
        for b in baselines:
            try: row.append(dump(execute(b, x, {})))
            except ERR: row.append('undefined')
        sig.append(tuple(row))
    return [(i, j) for i, j in itertools.combinations(range(len(xs)), 2) if sig[i] == sig[j]]


def explore(train, probe, trials=3000, seed=0, mode='portfolio', self_relate=False):
    """Run the engine on training situations only (probes are diagnostics). Call inside
    `installed(operators)` when domain operators are used. `self_relate`: see cosmos.SELF_RELATE."""
    s = new_state(seed, {'situations': {'train': train, 'probe': probe}}); s['mode'] = mode
    if self_relate: s['self_relate'] = True
    for _ in range(trials): step(s, mode=mode)
    return s


def programs(s):
    """Distinct end-to-end base-operator programs the run produced, redundancy-filtered."""
    token = cosmos.SELF_RELATE.set(bool(s.get('self_relate')))
    try: yield from _programs(s)
    finally: cosmos.SELF_RELATE.reset(token)


def _programs(s):
    seen = set()
    for t in s['trials']:
        if not t.get('ok') or t['world'] not in s['worlds']: continue
        w = s['worlds'][t['world']]
        try:
            e = compact(compose_world(w, t['program']), s['lib']); size(e)
            if redundant(e) or dump(e) in seen: continue
        except ERR: continue
        seen.add(dump(e)); yield t, e


def discover(situations, baselines, trials=3000, seed=0, operators=None, mode='portfolio', top=10):
    """Returns compact measurements that split situations all baselines lump together."""
    train, probe, held = split(situations, seed)
    for b in baselines: infer(b, kind(train[0]), {})
    with installed(operators):
        s = explore(train, probe, trials, seed, mode)
        lumped = lumped_pairs(baselines, held)
        found = []
        for t, e in programs(s):
            try: out = [execute(e, x, {}) for x in held]
            except ERR: continue
            # A dimension must be a measurement, not a copy: an injective re-encoding
            # "separates" every pair trivially. Require compression (few classes).
            classes = len({dump(v) for v in out})
            if classes > max(2, len(held) // 4): continue
            separated = [(i, j) for i, j in lumped if dump(out[i]) != dump(out[j])]
            if separated: found.append({'program': e, 'operators': size(e) - 1, 'separates': len(separated), 'classes': classes,
                                        'example_pair': [held[separated[0][0]], held[separated[0][1]]],
                                        'readings': [out[separated[0][0]], out[separated[0][1]]], 'trial': t['trial']})
    # Prefer dimensions that split many lumped pairs with few operators (simple, broad).
    found.sort(key=lambda f: (-f['separates'], f['operators'], dump(f['program'])))
    kept = []; parts = set()
    for f in found:
        p = partition([execute(f['program'], x, {}) for x in held]) if not operators else dump(f['program'])
        if p in parts: continue
        parts.add(p); kept.append(f)
        if len(kept) >= top: break
    return {'situations': len(situations), 'held_out': len(held), 'baselines': baselines,
            'lumped_pairs': len(lumped), 'candidates': len(found), 'unpriced_dimensions': kept,
            'status': 'hypotheses with executable witnesses on held-out situations; value to any customer unvalidated'}
