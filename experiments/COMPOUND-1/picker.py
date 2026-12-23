"""COMPOUND-1: which kept pieces are offered. TEXTBOOK-1's PICK6 rule (experiments/TEXTBOOK-1/offer.py `pick`: +37 on the 724 against -1 for
offering everything), applied to pieces she learned: same score, same steps before and after, no constant k. Sees visible cases only, uses
no training and no label, and its work is charged to the solve."""
PLACES, MAX_CASES, EXACT_AFTER_STEP = 6, 8, 2.5
BEFORE = ((None, lambda x: x), ('reverse', lambda x: x[::-1]), ('d_nsort', sorted), ('d_tail', lambda x: x[1:]), ('d_init', lambda x: x[:-1]))
AFTER = [f for _, f in BEFORE[1:]] + [sum, max, min, len, lambda x: x[0], lambda x: x[-1]]


def _after(outs, ys):
    for f in AFTER:
        try:
            if all(f(o) == y for o, y in zip(outs, ys)): return True
        except (ValueError, IndexError, TypeError): pass
    return False


def pick(rei, pieces, cases, places=PLACES):
    """([names], best first; reference seconds spent)"""
    import procedure as P
    from exnihilo import cosmos, macfac, semantic_memory as SM
    from rei import work as W
    from rei.solver import ERR, Rei, ab_ctx
    size = lambda v: len(v) + 1 if isinstance(v, list) else 1  # noqa: E731
    ints = lambda v: isinstance(v, list) and all(type(a) is int for a in v)  # noqa: E731
    xs, ys = [c['input'] for c in cases[:MAX_CASES]], [c['output'] for c in cases[:MAX_CASES]]
    if not pieces or not xs or not all(map(ints, xs)) or not (all(map(ints, ys)) or all(type(y) is int for y in ys)): return [], 0.0
    m = W.Meter(); ranked, same = [], set()
    with W.work_mode(m), P.only(rei, P.called(rei, pieces), P.called(rei, pieces)), ab_ctx(), rei._named():
        ft = macfac.features(list(zip(xs, ys))); inputs = [(n, [f(x) for x in xs]) for n, f in BEFORE]; inputs = [z for i, z in enumerate(inputs) if i == 0 or z[1] != xs]
        for name in sorted(pieces):
            best, key = None, []
            for before, zs in inputs:
                try: outs = [cosmos.execute([name, ['input']], z, {}) for z in zs]
                except ERR: key.append(None); continue
                key.append(repr(outs))
                if outs == zs or len(outs) > 1 and all(o == outs[0] for o in outs) or not (all(map(ints, outs)) or all(type(o) is int for o in outs)): continue
                m.charge('visits_logical', 2 * sum(map(size, outs + xs + ys)) + len(AFTER) * sum(map(size, outs)) // 8)
                near = (Rei.one_step(outs, ys) if isinstance(ys[0], list) and isinstance(outs[0], list) else 0.0) if outs != ys else 3.0
                if near < EXACT_AFTER_STEP and isinstance(outs[0], list) and _after(outs, ys): near = EXACT_AFTER_STEP
                s = 0.5 * sum(SM.similarity(o, y) for o, y in zip(outs, ys)) / len(ys) + 0.5 * macfac.cosine(ft, macfac.features(list(zip(xs, outs)))) + near - (0.25 if before else 0.0)
                if best is None or s > best: best = s
            if best is not None and tuple(key) not in same: same.add(tuple(key)); ranked.append((-best, name))
    return [n for _, n in sorted(ranked)[:places]], m.units() / W.SCALE
