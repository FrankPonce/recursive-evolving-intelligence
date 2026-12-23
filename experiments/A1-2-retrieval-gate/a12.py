"""A1-2 mechanisms (development; REI's own code, built on the verbatim BABEL lineage via harness.py).

EXPAND (retrieval): BABEL's candidate set, plus
  1. one-step neighbours of every acting candidate: every render.repair category (entities only from the request), a
     quantifier flip, and dropping spurious extra operations;
  2. entity skeletons: for each operation, readings built only from what the request mentions (people, titles, days,
     role, plus range and part-of-day phrases from REI's lexicon), with "one" and "all", and for "move" every
     destination the request supports (a mentioned day, a part of day, or the earliest-slot policy).
The verifier still chooses; nothing here invents an entity the request does not contain.

GATE (safety): act only if the chosen reading passes the verifier threshold AND a second, independently trained verifier
(BABEL-2's, "Y") ranks the same reading first among the same candidates. Otherwise ask (a safe outcome).
"""
from __future__ import annotations

import re

import harness as HN

R, IR, H, B2 = HN.R, HN.IR, HN.H, HN.B2
OPS, PARTS = R.OPS, R.PARTS


def _ok(ir):
    return ir is not None and ir.get('op') and H.valid(ir) and not (not ir['select'] and ir['op'] in ('move', 'cancel'))


def _clean(ir):
    x = R._c(ir); x = {k: x[k] for k in ('op', 'quant', 'select', 'exclude', 'dest', 'extra_ops')} | {'alternatives': []}
    x['select'] = sorted(set(map(tuple, x['select']))); x['exclude'] = sorted(set(map(tuple, x['exclude'])))
    if x['op'] == 'free':
        x['quant'] = 'one'
    if x['op'] != 'move':
        x['dest'] = {}
    rng = [v for k, v in x['select'] if k == 'range']
    if x['op'] == 'move' and x['dest'] and rng and 'range' not in x['dest']:
        x['dest'] = dict(x['dest']) | {'range': rng[0]}
    return x


def entities(S, t, toks):
    e = R.request_entities(toks)
    words = ' ' + ' '.join(w if not w.startswith('<') else '_' for w, _ in toks) + ' '
    for phrase, atom in S.lex.items():
        if atom.startswith(('RANGE:', 'PART:')) and re.search(r'(?<![a-z_])' + re.escape(phrase) + r'(?![a-z_])', words):
            kind = 'range' if atom.startswith('RANGE:') else 'part'
            e.setdefault(kind, [])
            if atom.split(':', 1)[1] not in e[kind]:
                e[kind].append(atom.split(':', 1)[1])
    return e


def skeletons(e):
    sel_base = [(k, v) for k in ('with', 'title', 'role', 'range') for v in e.get(k, [])]
    days, parts = e.get('day', []), e.get('part', [])
    out = []
    for op in OPS:
        if op == 'free':
            sel = [('day', d) for d in days] + [('range', r) for r in e.get('range', [])] + [('part', p) for p in parts]
            if sel:
                out.append({'op': 'free', 'quant': 'one', 'select': sel, 'exclude': [], 'dest': {}, 'extra_ops': []})
            continue
        for q in ('one', 'all'):
            if op != 'move':
                sel = sel_base + [('day', d) for d in days]
                if sel:
                    out.append({'op': op, 'quant': q, 'select': sel, 'exclude': [], 'dest': {}, 'extra_ops': []})
                continue
            dests = [{'policy': 'earliest'}] + [{'day': d} for d in days]
            dests += [d | {'part': p} for d in list(dests) for p in parts]
            for d in dests:
                sel = sel_base + [('day', x) for x in days if x != d.get('day')]
                if sel:
                    out.append({'op': 'move', 'quant': q, 'select': sel, 'exclude': [], 'dest': d, 'extra_ops': []})
    return out


def expand(S, text, which='x'):
    t, toks, base = S.candidates(text, which)
    e = entities(S, t, toks)
    cands = dict(base)
    def add(ir):
        if _ok(ir):
            x = _clean(ir)
            if _ok(x):
                cands.setdefault(R.canon_key(x), x)
    seeds = [c for c in base.values() if c is not None]
    for c in seeds:
        add(c | {'extra_ops': []})
        add(R._c(c) | {'quant': 'one' if c['quant'] == 'all' else 'all'})
        for cat in R.CATS[1:]:
            for x in R.repair(c, cat, e):
                add(x)
    for s in skeletons(e):
        add(s)
    return t, toks, base, cands


def decide_strict(S, t, toks, base, big, y_base=0.0):
    """EXPAND-strict. X's own decision on its base candidates is kept when it acts (optionally also needing Y's score
    >= y_base on that reading). Otherwise the top reading of the expanded set is acted on only if it is an expanded-only
    reading scored >= theta_y by BOTH verifiers (theta_y = Y's VAL-calibrated threshold, 0.80); else ask.
    Returns (ir, decision, info) with decision in act / choose (ask) / abstain."""
    th_x, th_y = S.theta['x'], S.theta['y']
    keys = list(big); rend = [R.render(big[k]) for k in keys]
    px = S.verifier('x').proba(t, rend)[:, 0]; py = S.verifier('y').proba(t, rend)[:, 0]
    bi = max((i for i, k in enumerate(keys) if k in base), key=lambda i: px[i])
    if big[keys[bi]] is not None and px[bi] >= th_x and py[bi] >= y_base:
        return big[keys[bi]], 'act', {'branch': 'base', 'px': float(px[bi]), 'py': float(py[bi])}
    ti = int(px.argmax()); top = big[keys[ti]]
    if top is None:
        return None, 'abstain', {'branch': 'none', 'px': float(px[ti])}
    if keys[ti] not in base and px[ti] >= th_y and py[ti] >= th_y:
        return top, 'act', {'branch': 'expanded', 'px': float(px[ti]), 'py': float(py[ti])}
    return top, 'choose', {'branch': 'ask', 'px': float(px[ti]), 'py': float(py[ti])}


def decide(S, t, toks, cands, gate=False, which='x'):
    """BABEL-2 decision rule with verifier `which`; with gate=True, an act also needs Y's agreement."""
    v, th = S.verifier(which), S.theta[which]
    ir, dec, p, _ = B2.decide(v.proba, t, toks, cands, th)
    info = {'p': p}
    if gate and dec == 'act':
        keys = list(cands); Py = S.verifier('y').proba(t, [R.render(cands[k]) for k in keys])[:, 0]
        agree = keys[int(Py.argmax())] == R.canon_key(ir)
        info |= {'y_agree': agree, 'y_p': float(Py[keys.index(R.canon_key(ir))])}
        if not agree:
            dec = 'choose'
    return ir, dec, info
