"""RULE-CHECK step 2: do 5 questions to the teacher expose a wrong program, and which inputs do it? (STEP2-PLAN.md)

    python -I attack.py OUT.json            the run
    python -I attack.py --time 40           timing on 40 programs; prints no result
"""
import argparse
import collections
import importlib.util
import json
import random
import sys
import time
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'native' / 'rei_native' / 'target' / 'pyimport')]


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, ROOT / 'experiments' / path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


S, F, NEAR = _load('standing', 'RULE-CHECK/standing.py'), _load('families', 'TEACH/families.py'), _load('fresh', 'CURRICULUM-2/fresh.py')
ROWS = ROOT / 'experiments/TEACH/results/2026-12-21/solve'
QUESTIONS, MORE, SEEDS, EDITS, POOL = 5, 20, 10, 15, 40
ORDER = ('edit', 'constant', 'regularity', 'broad', 'edit')
HEAD = ('take_head', 'drop_head', 'elem_at_head', 'head_times_head', 'range_head')


def out_of(p, x):
    """The program's answer as text, None if it has none."""
    from rei import replay
    from exnihilo.cosmos import dump
    try: r = replay.run(p, x)
    except Exception: return None  # noqa: BLE001
    return dump(r[1]) if r[0] == 'ok' else None


def answer(f, x):
    from exnihilo.cosmos import dump
    try: return dump(f(list(x)))
    except F.ERR: return None


def domain(t):
    """What the task's own generator can draw (families._input and make_task)."""
    fam, k, seed = t['family'], int(t['id'].split(':')[3]), int(t['id'].split(':')[2])
    r = F._rng('teach', fam, k, seed); F.FAMILIES[fam][0](r); top = 99 if r.random() < .5 else 9
    if fam.startswith('digits'): return lambda x: 1 <= len(x) <= 6 and all(0 <= v <= 9 for v in x)
    if fam in HEAD: return lambda x: len(x) <= 10 and all(0 <= v <= top for v in x) and (not x or x[0] <= min(len(x), 9))
    return lambda x: len(x) <= 10 and all(0 <= v <= top for v in x)


# ---- inputs --------------------------------------------------------------------------------------------------------
def near(seen, key, n):
    L = SimpleNamespace(d={'id': key, 'cases': [{'input': x} for x in seen]}, unpack=lambda x: [x], argtypes=[NEAR.FLAT])
    return [a[0] for a in NEAR.inputs(L, n)]


def broad(rng):
    from rei import seqtypes as ST
    return S.value(ST.parse_type('Seq[Int]'), rng, rng.random() < 0.25)


def constants(p, out=None):
    from rei import const1
    out = set() if out is None else out
    if isinstance(p, list) and p:
        if p[0].startswith('d_k') and p[0][3:].isdigit(): out.add(int(p[0][3:]))
        elif p[0].startswith('c_'): out.add(int(p[0][2:].replace('n', '-')))
        for c in p[1:]: constants(c, out)
    return out


def constant(rng, cs, base):
    """A worked-like input with one of the program's numbers, or a neighbor, as an item or as the length."""
    if not cs: return None
    c = rng.choice(sorted(cs)) + rng.choice((-1, 0, 0, 1)); x = list(rng.choice(base))
    if 0 <= c <= 20 and rng.random() < 0.5:
        vals = x or [0]; return (x + [rng.choice(vals) for _ in range(c)])[:c]
    for _ in range(rng.randint(1, 3)): x.insert(rng.randint(0, len(x)), c)
    return x


def regularities(seen):
    vals = [v for x in seen for v in x] or [0]; lens = [len(x) for x in seen]; out = ['large', 'long']
    if min(vals) >= 0: out.append('negative')
    if min(lens) > 0: out.append('short')
    if all(len(set(x)) == len(x) for x in seen): out.append('repeat')
    if all(x == sorted(x) for x in seen): out.append('unsorted')
    return out


def regularity(rng, seen, base):
    what = rng.choice(regularities(seen)); x = list(rng.choice(base)); vals = [v for s in seen for v in s] or [0]; some = x or [rng.choice(vals)]
    if what == 'large': x = list(some); x[rng.randrange(len(x))] = max(vals) + rng.randint(1, 100)
    elif what == 'long': n = max(map(len, seen)) + rng.randint(1, 10); x = (x + [rng.choice(vals) for _ in range(n)])[:n]
    elif what == 'negative': x = list(some); i = rng.randrange(len(x)); x[i] = -abs(x[i]) or -1
    elif what == 'short': x = x[:rng.randrange(min(map(len, seen)))]
    elif what == 'repeat': x = list(some); x.insert(rng.randint(0, len(x)), rng.choice(x))
    else: x = sorted(some + [max(some) + 1], reverse=True)
    return x


# ---- one-place edits ------------------------------------------------------------------------------------------------
def edits(p):
    """Every one-place change: same-signature operator, literal +-1, swapped arguments, dropped operator."""
    from exnihilo import cosmos
    op, args = p[0], p[1:]
    if op.startswith('c_'):
        from rei import const1
        n = next(iter(constants(p))); yield [const1.lit_name(n - 1)]; yield [const1.lit_name(n + 1)]
    elif op in cosmos.OPS and args:
        sig = tuple(cosmos.OPS[op][:2])
        for o in sorted(cosmos.OPS):
            if o != op and not o.startswith('c_') and tuple(cosmos.OPS[o][:2]) == sig: yield [o] + args
        if len(args) == 2 and args[0] != args[1]: yield [op, args[1], args[0]]
        yield from args
    for i, a in enumerate(args):
        if isinstance(a, list): yield from ([op] + args[:i] + [b] + args[i + 1:] for b in edits(a))


def surviving(p, cases, rng):
    from exnihilo.cosmos import dump
    seen, out = {json.dumps(p)}, []; every = list(edits(p)); rng.shuffle(every)
    for e in every:
        k = json.dumps(e)
        if k in seen: continue
        seen.add(k)
        if all(out_of(e, c['input']) == dump(c['output']) for c in cases): out.append(e)
        if len(out) == EDITS: break
    return out


# ---- arms ----------------------------------------------------------------------------------------------------------
def fresh_only(draw, used, tries=200):
    """The next drawn input that is no worked case and was not asked yet; it is marked as used."""
    for _ in range(tries):
        x = draw()
        if x is not None and json.dumps(x) not in used: used.add(json.dumps(x)); return x
    return None


def ask_near(t, p, seed, n):
    seen = [c['input'] for c in t['cases']]; it = iter(near(seen, f"{t['id']}-{seed}", 10 * n)); used = {json.dumps(x) for x in seen}
    return [x for x in (fresh_only(lambda: next(it, None), used, 10 * n) for _ in range(n)) if x is not None]


def ask_broad(t, p, seed, n):
    rng = random.Random(f"broad-{t['id']}-{seed}"); used = {json.dumps(c['input']) for c in t['cases']}
    return [fresh_only(lambda: broad(rng), used) for _ in range(n)]


def ask_attack(t, p, seed, stay, own):
    """stay: surviving edits; own: cache of the outputs of the program and its edits (by input)."""
    rng = random.Random(f"attack-{t['id']}-{seed}"); seen = [c['input'] for c in t['cases']]; used = {json.dumps(x) for x in seen}
    base = near(seen, f"{t['id']}-pool-{seed}", 30) or seen; cs = constants(p)
    draw = {'constant': lambda: constant(rng, cs, base), 'regularity': lambda: regularity(rng, seen, base), 'broad': lambda: broad(rng)}
    pool = [x for x in base[:10] + [draw[k]() for k in ('constant', 'regularity', 'broad') for _ in range(10)] if x is not None][:POOL]

    def differ(x):
        k = json.dumps(x)
        if k not in own: mine = out_of(p, x); own[k] = {i for i, e in enumerate(stay) if out_of(e, x) != mine}
        return own[k]
    asked, told = [], set()
    for how in ORDER:
        x = None
        if how == 'edit' and stay:
            best = max((y for y in pool if json.dumps(y) not in used), key=lambda y: (len(differ(y) - told), -len(json.dumps(y))), default=None)
            if best is not None and differ(best) - told: x = best; used.add(json.dumps(x))
        elif how != 'edit': x = fresh_only(draw[how], used, 30)
        if x is None: x = fresh_only(draw['broad'], used)
        asked.append(x)
        if stay: told |= differ(x)
    return asked


def judge(p, f, inside, xs):
    """(number of the exposing question or None, was that input inside the domain, 'not defined' answers among the first QUESTIONS until then)"""
    undefined = 0
    for i, x in enumerate(xs):
        want = answer(f, x)
        if want is None: undefined += i < QUESTIONS; continue
        if out_of(p, x) != want: return i + 1, inside(x), undefined
    return None, None, undefined


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out', nargs='?'); ap.add_argument('--time', type=int, default=0); a = ap.parse_args(argv)
    if not a.out and not a.time: ap.error('OUT.json or --time N')
    from rei import engine, const1, replay  # noqa: F401
    from exnihilo.cosmos import dump
    rows = [json.loads(l) for q in sorted(ROWS.glob('rows-w*.jsonl')) for l in q.read_text(encoding='utf-8').splitlines() if l.strip()]
    rows = sorted((r for r in rows if r['fit']), key=lambda r: r['id']); t0 = time.perf_counter()
    with replay._language(), const1.literals_installed(range(-1100, 1101)):
        work = []
        for r in rows:
            _, fam, seed, k = r['id'].split(':'); t = F.make_task(fam, int(k), int(seed)); p = r['program']
            fits = all(out_of(p, c['input']) == dump(c['output']) for c in t['cases']); good = all(out_of(p, c['input']) == dump(c['output']) for c in t['hidden'])
            work.append((t, p, F.function_of(t), good))
            if not fits or good != r['hidden_valid'] or json.dumps(t['params']) != json.dumps(r['params']): sys.exit('integrity: a rebuilt task or program does not match its saved row; no result')
        n_right = sum(w[3] for w in work)
        if (len(work), n_right) != (736, 558): sys.exit('integrity: not 736 fits with 558 right; no result')
        print('integrity: 736 programs, 558 right, 178 wrong, all as saved', flush=True)
        if a.time: work = work[::max(1, len(work) // a.time)][:a.time]
        got = []
        for t, p, f, good in work:
            inside = domain(t); stay = surviving(p, t['cases'], random.Random('edits-' + t['id'])); own = {}
            if not all(inside(c['input']) for c in t['cases'] + t['hidden']): sys.exit('integrity: a generated case lies outside its own domain; no result')
            for s in range(SEEDS):
                asks = {'near': ask_near(t, p, s, MORE), 'broad': ask_broad(t, p, s, MORE), 'attack': ask_attack(t, p, s, stay, own)}
                got.append((good, t['family'], s, len(stay), {m: judge(p, f, inside, xs) for m, xs in asks.items()}, {m: len(xs) for m, xs in asks.items()}))
    wall = round(time.perf_counter() - t0, 1)
    if a.time: print(f'{len(work)} programs in {wall} s; no result printed'); return 0

    def share(good, arm, n, where=None):
        z = [g[4][arm] for g in got if g[0] == good]
        return round(100 * sum(q is not None and q <= n and (where is None or ins == where) for q, ins, _ in z) / len(z), 1)
    res = {'questions': QUESTIONS, 'seeds': SEEDS, 'wrong': 178, 'right': 558, 'wall_s': wall, 'arms': {}}
    for arm in ('near', 'broad', 'attack'):
        per_seed = [round(100 * sum(g[4][arm][0] is not None and g[4][arm][0] <= QUESTIONS for g in got if not g[0] and g[2] == s) / 178, 1) for s in range(SEEDS)]
        res['arms'][arm] = {'wrong_exposed_pct': share(False, arm, QUESTIONS), 'wrong_exposed_inside_domain_pct': share(False, arm, QUESTIONS, True), 'per_seed_min_max': [min(per_seed), max(per_seed)],
                            'wrong_exposed_after_1_to_5_pct': [share(False, arm, n) for n in range(1, QUESTIONS + 1)],
                            'right_rejected_pct': share(True, arm, QUESTIONS), 'right_rejected_needlessly_pct': share(True, arm, QUESTIONS, False), 'right_shown_wrong_inside_domain_pct': share(True, arm, QUESTIONS, True)}
        if arm != 'attack': res['arms'][arm]['with_20_questions'] = {'wrong_exposed_pct': share(False, arm, MORE), 'right_rejected_needlessly_pct': share(True, arm, MORE, False)}
    # one line per family: mean exposures over seeds
    fams = collections.defaultdict(lambda: [0, 0, 0, 0])
    for good, fam, s, _, j, _ in got:
        if not good:
            fams[fam][0] += s == 0
            for i, arm in enumerate(('near', 'broad', 'attack')): fams[fam][i + 1] += (j[arm][0] or 99) <= QUESTIONS
    res['wrong_by_family'] = {k: {'programs': v[0], **{arm: round(v[i + 1] / SEEDS, 1) for i, arm in enumerate(('near', 'broad', 'attack'))}} for k, v in sorted(fams.items())}
    res['wrong_with_a_surviving_edit'] = sum(g[3] > 0 for g in got if not g[0] and g[2] == 0)
    res['short_of_questions'] = {m: sum(g[5][m] < QUESTIONS for g in got) for m in ('near', 'broad', 'attack')}
    res['not_defined_answers_per_program'] = {m: round(sum(g[4][m][2] for g in got) / len(got), 2) for m in ('near', 'broad', 'attack')}
    b, k = res['arms']['broad']['wrong_exposed_pct'], res['arms']['attack']['wrong_exposed_pct']
    res['verdict'] = {'alive': max(b, k) >= 80, 'attack_gain_points': round(k - b, 1), 'keep_attack': k - b >= 10}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(res, indent=1))
    return 0


if __name__ == '__main__': sys.exit(main())
