"""lang-str operators: rei_native (seqops.rs) = rei/seqops.py, operator by operator.

    python -I native/harness/seqops_equiv.py [--limits legacy-256|seq-8192] [--n 20000] [--seed 0] [--full-unicode]

Outcome of one call: ('ok', repr of the value after the kernel's bound check) or ('err', class, message); the Python side
is cosmos.bounded(fn(*args)) (the evaluator bounds every result), the native side rei_native.seqop then the same bound.
Material: every code point for the character operators (--full-unicode; else a 60,000-point sample incl. all of the
BMP's first 0x3000), random sequences up to 8,192 items (ints, floats, bools, nested lists, records, text), separators,
rows, strings of code points with ASCII / Unicode spaces and digits, signs and underscores for d_parse, numbers for d_fmt.
"""
import random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'native' / 'rei_native' / 'target' / 'pyimport')]
from rei import engine  # noqa: E402,F401
from rei import limits  # noqa: E402
limits.from_argv(sys.argv)
from rei import seqops as S  # noqa: E402
from exnihilo import cosmos  # noqa: E402
import rei_native  # noqa: E402

CHAR_OPS = ('d_cdigit', 'd_calpha', 'd_cupper', 'd_clower', 'd_cspace', 'd_cup', 'd_clow', 'd_cswap')
SPACES = [32, 9, 10, 11, 12, 13, 0x1c, 0x1d, 0x1e, 0x1f, 0x85, 0xa0, 0x1680, 0x2000, 0x2007, 0x200b, 0x2028, 0x3000, 0x180e]
DIGITS = list(range(48, 58)) + [0x660, 0x669, 0x6f5, 0x966, 0xff10, 0xff19, 0x1d7ce, 0x1d7ff, 0xb2, 0xb9, 0x2460, 0xbc, 0x1369]


def py(name, args):
    try: return ('ok', repr(cosmos.bounded(S.ALL[name][2](*args))))
    except (ValueError, TypeError, KeyError, OverflowError) as e: return ('err', type(e).__name__, str(e))


def nat(name, args):
    try: return ('ok', repr(cosmos.bounded(rei_native.seqop(name, list(args)))))
    except (ValueError, TypeError, KeyError, OverflowError) as e: return ('err', type(e).__name__, str(e))


def rand_val(rng, depth=0):
    r = rng.random()
    if r < 0.45: return rng.randint(-5, 5)
    if r < 0.55: return rng.choice([True, False])
    if r < 0.65: return rng.choice([0.0, -0.0, 1.0, 2.5, -3.0, 1e12])
    if r < 0.72: return rng.choice(['a', '', 'B c'])
    if r < 0.75: return None
    if r < 0.88 and depth < 2: return [rand_val(rng, depth + 1) for _ in range(rng.randint(0, 3))]
    if depth < 2: return {k: rand_val(rng, depth + 1) for k in rng.sample(['a', 'b', 'c'], rng.randint(0, 2))}
    return 1


def rand_seq(rng, long=False):
    n = rng.choice([0, 1, 2, 5, 12, 40]) if not long else rng.choice([300, 4096, 8191, 8192])
    pool = [rand_val(rng) for _ in range(rng.randint(1, 6))]          # repeats, so runs / matches occur
    return [rng.choice(pool) for _ in range(n)]


def rand_codes(rng, long=False):
    n = rng.choice([0, 1, 3, 10, 41]) if not long else rng.choice([1000, 8192])
    alph = [rng.choice([97, 65, 0xe9, 0x3b1, 0x4e2d, 0x1f600, 0xd800, 0x10ffff]) for _ in range(3)] + SPACES[:6] + [rng.choice(SPACES)]
    return [rng.choice(alph) for _ in range(n)]


def parse_input(rng):
    parts = []
    for _ in range(rng.randint(0, 6)):
        r = rng.random()
        if r < 0.45: parts += [rng.choice(DIGITS) for _ in range(rng.randint(1, 8))]
        elif r < 0.6: parts.append(rng.choice(SPACES))
        elif r < 0.7: parts.append(rng.choice([43, 45]))
        elif r < 0.8: parts.append(95)
        elif r < 0.9: parts.append(rng.choice([97, 0x660, 0x1d7ce, 46, 0, 127]))
        else: parts += [48] * rng.randint(1, 30)
    return parts


def main():
    a = sys.argv[1:]
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    n, rng = int(opt('--n', 20000)), random.Random(int(opt('--seed', 0)))
    bad, runs = [], 0

    def check(name, args):
        nonlocal runs
        runs += 1
        p, q = py(name, args), nat(name, args)
        if p != q and len(bad) < 30: bad.append((name, repr(args)[:200], p, q))
        return p == q
    cps = range(0x110000) if '--full-unicode' in a else sorted(set(range(0x3000)) | set(rng.sample(range(0x110000), 60000)))
    for op in CHAR_OPS:
        for c in cps: check(op, (c,))
        for v in (-1, 0x110000, True, 2.0, None, [65], 'a'): check(op, (v,))
    for _ in range(n):
        long = rng.random() < 0.05
        xs, v = rand_seq(rng, long), rand_val(rng)
        if xs and rng.random() < 0.6: v = rng.choice(xs)
        for op in ('d_member', 'd_count', 'd_remove'): check(op, (xs, v))
        check('d_runs', (xs,))
        sep = rng.choice([[], xs[:1], xs[1:3], [rand_val(rng)], [rand_val(rng), rand_val(rng)]]) if xs else [rand_val(rng)]
        check('d_split', (xs, sep))
        rows = [rand_seq(rng, long and rng.random() < 0.3) for _ in range(rng.randint(0, 4))]
        check('d_join', (rows, sep)); check('d_join', (rows + [3], sep)); check('d_join', (rows, 5))
        for op in ('d_rhead', 'd_rlast'): check(op, (rows,)); check(op, (xs,))
        cs = rand_codes(rng, long)
        check('d_words', (cs,)); check('d_parse', (cs,)); check('d_parse', (parse_input(rng),))
        check('d_fmt', (rng.choice([rng.randint(-10 ** 12, 10 ** 12), rng.uniform(-1e6, 1e6), rng.choice([0.0, -0.0, 1e16, 1e-5, 123456789.125, 5e-324, 1.5e300, True, 'x', None, [1]])]),))
        check('d_ksp', (rand_val(rng),))
        check('d_member', (rand_val(rng), 1)); check('d_words', (xs,)); check('d_words', ([65, -1],))
    for b in bad[:12]: print('MISMATCH', b)
    print(f'limits {limits.active()}: TOTAL calls {runs}, mismatching {len(bad)}{"+" if len(bad) == 30 else ""}; unicode {rei_native.unicode_version()}')


if __name__ == '__main__':
    main()
