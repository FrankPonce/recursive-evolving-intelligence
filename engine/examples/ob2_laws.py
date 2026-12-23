"""OB2-0 — computational laws that prevent execution (OUROBOROS route 2; 2026-12-02; dev, CA2 families).

OB1 (learned guidance over executed candidates) is closed negative. OB2 asks whether Cosmos can discover LAWS about
Genesis's computation (semantic equivalences) that let Genesis skip a candidate BEFORE executing it, and whether that
helps at equal compute.

Method is a reproduction of Ruler's rewrite inference (Nandi et al., OOPSLA 2021): enumerate small terms over a
variable, fingerprint them on probe inputs (characteristic vectors = our observational equivalence), propose
equivalences inside each fingerprint class, validate. Not a novel mechanism.

  Laws: unary chains over list->list / list->number operators, LHS [f, [g, X]] or [f, [g, [h, X]]], RHS a strictly
  smaller term over X (possibly X itself), X of kind list.
  Validation (separated, Astra):
    empirical   holds on 300 random lists like the task inputs (length 3-9, values 0-99)
    certified   ALSO holds exhaustively on small flat, pair and nested lists (bounded domain stated in the result;
                NOT a universal proof). Validation covers every list SHAPE the enumerator produces, not just task inputs.
  Deployment: in the enumerator, a candidate whose root matches a law's LHS is skipped before execution (the smaller
  equivalent term is generated anyway). Soundness check: skipped candidates are re-executed offline and counted if
  their behaviour was NEW (a false skip = an unsound law on that task).

Measurements
  1. Headroom: share of executed candidates that observational equivalence discards as duplicates (plain search).
  2. Coverage: share of those duplicates a law set catches before execution, and false skips.
  3. Live, fresh families (seeds 24-33, 10 x 24 tasks), 10 s: plain x2, human laws (a hand-written list),
     Cosmos-mined certified laws, Cosmos-mined empirical laws, random skip at Cosmos's skip rate (control).
Costs: mining CPU, validation CPU, per-candidate law-matching time.

  python examples/ob2_laws.py run OUT.json [--seconds 10] [--workers 18] [--mine-size 3]
"""
import itertools
import json
import random
import sys
import time
import zlib
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import dump, execute, infer  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
from seed_eval import ERR  # noqa: E402
import ca2_diag  # noqa: E402
import ob1_diag as O  # noqa: E402
import ob1_engine as G  # noqa: E402

X = ['input']
HUMAN = [  # hand-written laws a synthesis engineer would add (human-provided arm)
    (['sort', ['sort', X]], ['sort', X]), (['reverse', ['reverse', X]], X), (['unique', ['unique', X]], ['unique', X]),
    (['sum', ['reverse', X]], ['sum', X]), (['sum', ['sort', X]], ['sum', X]), (['length', ['reverse', X]], ['length', X]),
    (['length', ['sort', X]], ['length', X]), (['sort', ['reverse', X]], ['sort', X]), (['d_max', ['sort', X]], ['d_max', X]),
    (['d_min', ['sort', X]], ['d_min', X]), (['d_max', ['reverse', X]], ['d_max', X]), (['d_min', ['reverse', X]], ['d_min', X]),
    (['unique', ['sort', X]], ['sort', ['unique', X]]),
]


def size(t): return 1 + sum(size(c) for c in t[1:] if isinstance(c, list)) if t != X else 0


def unary_ops():
    return sorted(op for op, (ins, o, _) in cosmos.OPS.items() if len(ins) == 1 and ins[0] in ('list', '*'))


def terms(max_ops):
    """All unary chains over X of up to max_ops operators that type-check with X a list."""
    ops = unary_ops(); out = [X]; frontier = [X]
    for _ in range(max_ops):
        nxt = []
        for t in frontier:
            for op in ops:
                q = [op, t]
                try:
                    infer(q, 'list', {}); nxt.append(q)
                except ValueError: pass
        out += nxt; frontier = nxt
    return out


def cvec(t, inputs):
    """Behaviour on each input; an error is part of the behaviour (so two terms that both fail somewhere are NOT
    thereby equal)."""
    out = []
    for x in inputs:
        try: out.append(execute(t, x, {}))
        except ERR as e: out.append('!ERR:' + type(e).__name__)
    return dump(out)


def mine(max_ops, seed=0):
    """Ruler-style: fingerprint terms on probe inputs, propose LHS -> smallest RHS in each class, validate."""
    rng = random.Random(seed)
    def flat(): return [rng.randrange(100) for _ in range(rng.randint(0, 9))]
    def pairs(): return [[rng.randrange(100), rng.randrange(100)] for _ in range(rng.randint(0, 6))]
    def nested(): return [flat()[:rng.randint(0, 4)] for _ in range(rng.randint(0, 5))]
    gens = (flat, flat, pairs, nested)  # X ranges over every list shape the enumerator produces, not only task inputs
    probe = [g() for g in gens for _ in range(8)]
    T = terms(max_ops); classes = {}
    for t in T:
        c = cvec(t, probe)
        if c is not None: classes.setdefault(c, []).append(t)
    cands = []
    for ts in classes.values():
        if len(ts) < 2: continue
        if all(str(v).startswith('!ERR') for v in __import__('json').loads(cvec(ts[0], probe))): continue  # always-failing class: useless
        rep = min(ts, key=lambda t: (size(t), dump(t)))
        cands += [(t, rep) for t in ts if t is not rep and size(t) >= 2 and size(rep) < size(t)]
    emp_inputs = [g() for g in gens for _ in range(100)]
    small = [list(p) for n in range(0, 5) for p in itertools.product(range(4), repeat=n)]  # all flat lists len<=4 over {0..3}
    small += [[list(a) for a in pp] for n in range(0, 3) for pp in itertools.product(itertools.product(range(3), repeat=2), repeat=n)]  # all lists of <=2 pairs over {0,1,2}
    small += [[list(a) for a in pp] for n in range(0, 3) for pp in itertools.product([(), (0,), (1,), (0, 1), (2, 0, 1)], repeat=n)]  # nested, ragged
    emp, cert = [], []
    for l, r in cands:
        if cvec(l, emp_inputs) == cvec(r, emp_inputs):
            emp.append((l, r))
            if cvec(l, small) == cvec(r, small): cert.append((l, r))
    return {'terms': len(T), 'classes': len(classes), 'candidates': len(cands), 'empirical': emp, 'certified': cert}


def matcher(laws):
    """Root-level match: law LHS is a unary chain over X; q matches if its root chain equals the LHS chain."""
    chains = {}
    for l, r in laws:
        ch = []; t = l
        while t != X: ch.append(t[0]); t = t[1]
        chains[tuple(ch)] = True
    depths = sorted({len(c) for c in chains})
    def pre(q, lvl):
        for d in depths:
            ch = []; t = q
            for _ in range(d):
                if not isinstance(t, list) or len(t) != 2 or not isinstance(t[1], list): ch = None; break
                ch.append(t[0]); t = t[1]
            if ch and tuple(ch) in chains: return True
        return False
    return pre


def headroom_job(a):
    task, seconds, laws = a
    with installed(A3), higher_installed(HIGHER_OPS):
        xs, ys = O._xy(task); e = G.Guided({'t': {'train': xs, 'probe': xs}}); e.aim(ys, 'plain'); res = e.go(seconds=seconds)
        admitted = len(e.trials); dup = res['executed'] - admitted
        # offline coverage: regenerate the candidates of the completed levels and test laws on them
        out = {'task': task['id'], 'executed': res['executed'], 'admitted': admitted, 'duplicates': dup, 'levels': res['levels_done'],
               'wall': res['wall'], 'solved': res['found'] is not None}
        for name, L in laws.items():
            pre = matcher(L); hit = dup_hit = false = 0; seen = set()
            for lvl in range(1, res['levels_done'] + 1):
                for q in e._gen('t', lvl):
                    if not pre(q, lvl): continue
                    hit += 1
                    try: k = dump(cosmos.outputs(q, xs))
                    except ERR: continue
                    if k in e.seen['t']: dup_hit += 1
                    else: false += 1
            out[name] = {'matched': hit, 'matched_duplicates': dup_hit, 'false_skips': false}
    return out


def live_job(a):
    arm, task, laws, seconds, rate = a
    with installed(A3), higher_installed(HIGHER_OPS):
        xs, ys = O._xy(task); e = G.Guided({'t': {'train': xs, 'probe': xs}})
        if arm.startswith('plain'): e.aim(ys, 'plain')
        elif arm == 'random-skip':
            rng = random.Random(zlib.crc32(task['id'].encode())); e.aim(ys, 'hard', pre=lambda q, lvl: rng.random() < rate)
        else: e.aim(ys, 'hard', pre=matcher(laws[arm]))
        res = e.go(seconds=seconds); prog = res['found']
        ok = prog is not None and ca2_diag.fits(prog, task['hidden'])
    return {'arm': arm, 'task': task['id'], 'family': task['family'], 'valid': ok, 'solved': prog is not None, 'executed': res['executed'],
            'skipped': res['pre_deferred'], 'pred_seconds': round(res['pred_seconds'], 3), 'wall': round(res['wall'], 3), 'levels': res['levels_done']}


def main(argv):
    out = Path(argv[2]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    T = float(opt('--seconds', 10)); W = int(opt('--workers', 18)); K = int(opt('--mine-size', 3)); t0 = time.perf_counter()
    with installed(A3), higher_installed(HIGHER_OPS):
        c0 = time.process_time(); M = mine(K); mine_cpu = time.process_time() - c0
    laws = {'human': HUMAN, 'cosmos-certified': M['certified'], 'cosmos-empirical': M['empirical']}
    fam = lambda seeds, n: [dict(t, id=f's{sd}:{t["id"]}', family=sd) for sd in seeds for t in sum(ca2_diag.generate(sd, 8, n)[2:], [])]
    dev = fam((1, 2), 12)  # headroom/coverage on development tasks
    with Pool(W) as p: head = p.map(headroom_job, [(t, T, laws) for t in dev], chunksize=1)
    ex = sum(h['executed'] for h in head); dup = sum(h['duplicates'] for h in head)
    cover = {n: {k: sum(h[n][k] for h in head) for k in ('matched', 'matched_duplicates', 'false_skips')} for n in laws}
    fresh = fam(range(24, 34), 12)
    rate = cover['cosmos-certified']['matched'] / max(1, ex)
    arms = ['plain1', 'plain2', 'human', 'cosmos-certified', 'cosmos-empirical', 'random-skip']
    jobs = [(a, t, laws, T, rate) for a in arms for t in fresh]; random.Random(9).shuffle(jobs)
    with Pool(W) as p: rows = p.map(live_job, jobs, chunksize=1)
    fams = sorted({r['family'] for r in rows}); summ = {}
    for a in arms:
        R = [r for r in rows if r['arm'] == a]
        summ[a] = {'valid': sum(r['valid'] for r in R), 'per_family': [sum(r['valid'] for r in R if r['family'] == f) for f in fams],
                   'executed': sum(r['executed'] for r in R), 'skipped': sum(r['skipped'] for r in R),
                   'pred_seconds': round(sum(r['pred_seconds'] for r in R), 1), 'mean_levels': round(sum(r['levels'] for r in R) / len(R), 2)}
    def paired(x, y):
        d = [p - q for p, q in zip(summ[x]['per_family'], summ[y]['per_family'])]; rng = random.Random(0)
        ms = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(10000))
        return {'mean_per_family': round(sum(d) / len(d), 2), 'ci95': [round(ms[250], 2), round(ms[9750], 2)], 'better': sum(v > 0 for v in d), 'worse': sum(v < 0 for v in d)}
    pairs = {f'{x}-{y}': paired(x, y) for x, y in (('plain2', 'plain1'), ('human', 'plain1'), ('cosmos-certified', 'plain1'),
                                                    ('cosmos-empirical', 'plain1'), ('random-skip', 'plain1'), ('cosmos-certified', 'human'),
                                                    ('cosmos-certified', 'random-skip'))}
    res = {'status': 'development (OB2-0)', 'seconds': T, 'mining': {k: M[k] for k in ('terms', 'classes', 'candidates')} | {
               'empirical_laws': len(M['empirical']), 'certified_laws': len(M['certified']), 'mine_cpu': round(mine_cpu, 1),
               'certified_examples': [[dump(l), dump(r)] for l, r in M['certified'][:40]],
               'empirical_not_certified': [[dump(l), dump(r)] for l, r in M['empirical'] if (l, r) not in M['certified']][:40],
               'certificate_domain': 'exhaustive: all flat lists len<=4 over {0..3}, all lists of <=2 pairs over {0,1,2}, all <=2-element lists of small ragged sublists; plus 400 random flat/pair/nested lists; substrate base+A3+higher; NOT universal'},
           'headroom_dev': {'tasks': len(dev), 'executed': ex, 'duplicates': dup, 'duplicate_share': round(dup / max(1, ex), 3)},
           'coverage_dev': cover, 'live_fresh': summ, 'paired': pairs, 'random_skip_rate': round(rate, 4), 'wall': round(time.perf_counter() - t0, 1),
           'headroom_rows': head, 'live_rows': rows}
    out.write_text(json.dumps(res, indent=1, default=str), encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('mining', 'headroom_dev', 'coverage_dev', 'live_fresh', 'paired', 'random_skip_rate')}, indent=1, default=str))


if __name__ == '__main__':
    main(sys.argv)
