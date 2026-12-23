"""ABSTRACT-0 offline headroom check (docs/research/abstract-0-headroom.md; go rule committed first, 0dbeabc / ac25d71).
Development artifacts only. ABSTRACT-1's code (rei/abstract1.py) is used as an analysis library; nothing is adopted.

    python -I abstract0.py --io DEV_IO --screen CC1_FULL_DIR --ckpts "GLOB1;GLOB2;..." --out OUT.json [--budget 0.3]

Sources: (program, visible cases, task id, family) from the trajectory checkpoints' episodic pools (every solved
experience) and the static screen's fitting programs. Failed tasks: B1 not hidden-valid in the static screen.
"""
import argparse, glob, itertools, json, pickle, sys, time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--io', required=True); ap.add_argument('--screen', required=True); ap.add_argument('--ckpts', required=True)
    ap.add_argument('--out', required=True); ap.add_argument('--budget', type=float, default=0.3)
    ap.add_argument('--group-cap', type=int, default=60)
    a = ap.parse_args()
    from rei import engine  # noqa: F401
    from rei import abstract1 as A, deduce as Dd
    from rei.solver import language, ab_ctx
    from exnihilo import cosmos
    from exnihilo.cosmos import dump
    tasks = {}
    for f in sorted(Path(a.io).glob('S*-io.json')):
        for t in json.load(open(f))['tasks']:
            tasks[t['id']] = t
    fam = lambda tid: tid[:2]
    # ---- sources ----
    src = {}
    for g in a.ckpts.split(';'):
        for path in sorted(glob.glob(g)):
            rei = pickle.load(open(path, 'rb'))['rei']
            for e in rei.pool:
                tid = (e.get('source') or '').split(':')[-1]
                if tid in tasks and e.get('program') is not None:
                    src.setdefault((dump(e['program']), tid), (e['program'], tid))
    rows = {}
    for p in Path(a.screen).glob('rows-*.jsonl'):
        for l in open(p, encoding='utf-8'):
            r = json.loads(l)
            if 'arm' in r:
                rows[(r['arm'], r['task'])] = r
                if r['fit'] and r['program'] is not None:
                    src.setdefault((dump(r['program']), r['task']), (r['program'], r['task']))
    failed = sorted(t for t in tasks if not (rows.get(('B1', t)) or {}).get('hidden_ok'))
    sources = []
    for (k, tid), (p, _) in sorted(src.items()):
        try:
            n = A._norm(p)
        except Exception:
            continue
        sources.append({'p': n, 'tid': tid, 'fam': fam(tid), 'sig': A.signature(tasks[tid]['cases'])})
    # ---- Q1: anti-unification ----
    groups = defaultdict(list)
    for s in sources:
        groups[s['sig']].append(s)
    cands = {}
    pair_stats = Counter()
    for sig, ss in sorted(groups.items()):
        ss = ss[:a.group_cap]
        for x, y in itertools.combinations(ss, 2):
            if x['tid'] == y['tid']:
                continue
            s, hs = A.lgg(x['p'], y['p'])
            same = x['fam'] == y['fam']
            if s[0] == '?' or not hs or len(hs) > A.MAX_HOLES or A.fixed_nodes(s) < A.MIN_FIXED:
                pair_stats['trivial_same' if same else 'trivial_cross'] += 1
                continue
            pair_stats['shared_same' if same else 'shared_cross'] += 1
            cands.setdefault(dump(s), s)
    schemas = []
    for k, s in cands.items():
        cov = []
        for x in sources:
            b = A.match(s, x['p'])
            if b is not None:
                cov.append((x, b))
        tids = {x['tid'] for x, _ in cov}
        if len(tids) < 2:
            continue
        schemas.append({'schema': s, 'key': k, 'cover': cov, 'tids': tids, 'fams': {x['fam'] for x, _ in cov},
                        'sigs': {x['sig'] for x, _ in cov}, 'holes': A.n_holes(s), 'fixed': A.fixed_nodes(s)})
    q1 = {'sources': len(sources), 'distinct tasks with sources': len({s['tid'] for s in sources}),
          'pairs': dict(pair_stats), 'schemas (>= 2 tasks)': len(schemas),
          'within-family schemas': sum(len(s['fams']) == 1 for s in schemas),
          'cross-family schemas': sum(len(s['fams']) > 1 for s in schemas),
          'fixed nodes distribution': dict(Counter(s['fixed'] for s in schemas)),
          'holes distribution': dict(Counter(s['holes'] for s in schemas)),
          'tasks covered per schema (median, max)': (sorted(len(s['tids']) for s in schemas)[len(schemas) // 2] if schemas else 0,
                                                     max((len(s['tids']) for s in schemas), default=0))}
    # ---- Q2 / Q3 / Q4 ----
    try:
        from rei import induce
    except ImportError:
        induce = None

    def retrieve(t, cross):
        sig = A.signature(tasks[t]['cases']); got, ids = [], set()
        for kf in A.KEYS:
            want = kf(tuple(sig))
            pool = []
            for s in schemas:
                if s['key'] in ids:
                    continue
                ok_src = [(x, b) for x, b in s['cover'] if x['tid'] != t and (not cross or x['fam'] != fam(t))]
                if len({x['tid'] for x, _ in ok_src}) < 2:
                    continue
                if any(kf(tuple(x['sig'])) == want for x, _ in ok_src):
                    pool.append((-len({x['tid'] for x, _ in ok_src}) * s['fixed'], s['key'], s, ok_src))
            for _, k, s, ok_src in sorted(pool, key=lambda z: (z[0], z[1])):
                got.append((s, ok_src)); ids.add(k)
            if len(got) >= A.R:
                break
        return got[:A.R]

    def instantiate(t, s, ok_src):
        sch = {'fillers': {}}
        for x, b in ok_src:
            for i, v in b.items():
                lst = sch['fillers'].setdefault(str(i), [])
                if dump(v) not in {dump(q) for q in lst} and len(lst) < A.FILLER_CAP:
                    lst.append(v)
        task = {'cases': tasks[t]['cases']}
        per = A._candidates(s['schema'], sch, task, time.perf_counter() + a.budget)
        from rei.const1 import expand
        n = 0
        for combo in itertools.product(*[v for _, v in per]):
            if n >= A.INST_CAP:
                break
            n += 1
            p = expand(A._fill(s['schema'], {i: v for (i, _), v in zip(per, combo)}))
            if A.fits(p, task['cases']):
                return p
        return None

    res = {'any': [], 'cross': []}
    pairs = {'any': [0, 0], 'cross': [0, 0]}          # retrieved (task, schema) pairs, of which fit
    hits = {'any': {}, 'cross': {}}
    with language(), ab_ctx():
        for t in failed:
            for mode in ('any', 'cross'):
                got = retrieve(t, mode == 'cross')
                found = None
                for s, ok_src in got:
                    pairs[mode][0] += 1
                    p = instantiate(t, s, ok_src)
                    if p is not None:
                        pairs[mode][1] += 1
                        if found is None:
                            found = (p, s['key'])
                if found is not None:
                    p, k = found
                    try:
                        hid = all(dump(cosmos.execute(p, c['input'], {})) == dump(c['output']) for c in tasks[t]['hidden'])
                    except Exception:
                        hid = False
                    hits[mode][t] = {'program': dump(p), 'schema': k, 'hidden_ok': hid}
        # Q4: covered by induce (deduce with LANG-2b I1 at the same kind of wall budget)
        covered = {}
        if induce is not None:
            induce.install('I1')
            try:
                for t in sorted(set(hits['any']) | set(hits['cross'])):
                    q = Dd.deduce({'cases': tasks[t]['cases']}, [], 2.0)
                    covered[t] = q is not None
            finally:
                induce.uninstall()
    def summary(mode):
        h = hits[mode]
        nc = [t for t in h if not covered.get(t, False)]
        return {'reachable (visible fit)': len(h), 'hidden-valid among them': sum(v['hidden_ok'] for v in h.values()),
                'not covered by induce': len(nc), 'not covered and hidden-valid': sum(h[t]['hidden_ok'] for t in nc),
                'retrieved pairs': pairs[mode][0], 'pairs that fit': pairs[mode][1],
                'precision': (pairs[mode][1] / pairs[mode][0]) if pairs[mode][0] else None,
                'tasks with >= 1 retrieved schema': None,
                'by family': dict(Counter(fam(t) for t in nc)), 'by level': dict(Counter(str(tasks[t]['level']) for t in nc)),
                'tasks (not covered)': sorted(nc)}
    out = {'failed tasks (B1 static, not hidden-valid)': len(failed), 'Q1': q1, 'Q2-Q4 any source': summary('any'),
           'Q2-Q4 cross-family only': summary('cross'), 'induce available': induce is not None}
    s = summary('any')
    out['go rule'] = {'reachable not covered >= 10': s['not covered by induce'] >= 10,
                      'precision >= 0.3': (s['precision'] or 0) >= 0.3}
    out['verdict'] = 'GO (proceed to ABSTRACT-1)' if all(out['go rule'].values()) else 'NO HEADROOM (stop archive mining)'
    out['hits'] = hits; out['covered by induce'] = covered
    Path(a.out).write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: v for k, v in out.items() if k not in ('hits', 'covered by induce')}, indent=1, default=str))


if __name__ == '__main__':
    main()
