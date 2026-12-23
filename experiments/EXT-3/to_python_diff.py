"""Differential test of rei/to_python.py against the kernel (EXT-3, 2026-12-20).

For each profile ('own', 'reibest') it compiles programs and compares, on many inputs, the compiled function with
`cosmos.execute(program, x, {})` run in that profile's real operator context (the same contexts REI checks its programs
in: solver._ok_own and reasoning.fits), with named library entries installed exactly as Rei._named installs them.

Program sources:
  random    a typed random generator over the profile's whole operator table (every operator, every higher-order
            operator with random bodies), plus a share of deliberately ill-typed / malformed / oversized programs
  enum      programs from REI's own forward enumerator (search.Enumerator) run briefly on random integer-list tasks
  library   random named library entries (list -> list), and programs that call them (entries may call entries)
Inputs: random integer lists (empty, short, long up to 300 items, values near the 1e12 bound), nested lists, floats,
bools, strings, records, null, numbers.

Outcome of one run: ('ok', json dump, repr) or ('err', exception class name, message). A MISMATCH is any difference in
the first two fields (value, or error vs value, or error class); message differences are counted separately.
Usage: python experiments/EXT-3/to_python_diff.py [--programs N] [--inputs K] [--seed S] [--out FILE]
Single process (keeps local load light).
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from rei import engine  # noqa: E402,F401
from rei import to_python as TP  # noqa: E402
from exnihilo import cosmos, reasoning, search  # noqa: E402
from exnihilo.cosmos import dump, execute, IDENT  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
from rei.solver import language, ab_ctx  # noqa: E402

KINDS_OUT = ('number', 'list', 'bool', 'text', 'record')
LITS = ['c_0', 'c_1', 'c_7', 'c_10', 'c_99', 'c_n1', 'c_n12', 'c_123']   # rei/const1.py literal names


class Literals:
    """Install literal operators exactly as rei/const1.py's literals_installed (spec ((), 'number', lambda: n))."""
    def __enter__(self):
        from rei.to_python import lit_value
        self.added = []
        for n in LITS:
            if n not in cosmos.OPS:
                cosmos.OPS[n] = ((), 'number', (lambda v: lambda: v)(lit_value(n))); self.added.append(n)

    def __exit__(self, *a):
        for n in self.added:
            cosmos.OPS.pop(n, None)


# ---- random programs ---------------------------------------------------------------------------------------------------
def gen(rng, want, inkind, depth, prof, lib_names, p_leaf=0.35):
    """A random program of output kind `want` over an input of kind `inkind` (mostly well-typed)."""
    ops, higher = prof['ops'], prof['higher']
    if depth < -2:
        return ['input']          # depth floor (may be ill-typed: exercises infer's errors)
    leaf_ok = want in (inkind, '*')
    if depth <= 0 or (leaf_ok and rng.random() < p_leaf):
        if prof.get('literals') and want in ('number', '*') and rng.random() < 0.5:
            return [rng.choice(LITS)]
        if leaf_ok:
            return ['input']
        if want in ('number', '*'):
            return [f'd_k{rng.randrange(10)}', ['input']]
    cands = [(o, 'op') for o, (ins, out) in ops.items() if out == want or want == '*']
    cands += [(n, 'lib') for n in lib_names if want in ('list', '*')]
    cands += [(o, 'ho') for o, s in higher.items() if s[3] == want or want == '*']
    if not cands:
        return ['input']
    o, typ = rng.choice(cands)
    if typ == 'lib':
        return [o, gen(rng, 'list', inkind, depth - 1, prof, lib_names)]
    if typ == 'ho':
        fin, fout, args, _ = higher[o]
        body = gen(rng, fout, fin, min(depth - 1, 3), prof, lib_names)
        return [o, body] + [gen(rng, a, inkind, depth - 1, prof, lib_names) for a in args]
    ins, _ = ops[o]
    return [o] + [gen(rng, a if a != '*' else rng.choice(('list', 'number')), inkind, depth - 1, prof, lib_names) for a in ins]


def mutate(rng, p, prof):
    """Ill-typed / malformed variants (exercise every static error path)."""
    r = rng.random()
    names = list(prof['ops']) + list(prof['higher'])
    if r < 0.25:
        return [rng.choice(names)] + [p] * rng.randint(0, 3)              # wrong arity / types
    if r < 0.4:
        return ['no_such_op', p]
    if r < 0.5:
        q = p
        for _ in range(rng.randint(8, 14)):
            q = ['reverse', q]                                             # too deep
        return q
    if r < 0.6:
        return ['input', p]
    if r < 0.7:
        return ['concat', p, p, p, p]                                      # arity > 4
    if r < 0.8:
        q = ['input']
        for _ in range(30):
            q = ['concat', q, ['input']]
        return q
    return [rng.choice(list(prof['higher'])), ['input'], p]


# ---- random inputs -----------------------------------------------------------------------------------------------------
def rand_input(rng):
    r = rng.random()
    if r < 0.55:
        n = rng.choice([0, 1, 2, 3, 4, 5, 6, 8, 10, 12])
        hi = rng.choice([3, 9, 20, 100])
        return [rng.randint(-hi, hi) for _ in range(n)]
    if r < 0.65:
        return [rng.choice([10 ** 12, -10 ** 12, 10 ** 11, 5 * 10 ** 11, -6 * 10 ** 11, 999999999, 10 ** 9, 10 ** 6, 7])
                for _ in range(rng.randint(1, 5))]
    if r < 0.66:
        long = [255, 256, 257, 300] if cosmos.MAX_ITEMS == 256 else [300, 4097, cosmos.MAX_ITEMS, cosmos.MAX_ITEMS + 1]
        return [rng.randint(0, 9) for _ in range(rng.choice(long))]   # around the item limit in force
    if r < 0.72:
        return [[rng.randint(-3, 9) for _ in range(rng.randint(0, 3))] for _ in range(rng.randint(0, 5))]
    if r < 0.76:
        return [rng.choice([0.5, -2.25, 3.0, 1e12, 1e-3]) for _ in range(rng.randint(0, 5))]
    if r < 0.79:
        return [rng.choice([True, False, 1, 0]) for _ in range(rng.randint(0, 5))]
    if r < 0.82:
        return [rng.choice(['a', 'bb', 'C d']) for _ in range(rng.randint(0, 4))]
    if r < 0.86:
        return rng.choice([0, 5, -3, 2.5, 10 ** 12, 10 ** 13])
    if r < 0.89:
        return rng.choice(['', 'Ab c\nd', 'x' * 9000])
    if r < 0.92:
        return rng.choice([{'a': [1, 2], 'b': [3, 4]}, {'k': 1}, {}, {'a': [1], 'b': [2, 3]}])
    if r < 0.95:
        return rng.choice([True, False, None])
    return [rng.randint(-5, 5), [rng.randint(0, 3)], rng.randint(0, 3)]


def outcome(fn, x):
    try:
        v = fn(x)
        return ('ok', dump(v), repr(v))
    except Exception as e:  # noqa: BLE001  (we compare every exception, not only REI's ERR)
        return ('err', type(e).__name__, str(e))


class Named:
    """Install library entries as Rei._named does: list -> list operators that run a nested execute."""
    def __init__(self, lib):
        self.lib = lib

    def __enter__(self):
        self.added = []
        for n, e in self.lib.items():
            if n not in cosmos.OPS:
                cosmos.OPS[n] = (('list',), 'list', lambda x, e=e: execute(e, x, {})); self.added.append(n)

    def __exit__(self, *a):
        for n in self.added:
            cosmos.OPS.pop(n, None)


def kernel_ctx(profile, g):
    import contextlib
    st = contextlib.ExitStack()
    if profile == 'reibest':
        st.enter_context(reasoning._context('decompose-v1', g))
    else:
        st.enter_context(ab_ctx())
        if profile == 'own+typed':
            from exnihilo import typed
            st.enter_context(typed.installed())
        if profile == 'own+lit':
            st.enter_context(Literals())
    return st


FUEL_BODIES = {'number': [['input'], ['add', ['input'], ['input']], ['d_mul', ['input'], ['d_k3', ['input']]],
                          ['d_ifn', ['d_gt', ['input'], ['d_k0', ['input']]], ['input'], ['abs', ['input']]]],
               'list': [['d_head', ['input']], ['add', ['d_head', ['input']], ['d_last', ['input']]]],
               'bool': [['d_even', ['input']], ['d_gt', ['input'], ['d_k2', ['input']]]]}


def fuel_programs(profile):
    """Programs whose fuel use grows with the input length; each is tested at the exact boundary (found with the kernel)."""
    out = []
    for b in FUEL_BODIES['number']:
        out += [['h_map', b, ['input']], ['reverse', ['h_map', b, ['input']]], ['sum', ['h_map', b, ['input']]]]
    for b in FUEL_BODIES['bool']:
        out += [['h_filter', b, ['input']], ['length', ['h_filter', b, ['input']]]]
    for b in FUEL_BODIES['list']:
        out += [['e_mapw', b, ['input']], ['e_mapi', ['subtract', ['d_last', ['input']], ['d_head', ['input']]], ['input']]]
    if profile == 'reibest':
        out += [['e_scan0', ['add', ['d_head', ['input']], ['d_last', ['input']]], ['input']],
                ['e_fold0', ['d_max', ['input']], ['input']]]
    return out


def boundary(p, profile, g, lo=0, hi=None):
    """Largest n such that the kernel runs p on [1] * n without exhausting fuel (None if none or all do)."""
    def ok(n):
        try:
            with kernel_ctx(profile, g):
                execute(p, [1] * n, {})
            return True
        except ValueError as e:
            if str(e) != 'expanded fuel':
                return True
            return False
    if hi is None: hi = 256 if cosmos.FUEL == 256 else cosmos.MAX_ITEMS   # legacy-256: as before
    if not ok(lo) or ok(hi):
        return None
    while hi - lo > 1:
        m = (lo + hi) // 2
        lo, hi = (m, hi) if ok(m) else (lo, m)
    return lo


def enum_programs(rng, profile, g, n_tasks=4, seconds=0.4):
    out = []
    for _ in range(n_tasks):
        xs = [[rng.randint(-9, 9) for _ in range(rng.randint(1, 7))] for _ in range(4)]
        with kernel_ctx(profile, g):
            e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.run(seconds)
            out += [t['program'] for t in e.trials]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--programs', type=int, default=3000)
    ap.add_argument('--inputs', type=int, default=12)
    ap.add_argument('--seed', type=int, default=20261220)
    ap.add_argument('--enum-tasks', type=int, default=4)
    ap.add_argument('--out', default=None)
    ap.add_argument('--profiles', default='own,reibest,own+typed,own+lit')
    ap.add_argument('--limits', default=None, help='rei/limits.py profile (default: the one in force, REI\'s default)')
    a = ap.parse_args(argv)
    from rei import limits
    if a.limits: limits.apply(a.limits)
    rng = random.Random(a.seed)
    g = Lineage(str(engine.LINEAGE)).fork()
    report = {'limits': limits.active(), 'seed': a.seed, 'programs_per_profile': a.programs, 'inputs_per_program': a.inputs, 'profiles': {}}
    t0 = time.time()
    report['table_differences'] = TP.check_tables()      # enters language() itself
    with language():
        for profile in a.profiles.split(','):
            prof = TP.PROFILES[profile]
            # the LANG-STR layer is not installed here (tests/test_lang_str.py covers it with the layer installed)
            prof = {**prof, 'ops': {k: v for k, v in prof['ops'].items() if k not in TP.LAYER_STR},
                    'higher': {k: v for k, v in prof['higher'].items() if k not in TP.LAYER_STR}}
            # a random library: 6 entries, later ones may call earlier ones
            lib = {}
            for i in range(6):
                body = gen(rng, 'list', 'list', 3, prof, list(lib))
                lib[f'd_lt{profile[:2]}{i:02d}'] = body
            progs = []
            for i in range(a.programs):
                use_lib = rng.random() < 0.25
                p = gen(rng, rng.choice(KINDS_OUT), 'list', rng.choice([2, 3, 4, 5]), prof, list(lib) if use_lib else [])
                if rng.random() < 0.12:
                    p = mutate(rng, p, prof)
                progs.append(('random', p))
            progs += [('enum', p) for p in enum_programs(rng, profile, g, a.enum_tasks)]
            fuel_inputs = {}
            for p in fuel_programs(profile):
                n = boundary(p, profile, g)
                if n is not None:
                    progs.append(('fuel', p))
                    fuel_inputs[dump(p)] = [[rng.randint(1, 5) for _ in range(m)] for m in (n - 1, n, n + 1, n + 2)]
            stats = {'programs': 0, 'runs': 0, 'mismatch': 0, 'message_diff': 0, 'kernel_ok': 0, 'kernel_err': 0,
                     'compile_errors': 0, 'by_source': {}, 'ops_covered': set(), 'examples': [], 'err_classes': {}}
            with Named(lib):
                for src, p in progs:
                    stats['programs'] += 1
                    bs = stats['by_source'].setdefault(src, {'programs': 0, 'mismatch': 0})
                    bs['programs'] += 1
                    try:
                        code = TP.compile_program(p, profile, lib)
                        fn = TP.load(code)
                    except TP.CompileError as e:
                        stats['compile_errors'] += 1; stats['examples'].append(('compile', p, str(e))); continue
                    stats['ops_covered'] |= {o for o in TP._calls(p)}
                    xs = fuel_inputs[dump(p)] if src == 'fuel' else [rand_input(rng) for _ in range(a.inputs)]
                    for x in xs:
                        with kernel_ctx(profile, g):
                            ko = outcome(lambda v: execute(p, v, {}), x)
                        co = outcome(fn, x)
                        stats['runs'] += 1
                        stats['kernel_ok' if ko[0] == 'ok' else 'kernel_err'] += 1
                        if ko[0] == 'err':
                            stats['err_classes'][ko[1]] = stats['err_classes'].get(ko[1], 0) + 1
                        if ko[:2] != co[:2] or (ko[0] == 'ok' and ko[2] != co[2]):
                            stats['mismatch'] += 1; bs['mismatch'] += 1
                            if len(stats['examples']) < 20:
                                stats['examples'].append({'program': p, 'input': x, 'kernel': ko, 'compiled': co})
                        elif ko[0] == 'err' and ko[2] != co[2]:
                            stats['message_diff'] += 1
            stats['ops_covered'] = sorted(stats['ops_covered'])
            allops = set(prof['ops']) | set(prof['higher'])
            stats['ops_not_covered'] = sorted(allops - set(stats['ops_covered']))
            report['profiles'][profile] = stats
            print(profile, {k: v for k, v in stats.items() if k not in ('examples', 'ops_covered')}, flush=True)
    report['seconds'] = round(time.time() - t0, 1)
    if a.out:
        Path(a.out).write_text(json.dumps(report, indent=1, default=str))
    bad = sum(s['mismatch'] for s in report['profiles'].values()) + len(report['table_differences'])
    print('TOTAL mismatches', bad, 'seconds', report['seconds'])
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
