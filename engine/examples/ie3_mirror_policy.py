"""MIRROR-1: search over selection policies built from parts (design: docs/INVENTION_ENGINE.md section 22.20, fixed first).

A policy = (key, short list n, value, mode, capacity). Lineages use the frozen engine (ie3_ladder.measure, diverse,
is_reference) and the composition bookkeeping of ie3_mirror_set (set_entries) unchanged. Capacity sets ie3_ladder.M
for one lineage only. The policy (short, 30, V, greedy, 3) must equal SET-GREEDY.

  search:  python examples/ie3_mirror_policy.py OUT search --shard I --of K [--workers 90]     (development worlds)
  analyse: python examples/ie3_mirror_policy.py OUT analyse                                      (merges OUT/table*.jsonl)
  judge:   python examples/ie3_mirror_policy.py OUT judge --first 500 --worlds 64 --policy JSON [--workers 90]
Resumable: finished lineages are appended to OUT/table-<shard>.jsonl and skipped on restart.
"""
import argparse
import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import ie3_ladder as L  # noqa: E402
import ie3_mirror_calib as C  # noqa: E402
import ie3_mirror_followup as F  # noqa: E402
import ie3_mirror_set as S  # noqa: E402
import ie3_reach as R  # noqa: E402
from exnihilo import pulsar  # noqa: E402

BT, DEV = 12000, (30, 40)
KEYS = ('short', 'gain', 'perstep', 'max', 'children', 'targets')
NS, VALUES, MODES, CAPS = (10, 20, 30, 50), ('none', 'V', 'C', 'Vlen'), ('greedy', 'sig'), (2, 3, 4)
POLICIES = [dict(key=k, n=n, value=v, mode=m, cap=c) for k, n, v, m, c in itertools.product(KEYS, NS, VALUES, MODES, CAPS)]
SET_GREEDY = dict(key='short', n=30, value='V', mode='greedy', cap=3)
key = L.key


def pname(p): return f"{p['key']}|{p['n']}|{p['value']}|{p['mode']}|{p['cap']}"


def keyed(pool, k):
    ps = list(pool.values()); ln = lambda p: len(p['spec'])
    f = {'short': lambda p: (ln(p), -p['dl'], key(p['spec'])), 'gain': lambda p: (-p['dl'], ln(p), key(p['spec'])),
         'perstep': lambda p: (-p['dl'] / ln(p), ln(p), key(p['spec'])), 'max': lambda p: (-p['mx'], ln(p), key(p['spec'])),
         'children': lambda p: (-p['ap'], ln(p), key(p['spec'])), 'targets': lambda p: (-p['n'], ln(p), key(p['spec']))}[k]
    return sorted(ps, key=f)


def choose(per_env, lib, kept, pol):
    order = keyed(C.pool_of(per_env), pol['key']); SL = [p['spec'] for p in order[:pol['n']]]
    sig = {}
    for n, cands in per_env.items():
        for c in cands:
            if c['gain'] > 0: sig.setdefault(key(c['spec']), set()).add(n)
    sigof = lambda s: frozenset(sig.get(key(s), ()))
    if pol['value'] == 'none':
        pick, seen = [], set()
        for i, s in enumerate(SL):
            if len(pick) == pol['cap']: break
            if pol['mode'] == 'sig' and sigof(s) in seen: continue
            pick.append(i); seen.add(sigof(s))
    else:
        piece = {key(s): i for i, s in enumerate(SL)}
        for st in [x for rd in kept for x in rd]: piece.setdefault(key(st), -1)
        lens = sorted({len(json.loads(k)) for k in piece}); ent = [S.set_entries(cands, piece, lens) for cands in per_env.values()]
        best = lambda Sx: [max([g for fs, g in e.items() if fs <= Sx] + [0]) for e in ent]
        if pol['value'] == 'V': val = lambda Sx: sum(best(Sx))
        elif pol['value'] == 'C': val = lambda Sx: sum(1 for g in best(Sx) if g > 0)
        else: val = lambda Sx: sum(best(Sx)) / max(1, sum(len(SL[i]) for i in Sx))
        Sx, seen = frozenset(), set()
        for _ in range(pol['cap']):
            cand = [i for i in range(len(SL)) if i not in Sx and not (pol['mode'] == 'sig' and sigof(SL[i]) in seen)]
            if not cand: break
            b = max(cand, key=lambda i: (val(Sx | {i}), -i)); Sx = Sx | {b}; seen.add(sigof(SL[b]))
        pick = sorted(Sx)
    return [SL[i] for i in pick] + [p['spec'] for p in order]


def lineage(a):
    w, batch, themes, pol = a; pulsar.profile(pulsar.dev_default()); old = L.M; L.M = pol['cap']
    try:
        b = BT // 3; lib = []; spent = {e['name']: 0 for e in batch}; ref = {e['name']: None for e in batch}; kept = []
        for r in (1, 2, 3):
            per_env = {}
            for e in batch:
                n = e['name']; cands, rep = L.measure(e, lib, b, False); per_env[n] = cands; target = R.bits(e['zs'][:R.N_ACQ])
                for c in cands:
                    if ref[n] is None and c['dl'] == target and L.is_reference(e, c['spec']): ref[n] = spent[n] + c['cost']
                spent[n] += rep['used']
            if r == 3: break
            stones = L.diverse(choose(per_env, lib, kept, pol), pol['cap'], lib); kept.append(stones)
            have = {key(x) for x in lib}; lib = lib + [x for x in R.macros(stones) if key(x) not in have]
        return {'world': w, 'policy': pname(pol), 'reached': sum(v is not None for v in ref.values()), 'targets': len(batch),
                'themes_covered': F.covered([s for rd in kept for s in rd], themes), 'steps': sum(spent.values())}
    finally:
        L.M = old


def worlds(pool, firsts, per):
    Ws = []
    for f in firsts: Ws += [W for W in pool.map(R.world, range(f, f + 3 * per)) if W is not None][:per]
    return {W['world']: ([L.batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'], W['themes']) for W in Ws}


def run(out, tag, jobs, workers):
    done = set(); f = out / f'table-{tag}.jsonl'
    if f.exists():
        for ln in f.read_text().splitlines():
            if ln.strip(): c = json.loads(ln); done.add((c['world'], c['policy']))
    todo = [j for j in jobs if (j[0], pname(j[3])) not in done]; print('lineages to run', len(todo), 'done', len(done), flush=True)
    with Pool(workers) as pool, open(f, 'a') as fh:
        for i, c in enumerate(pool.imap_unordered(lineage, todo, chunksize=1)):
            fh.write(json.dumps(c) + '\n'); fh.flush()
            if i % 100 == 0: print('lineages', i, 'of', len(todo), flush=True)


def analyse(out):
    rows = [json.loads(ln) for f in sorted(out.glob('table-s*.jsonl')) for ln in f.read_text().splitlines() if ln.strip()]
    by = {}
    for r in rows: by.setdefault(r['policy'], {})[r['world']] = r
    complete = {p: d for p, d in by.items() if len(d) == 16}
    tot = {p: sum(r['reached'] for r in d.values()) for p, d in complete.items()}
    order = {pname(p): i for i, p in enumerate(POLICIES)}
    def tie(p):
        k, n, v, m, c = p.split('|'); return (-tot[p], int(n), c != '3', order[p])
    ranked = sorted(tot, key=tie); sg = pname(SET_GREEDY)
    parts = {}
    for i, part in enumerate(('key', 'n', 'value', 'mode', 'cap')):
        vals = {}
        for p, t in tot.items(): vals.setdefault(p.split('|')[i], []).append(t)
        parts[part] = {k: round(sum(v) / len(v), 1) for k, v in vals.items()}
    summ = {'status': 'MIRROR-1 search: development worlds; deterministic counts', 'policies_complete': len(complete), 'policies_total': len(POLICIES),
            'audit_SET_GREEDY_reach': tot.get(sg), 'audit_holds': tot.get(sg) == 95, 'selected': ranked[0] if ranked else None, 'selected_reach': tot.get(ranked[0]) if ranked else None,
            'SET_GREEDY_rank': ranked.index(sg) + 1 if sg in ranked else None, 'top10': [(p, tot[p]) for p in ranked[:10]],
            'policies_at_or_above_95': sum(t >= 95 for t in tot.values()), 'mean_reach_by_part': parts, 'steps': sum(r['steps'] for r in rows),
            'reach_distribution': {f'{lo}-{lo + 4}': sum(lo <= t <= lo + 4 for t in tot.values()) for lo in range(0, 115, 5)},
            'top20_part_shares': {part: {k: sum(1 for p in ranked[:20] if p.split('|')[i] == k) for k in {p.split('|')[i] for p in ranked[:20]}}
                                  for i, part in enumerate(('key', 'n', 'value', 'mode', 'cap'))}}
    (out / 'search_summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps(summ, indent=1))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('cmd', choices=('search', 'analyse', 'judge'))
    ap.add_argument('--shard', type=int, default=0); ap.add_argument('--of', type=int, default=1); ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--first', type=int); ap.add_argument('--worlds', type=int, default=64); ap.add_argument('--policy')
    ap.add_argument('--only', help='comma-separated policy names (smoke tests)'); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.cmd == 'analyse': return analyse(out)
    pulsar.profile(pulsar.dev_default())
    with Pool(a.workers) as pool:
        if a.cmd == 'search': Wd = worlds(pool, DEV, 8)
        else: Wd = worlds(pool, [a.first], a.worlds)
    if a.cmd == 'search':
        pols = [p for p in POLICIES if not a.only or pname(p) in a.only.split(',')]
        jobs = [(w, b, th, p) for i, p in enumerate(pols) if i % a.of == a.shard for w, (b, th) in Wd.items()]
        first = {pname(SET_GREEDY), 'short|10|none|greedy|3'}                     # audit policies first
        jobs.sort(key=lambda j: (pname(j[3]) not in first, -j[3]['cap'], j[0])); run(out, f's{a.shard}', jobs, a.workers)
    else:
        if a.first is None or a.first < 500: sys.exit('judging worlds start at index 500')
        sel_p = json.loads(a.policy); pols = [sel_p, SET_GREEDY, dict(key='short', n=10, value='none', mode='greedy', cap=3)]
        if sel_p['cap'] != 3: pols.append(dict(SET_GREEDY, cap=sel_p['cap']))                       # capacity-matched comparison (P2)
        jobs = [(w, b, th, p) for p in pols for w, (b, th) in Wd.items()]; run(out, 'judge', jobs, a.workers)
        rows = [json.loads(ln) for ln in (out / 'table-judge.jsonl').read_text().splitlines() if ln.strip()]
        names = [pname(p) for p in pols]; per = {}
        for r in rows: per.setdefault(r['world'], {})[r['policy']] = r['reached']
        T = sum(r['targets'] for r in rows if r['policy'] == names[1]); tot = {n: sum(p.get(n, 0) for p in per.values()) for n in names}
        sel, sg, sh = names[:3]; sgm = names[3] if len(names) > 3 else sg; above = sum(p[sel] > p[sg] for p in per.values()); below = sum(p[sel] < p[sg] for p in per.values())
        d = tot[sel] - tot[sg]
        P1 = 'the search chose the hand rule' if sel == sg else ('better' if d >= T / 20 and above > below else 'equivalent' if abs(d) < T / 20 else 'worse')
        summ = {'status': 'MIRROR-1 judging; deterministic counts', 'worlds': len(per), 'targets': T, 'reached': tot,
                'selected_vs_SET_GREEDY': {'above': above, 'below': below, 'difference': d}, 'SET_GREEDY_vs_SHORTEST': {'above': sum(p[sg] > p[sh] for p in per.values()), 'below': sum(p[sg] < p[sh] for p in per.values())},
                'P1': P1, 'P2_capacity_matched': (lambda d2, ab, be: 'the search chose the capacity-matched hand rule' if sel == sgm else ('better' if d2 >= T / 20 and ab > be else 'equivalent' if abs(d2) < T / 20 else 'worse'))(
                    tot[sel] - tot[sgm], sum(p[sel] > p[sgm] for p in per.values()), sum(p[sel] < p[sgm] for p in per.values())), 'capacity_matched_comparator': sgm, 'per_world': per, 'stamp': pulsar.stamp(a.first, BT)}
        (out / 'judge_summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k not in ('per_world', 'stamp')}))


if __name__ == '__main__':
    main()
