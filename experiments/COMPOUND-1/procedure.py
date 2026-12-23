"""COMPOUND-1: the lesson procedure behind ONE switch (--procedure), and the store it fills. The loop is LESSONS-2's chain (same skips, gate,
relearn, own pieces); what a procedure may change is how one step is asked. A new variant is one more entry in PROCEDURES."""
import contextlib

import killtest as KT
import picker as PK

X = ['input']


@contextlib.contextmanager
def _seeded(rei, own, vis):
    """LESSONS-2's SEEDED: the step's own procedure pieces also start in the forward enumerator, where the input type fits"""
    from rei import seeds, seqtypes as ST
    sl = []
    with contextlib.suppress(Exception):
        ti = ST.fmt_type(ST.infer_types(vis)[0]); sl = [(n, X) for n in sorted(own) if rei.learned_procedures[n]['types']['in'] == ti]
    with seeds.seeded(sl): yield


@contextlib.contextmanager
def _plain(rei, own, vis): yield


# name: (how a step is asked, helpers). helpers: list pieces keep the procedures they call visible (LESSONS-3's H, the default of
# rei/taught.py; False is only for comparison with LESSONS-2).
# 'seeded-h' is LESSONS-3's SEEDED+H, the procedure chosen for COMPOUND-1; 'seeded-ls2' is LESSONS-2's SEEDED.
PROCEDURES = {'seeded-h': (_seeded, True), 'seeded-ls2': (_seeded, False), 'visible-ls2': (_plain, False)}


def switches(procedure):
    """the run's setting of three switches (rei/taught.py HELPERS and CAPTURE, rei/solver.py LIB_RESTORE), the same in every phase and arm; written into setup.json"""
    return {'helpers': PROCEDURES[procedure][1], 'capture': True, 'lib_restore': True}


def in_force():
    """what this process really uses at this moment; written into every row"""
    from rei import solver, taught
    return {'helpers': bool(taught.HELPERS[0]), 'capture': bool(taught.CAPTURE[0]), 'lib_restore': bool(solver.LIB_RESTORE[0])}


@contextlib.contextmanager
def switched(procedure):
    from rei import solver, taught
    want = switches(procedure); old = taught.CAPTURE[0], solver.LIB_RESTORE[0]; taught.CAPTURE[0], solver.LIB_RESTORE[0] = want['capture'], want['lib_restore']
    try:
        with taught.helpers_visible(want['helpers']): yield
    finally: taught.CAPTURE[0], solver.LIB_RESTORE[0] = old


def called(rei, names):
    """names plus every kept piece their programs call, directly or not (a piece whose helper is hidden does not run)"""
    from rei.taught import helpers_closure
    return helpers_closure(rei, names)


@contextlib.contextmanager
def only(rei, held, visible):
    """for the block she holds these pieces and no others; ordinary search sees every library entry held, and the `visible` procedures"""
    from rei import taught
    from rei.solver import lib_name
    keep = set(held) | set(visible); old = rei.archived, getattr(rei, 'learned_procedures', None), getattr(rei, 'procedures', None)
    rei.archived = sorted(n for n in map(lib_name, rei.library) if n not in keep)
    if old[1]: rei.learned_procedures = {n: r for n, r in old[1].items() if n in keep}; rei.procedures = {n: r for n, r in (old[2] or {}).items() if n in keep}
    try:
        with taught.visible(set(visible) & set(rei.learned_procedures or {})): yield
    finally:
        rei.archived, rei.learned_procedures, rei.procedures = old


def save(rei, pieces):
    from rei import taught
    return {'library': [e for e in rei.library], 'procedures': taught.dump_state(rei), 'pieces': pieces}


def merge(into, pieces):
    """add piece records; a piece kept for several concepts keeps them all ('of': {concept: is it that concept's final piece, and right})"""
    for n, r in pieces.items(): into[n] = {**r, 'of': {**into.get(n, r)['of'], **r['of']}}


def fresh(stores):
    """a new REI holding exactly these saved stores; {piece name: its record}"""
    from rei import solver, taught
    rei = solver.Rei(mode='single-shot'); pieces = {}
    if rei.library or getattr(rei, 'learned_procedures', None): raise RuntimeError('a fresh REI holds pieces')
    rei.learned_procedures, rei.procedures = {}, {}
    for s in stores:
        rei.library += [e for e in s['library'] if e not in rei.library]; taught.load_state(rei, s['procedures'])
        merge(pieces, s['pieces'])
    return rei, pieces


def teach(rei, before, w, steps, uses, cases, prepared, procedure, secs, relearn, S, places):
    """One concept, one lesson. before: the pieces held at the start ({name: record}); the picker chooses at most `places` of them per step.
    Returns (row, new pieces). Must run inside rei.solver.language()."""
    import collections
    import diag as D
    from rei import taught
    cnt, new, by_key, asked, same, work, root = collections.Counter(), {}, {}, set(), set(), 0.0, None
    seen = []                                                                  # the switches in force at each asked step
    rests = {}                                                                 # new piece -> {(earlier piece it rests on, used where the lesson did not ask for its concept)}
    for i, (st, sets) in enumerate(zip(steps, prepared)):
        last = i == len(steps) - 1; sub = KT.at(w, st['path']); key = KT._dump(sub); vis, hid, g1, g2 = cases if last else sets; sig = (st['scope'] == (), KT._dump([c['output'] for c in vis]))
        if not last:                                                           # LESSONS-2's skips, in its order
            why = 'repeat' if key in asked else 'bare' if KT.is_bare(sub) else 'few_cases' if len(vis) < KT.MIN_VIS else \
                'identity' if all(KT._dump(c['input']) == KT._dump(c['output']) for c in vis) else 'same_as_kept' if sig in same else None
            if why: cnt['skip_' + why] += 1; continue
        asked.add(key); cnt['asked'] += 1; cnt['asked_a_concept'] += st['path'] in uses
        own = {by_key[k] for k in (KT._dump(KT.at(w, steps[j]['path'])) for j in D.children(steps, i)) if k in by_key}
        own_proc = own & set(getattr(rei, 'learned_procedures', None) or {}); ask, helpers = PROCEDURES[procedure]
        picked, cost = PK.pick(rei, before, vis, places) if before else ([], 0.0)
        work += cost; cnt['picked'] += len(picked)
        try:
            offered = called(rei, picked + [n for n in new if n in before]); see = own_proc | offered
            with only(rei, set(new) | offered, see), taught.helpers_visible(helpers), ask(rei, own_proc, vis):
                seen.append(in_force())
                p, rec, spent, used = KT.learn(rei, S, vis, hid, g1, g2, max(0.1, secs - cost), relearn)
                work += spent; again = p[0] if p is not None and p[0] in before and p[1:] == [X] else None
                label, name = (before[again]['label'], again) if again else KT.keep_step(rei, p, used) if p is not None else (None, None)   # the answer is an earlier piece: no wrapper
                if label == 'procedure' and not again:                         # `only` restores the old tables: keep the new record
                    rec_p, rec_q = rei.learned_procedures[name], rei.procedures[name]
        except Exception as e:  # noqa: BLE001  (an error inside one step fails that step; type only)
            cnt['step_errors'] += 1; cnt['error_' + type(e).__name__] += 1; p, name, rec = None, None, {'found': False, 'gate_pass': False, 'hidden_exact': False}
        if name is not None:
            if label == 'procedure' and not again:
                rei.learned_procedures = {**(rei.learned_procedures or {}), name: rec_p}; rei.procedures = {**(rei.procedures or {}), name: rec_q}
            here = {a for q, a in uses.items() if q[:len(st['path'])] == st['path'] or st['path'][:len(q)] == q}   # A concepts at, below or around this step
            direct = {(n, not here & set(before[n]['of'])) for n in KT.ops_in(p) & set(before)}
            old = direct.union(*(rests.get(n, set()) for n in KT.ops_in(p) if n not in before)); rests.setdefault(name, old)
            new.setdefault(name, {'label': label, 'final': last, 'exact': rec['hidden_exact']}); new[name]['final'] |= last
            by_key[key] = name; same.add(sig); cnt['kept'] += 1; cnt['kept_wrong'] += not rec['hidden_exact']
            cnt['earlier_piece_again'] += bool(again); cnt['steps_with_earlier_piece'] += bool(direct)
            if last: cnt['final_rests_on_earlier'], cnt['final_rests_on_earlier_elsewhere'] = int(bool(old)), int(any(e for _, e in old))
        if last: root = rec
    return {**cnt, 'switches': {k: all(s[k] for s in seen) for k in in_force()}, 'acquired': bool(root['gate_pass'] and root['hidden_exact']), 'kept_wrong_concept': bool(root['gate_pass'] and not root['hidden_exact']), 'work': round(work, 3)}, new
