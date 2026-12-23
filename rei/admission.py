"""Knowledge admission, probation and activation (docs/research/knowledge-admission-proposal.md; advisor's requirements
of 2026-12-18; ADMIT-1).

Tiers of what REI keeps (`Rei(retention=...)`):
  episodic    every solved experience (`Rei.pool`: visible cases, program, component); never offered to search
  procedural  semantic memory (MAC/FAC): specific programs, recalled on demand, not part of the search grammar
  quarantine  extracted candidates without enough evidence, or whose probation expired: kept, never offered, revived
              if they recur
  probation   candidates under test: a bounded number (PROB_OFFER) is offered during LEARNING only, so they can show
              usefulness on later, independent experiences (this breaks the admission paradox)
  concept     admitted knowledge. Admission is NOT activation: concepts are never demoted for disuse
  active      what one task's search is offered: an activation choice over concepts (`Rei(activation=...)`):
              'all' (every concept), 'relevant' (top-k by Rei.select), 'random' (k random concepts: a size-matched
              control for 'relevant')

Retention policies:
  'all'          REI before ADMIT-1: every fit to memory and library material; top-K by count x size, all active
  'episodic'     nothing reaches memory or the library
  'procedural'   memory only, no library
  'admit'        memory + the lifecycle above. A candidate enters probation on a combined score of learner-available
                 signals (no single signal required): recurrence (solutions containing it), compression
                 ((recurrence - 1) x (size - 1)), reliability (distinct experiences it explains), and only if it is
                 novel (behaviour on REI's own probes differs from the identity and every concept/probationer) and
                 affordable (size <= MAX_SIZE). Promotion: used in a solution found AFTER it entered probation
                 (demonstrated utility on an independent experience). Expiry: PROB_ROUNDS rounds unused -> quarantine.
  'admit+canon'  'admit', and concepts with identical behaviour on own probes are canonicalized (the smallest stays a
                 concept, the others go to quarantine)
Everything is chronological: a decision at round t uses REI's own solutions up to t. No hidden or evaluator information
is used; probes are inputs she makes up, and only her own programs' outputs are compared.
"""
from __future__ import annotations

import hashlib
import random

RETENTIONS = ('all', 'episodic', 'procedural', 'admit', 'admit+canon')
ACTIVATIONS = ('all', 'relevant', 'random')
MAX_SIZE, K_PROB, PROB_OFFER, PROB_ROUNDS = 16, 8, 6, 3


def probes(n=40, seed=11):
    """REI's own probe inputs: curriculum-shaped lists and wider ones (outputs are never looked up anywhere)."""
    rng = random.Random(seed); out = []
    for i in range(n):
        lo, hi = (0, 99) if i % 2 == 0 else (-60, 300)
        out.append([rng.randint(lo, hi) for _ in range(rng.randint(0 if i % 2 else 3, 12 if i % 2 else 9))])
    return out


def signature(rei, entry, xs):
    from exnihilo.cosmos import dump, execute
    from rei.solver import ab_ctx
    sig = []
    with ab_ctx(), rei._named():
        for x in xs:
            try: sig.append(dump(execute(entry, x, {})))
            except Exception: sig.append('err')                       # noqa: BLE001  (undefined is a behaviour)
    return tuple(sig)


def state(rei, name):
    return rei.kstate.get(name, 'concept' if rei.retention == 'all' else 'quarantine')


def names_in(rei, tier):
    return [n for n in rei.names() if state(rei, n) == tier]


def consolidate(rei):
    """One consolidation round under 'admit' / 'admit+canon'. Returns the names that entered probation."""
    from exnihilo.cosmos import dump, size
    from rei.solver import lib_name
    now = len(rei.rounds) + 1; xs = probes(); allnames = rei.names()
    # 1. probation outcomes (chronological: uses were counted only from solutions found after entry)
    for n in names_in(rei, 'probation'):
        if rei.uses.get(n, 0) > 0:
            rei.kstate[n] = 'concept'; rei.promoted.append((now, n))
        elif now - rei.born.get(n, now) >= PROB_ROUNDS:
            rei.kstate[n] = 'quarantine'
    # 2. new candidates: combined learner-available signals, novelty and cost as gates
    ident = tuple(dump(x) for x in xs)
    seen = {signature(rei, allnames[n], xs) for n in names_in(rei, 'concept') + names_in(rei, 'probation')}
    have = {dump(e) for e in rei.library}
    scored = []
    for q, c in rei.candidate_counts(rei.solutions):
        if size(q) > MAX_SIZE: continue
        n = lib_name(q)
        if dump(q) in have:
            if state(rei, n) == 'quarantine' and c >= 2:          # a quarantined candidate that recurs is re-tested
                scored.append((c + 0.25 * (c - 1) * (size(q) - 1), q, True))
            continue
        scored.append((c + 0.25 * (c - 1) * (size(q) - 1), q, False))
    entered = []
    for score, q, known in sorted(scored, key=lambda t: (-t[0], dump(t[1]))):
        if len(entered) >= K_PROB: break
        sig = signature(rei, q, xs) if not known else None
        if not known and (sig == ident or sig in seen): continue     # not novel
        n = lib_name(q)
        if not known:
            rei.library.append(q); seen.add(sig)
        rei.kstate[n] = 'probation' if rei.probation else 'concept'; rei.born[n] = now; rei.uses[n] = 0; entered.append(n)
    if rei.retention == 'admit+canon':
        canonicalize(rei, xs)
    rei.archived = names_in(rei, 'quarantine')                   # quarantined entries are never offered
    return entered


def canonicalize(rei, xs=None):
    from exnihilo.cosmos import dump, size
    xs = xs or probes(); seen = set(); allnames = rei.names()
    for n in sorted(names_in(rei, 'concept'), key=lambda k: (size(allnames[k]), dump(allnames[k]))):
        sig = signature(rei, allnames[n], xs)
        if sig in seen: rei.kstate[n] = 'quarantine'
        seen.add(sig)


def activation(rei, task):
    """The names one task's search is offered (before dependency closure): an activation choice over concepts, plus up
    to PROB_OFFER probationers while REI is learning."""
    concepts = names_in(rei, 'concept') if rei.retention in ('admit', 'admit+canon') else list(rei.active())
    if rei.activation == 'relevant':
        act = rei.select(task, pool=concepts)
    elif rei.activation == 'random':
        k = min(rei.topk, len(concepts))
        seed = int(hashlib.sha256(repr([c['input'] for c in task['cases']]).encode()).hexdigest()[:12], 16)
        act = set(random.Random(seed).sample(sorted(concepts), k))
    else:
        act = set(concepts)
    if rei.learning and rei.retention in ('admit', 'admit+canon'):
        prob = sorted(names_in(rei, 'probation'), key=lambda n: (-rei.born.get(n, 0), n))[:PROB_OFFER]
        act |= set(prob)
    return act
