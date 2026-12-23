"""FORM-CHECK (CUSTODIAN ONLY: reads concept programs): are the function bodies of a verified program among those today's
single-shot REI can use, and does a 10 s solve complete the program's level? No solves.

    py -3.12 experiments/FORM-CHECK/form_check.py bodies|levels OUT.json --witnesses FILE --families DIR --io DIR --keys K,K [--cap N]
    py -3.12 experiments/FORM-CHECK/form_check.py bodies OUT.json --control

Prints and writes concept keys, flags, levels and counts only: never programs, bodies, cases or operator names.

bodies: for every higher-order node [op, F, p], F's rows are recorded on the concept's own inputs (32 visible + 32 hidden,
ASK1-PRETEST's case set 0) and F is looked up BY BEHAVIOR on those rows in
  pool      e.pools of the enumerator bidir uses (engine/exnihilo/search.py make_pools_count, read at _gen)
  rows      the same pools plus typed.row_pools(), as decompose-v1 uses them (engine/exnihilo/reasoning.py _decompose)
and then offered, as an isolated task (p's values -> [op, F, p]'s values), to each component that builds bodies, each with a
whole 10 s of work: deduce (+ witness_deduce), body induction (SM2, which runs I1 first), const1, decompose-v1's body
streams; compose1's and NEURO-C2's fixed row bodies are compared by behavior. Each component gets all 64 cases and
its body counts as built if it is right on all of them (the pool lookup's standard; with fewer cases a constant can stay
undetermined, which is a data question, not a form question). This is generous: REI never sees p's values split out.
levels: virtual seconds at which the bidir and the decompose-v1 enumerator complete each level, given a whole 10 s.
"""
import contextlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments' / 'ASK1-PRETEST')]
X = ['input']
SECONDS = 10.0


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def _K(n):
    return [f'd_k{n}', X]


_AB = ['flatten', X]
CONTROL = {'ctl:pool': ['h_map', ['add', X, _K(1)], X],                                   # in the pool, level 2
           'ctl:const': ['h_filter', ['d_gt', X, ['d_mul', _K(6), _K(7)]], X],            # constant outside the pool; const1
           'ctl:row': ['e_mapi', ['add', ['d_head', X], ['d_last', X]], X],               # in the row pools
           'ctl:zip': ['e_mapi', ['sum', ['d_tail', _AB]], ['zip', X, ['reverse', X]]],   # compose1's fixed row body
           'ctl:none': ['h_map', ['d_mod', ['add', ['d_mul', X, X], ['d_mul', _K(7), ['d_mul', _K(7), _K(9)]]],
                                  ['d_mul', _K(8), ['add', _K(9), _K(4)]]], X]}           # built by nothing


def controlled(p, x):
    from exnihilo import cosmos
    return cosmos.execute(p, x, {})


def constant_levels(top=1100, most=9):
    """Cheapest level of each constant from digits (level 1 each) with add, subtract, d_mul (1 + both arguments)."""
    best = {n: 1 for n in range(10)}; by = {1: list(range(10))}
    for lvl in range(2, most + 1):
        new = set()
        for a in range(1, lvl - 1):
            for u in by.get(a, ()):
                for w in by.get(lvl - 1 - a, ()):
                    new |= {v for v in (u + w, u - w, u * w) if abs(v) <= top and v not in best}
        by[lvl] = sorted(new); best.update((v, lvl) for v in new)
    return best


def hof_nodes(p, H):
    if isinstance(p, list) and p:
        if p[0] in H:
            yield p
            yield from hof_nodes(p[2], H)
        else:
            for c in p[1:]:
                yield from hof_nodes(c, H)


def main():
    mode, out = sys.argv[1], Path(sys.argv[2])
    import pretest as P
    from rei import solver, specgap, backend, sm_router
    from rei.solver import Rei, language
    import rei.work as W
    from exnihilo import cosmos, search, typed, pulsar, decompose, reasoning, folds, numeric, strict
    from exnihilo.cosmos import dump
    from rei import const1
    backend.apply_default()
    rei = Rei(); rei.mode = 'single-shot'
    if '--control' in sys.argv:                          # planted generic programs, no concept material
        wit = CONTROL; keys = list(CONTROL)
        fns = {k: (lambda x, _p=p: controlled(_p, x)) for k, p in CONTROL.items()}
    else:
        wit = json.loads(Path(opt('--witnesses')).read_text(encoding='utf-8'))['witnesses']
        keys = opt('--keys').split(','); fns = P.load_concepts(opt('--families'), keys)
    res = {}

    @contextlib.contextmanager
    def deco():                                          # reasoning._decompose's contexts
        with contextlib.ExitStack() as st:
            if 'e_scan0' not in cosmos.HIGHER: st.enter_context(folds.installed())
            if 'd_div' not in cosmos.OPS: st.enter_context(numeric.installed())
            st.enter_context(reasoning._ctx(rei.g.state['substrate'])); st.enter_context(typed.installed())
            st.enter_context(strict.installed('strict-v1')); typed.S2_VERSION[0] = 'v2'
            yield

    def ex(p, x):
        try:
            return dump(cosmos.execute(p, x, {}))
        except Exception:  # noqa: BLE001
            return None

    const_lvl = constant_levels()

    def level(p, H, body_lvl):
        """search._gen's cost rule: input 0; [op, args..] 1 + sum; [op, F, p] 1 + level(F) + level(p). A constant counts at
        its cheapest digit-built form, whatever form the program's author wrote."""
        if p == X:
            return 0
        v = const1.constant_value(p)
        if v is not None:
            return const_lvl[v]
        if p[0] in H:
            return 1 + body_lvl.get(dump(p[1]), level(p[1], H, body_lvl)) + level(p[2], H, body_lvl)
        return 1 + sum(level(c, H, body_lvl) for c in p[1:])

    with language():
        for key in keys:
            fam = key.split(':')[0]
            with solver.ab_ctx():
                vis, hid = P.case_set(fns[key], key, 0, P.io_profile(opt('--io'), fam))
            task = {'cases': vis}; p = wit[key]; r = res[key] = {}
            r['routed_state_machine'] = bool(sm_router.route(task, None)['route'])
            with contextlib.ExitStack() as st:
                st.enter_context(specgap_profile(rei, task)); m = W.Meter()
                if mode == 'levels':
                    xs = [c['input'] for c in vis[:8]]
                    for name, ctx, cls in (('bidir', solver.ab_ctx, search.Enumerator), ('decompose', deco, typed.TypedEnumerator)):
                        with ctx():
                            e = cls({'t': {'train': xs, 'probe': xs}})
                            e.run(0.0)
                            if name == 'decompose':
                                e.pools = {**e.pools, **typed.row_pools()}; e.run(0.0); e.arm({'cases': vis[:8]})
                            m = W.Meter(); done = {}
                            m.limit = int(SECONDS * W.SCALE)
                            try:
                                with W.work_mode(m):
                                    for L in range(1, 9):
                                        if e.run(1e9, max_level=L, start=L) < L: break
                                        done[L] = round(m.seconds(), 3)
                            except W.WorkExhausted:
                                pass
                            r[name] = done
                    print(key, r, flush=True); continue
                if opt('--cap'):                         # descriptive: larger pools than today's (default 1500)
                    pulsar.POOL['cap'] = int(opt('--cap'))
                with solver.ab_ctx():
                    H = dict(cosmos.HIGHER)
                    r['program_right'] = all(ex(p, c['input']) == dump(c['output']) for c in vis + hid)
                    e = search.Enumerator({'t': {'train': [c['input'] for c in vis], 'probe': []}}); e.run(0.0)
                    plain = e.pools
                    nodes = list(hof_nodes(p, H)); info = []
                    for op, F, arg in nodes:
                        rows, mids, outs = [], [], []
                        fn = cosmos.HIGHER[op][4]
                        for c in vis + hid:
                            v = cosmos.execute(arg, c['input'], {})
                            def rec(f, x, _fn=fn):
                                def g(a):
                                    rows.append(json.loads(dump(a))); return f(a)
                                return _fn(g, x)
                            cosmos.HIGHER[op] = (*cosmos.HIGHER[op][:4], rec)
                            try: outs.append(cosmos.execute([op, F, X], v, {}))
                            finally: cosmos.HIGHER[op] = (*cosmos.HIGHER[op][:4], fn)
                            mids.append(v)
                        uniq = list({dump(a): a for a in rows}.values())
                        info.append((op, F, cosmos.HIGHER[op][:2], uniq, [ex(F, a) for a in uniq], mids, outs))
                    r['pool'] = [found(plain.get(sig, []), uniq, want, ex) for _, _, sig, uniq, want, _, _ in info]
                    r['built'] = [] if opt('--cap') else [components(rei, i, len(vis + hid), ex, W, m, decompose, cosmos) for i in info]
                with deco():
                    e = typed.TypedEnumerator({'t': {'train': [c['input'] for c in vis], 'probe': []}}); e.run(0.0)
                    rp = {**e.pools, **typed.row_pools()}
                    r['rows'] = [found(rp.get(sig, []), uniq, want, ex) for _, _, sig, uniq, want, _, _ in info]
                r['pool_mode'] = dict(pulsar.POOL)
                r['pool_sizes'] = {'number': sum(len(v) for k, v in plain.items() if k[0] == 'number'),
                                   'list': sum(len(v) for k, v in plain.items() if k[0] != 'number'),
                                   'row_pools': sum(len(v) for v in rp.values())}
                best = {}
                for (op, F, *_), a, b in zip(info, r['pool'], r['rows']):
                    ls = [v for v in (a, b) if v is not None]
                    if ls: best[dump(F)] = min(ls)
                r['level'] = level(p, H, best); r['level_exact_for_her'] = len(best) == len({dump(i[1]) for i in info})
                r['body_ops'] = [level(i[1], H, {}) for i in info]
                r['body_reads'] = ['row' if i[2][0] == 'list' else 'element' for i in info]
            print(key, json.dumps(r), flush=True)
    out.write_bytes((json.dumps(res, indent=1) + '\n').encode())


@contextlib.contextmanager
def specgap_profile(rei, task):
    """The solve context, as rei/specgap.py _enter, without ab_ctx (entered per stage)."""
    from rei import defaults
    with defaults.teach_ctx(rei, task), defaults.solve_ctx(rei, task), rei._named():
        yield


def found(items, uniq, want, ex):
    """Level of the cheapest pool body with F's behavior on every recorded row, else None."""
    ls = [lvl for q, lvl in items if all(ex(q, a) == w for a, w in zip(uniq, want))]
    return min(ls) if ls else None


def components(rei, info, nv, ex, W, meter, decompose, cosmos):
    from rei import const1, compose1, deduce as D, neuro_c2
    from exnihilo.cosmos import dump
    op, F, sig, uniq, want, mids, outs = info
    cases = [{'input': a, 'output': b} for a, b in zip(mids, outs)]
    vm, vo = mids[:nv], outs[:nv]

    def right(q):
        with const1.literals_installed(const1.literals_in(q)):
            return all(ex(q, c['input']) == dump(c['output']) for c in cases)

    def deduce():
        return any([right(q) for q in D.candidates_for(vm, vo, D.time.perf_counter() + SECONDS)])

    def induce():
        return any([right(q) for q in D.INDUCE.cores(vm, vo, D.time.perf_counter() + SECONDS, 0)])

    def const():
        t = {'cases': cases[:nv]}
        fit = [q for *_, q in const1.hypotheses(t, X, vm, const1.domain(t), {'derivations': 0, 'hypotheses': 0})
               if const1.fits(q, t['cases'])]
        return any(right(q) for q in fit)

    def deco():
        class E: levels = {}
        q, _ = decompose.synthesize({'cases': cases[:nv]}, E, decompose.time.perf_counter() + SECONDS)
        return q is not None and right(q)

    def fixed():
        bs = [compose1.ADD, compose1.MUL, compose1.RSUB, compose1.MAXB, compose1.MINB, *compose1.NONINV]
        rb = [neuro_c2._rowbody(b) for b in bs]
        extra = [q[1] for n, (_, f, _) in neuro_c2.OPERATORS.items() if n.startswith('zip_') for q in [f([X, X])]]
        return op == 'e_mapi' and any(all(ex(q, a) == w for a, w in zip(uniq, want)) for q in rb + extra)
    out = {}
    for name, fn in (('deduce', deduce), ('induction', induce), ('const', const), ('decompose', deco), ('compose_nc2', fixed)):
        k0 = set(cosmos.OPS)
        try:
            with W.work_mode(W.Meter()):
                out[name] = bool(fn())
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError) as e:
            out[name] = False; out.setdefault('errors', {})[name] = type(e).__name__
        for n in set(cosmos.OPS) - k0:                   # const1's lazily installed literals
            cosmos.OPS.pop(n)
        const1._K_ADDED.clear()
    return out


if __name__ == '__main__':
    main()
