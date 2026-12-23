"""FAIL-0: does REI's failed search contain exploitable recurring structure? (headroom diagnostic before any FAIL-1
mechanism; docs/research/development-track-proposal.md section 4.5 on main; Astra 2026-12-20). LABELLED DIAGNOSTIC:
development captures and trunks only (spent F only through the custodian).

Astra's five questions, in order, on the captured trunk (chronological):
  Q1 partial solutions   fragments extracted from each FAILED captured task by the design's rules (visible cases only):
                         PF partial fit (exact on a strict majority of visible cases, >= 2, not all), CP chain prefix
                         (a structural chain after which outputs align with the targets: same length, or target a
                         subsequence; no core found), NM near-miss (outputs relate to every target by one uniform
                         residual: constant offset, reversal, one end element missing / added, numeric sort). Candidates
                         are deduce's structural chains (rei.deduce.STRUCT, depth <= 3). At most 3 per task (smallest PF,
                         CP, NM), each list -> list, >= 3 nodes, error-free on the visible inputs and total on REI's probes
  Q2 recurrence          a fragment recurs when its probe signature (rei.admission.probes) occurs in >= 2 distinct
                         failed tasks
  Q3 later progress      hindsight: recurring fragments whose signature equals a subtree's signature in a LATER solution
                         REI found in the same trunk (its experience pool, sessions after the fragment's first failure)
  Q4 affordability       extraction charged in work units (deduce's metered execute), per failed task; store size
  Q5 interference        injection: later failed captured tasks re-solved (rei.intervene.branch, 1x, private) with the
                         recurring fragments activated (FRAG), with size-matched random non-recurring fragments from the
                         same failures (RAND), or with nothing (NONE): solves gained AND solves lost
Go rule (design 4.5): FRAG - NONE >= +5 solves and FRAG >= 2 x RAND's gain; otherwise "failed searches contain no
exploitable recurring structure at this reach".

    py -3.12 -I fail0.py extract A0_OUT OUT_DIR                  (Q1-Q4; local, minutes)
    py -3.12 -I fail0.py inject A0_OUT OUT_DIR [--workers 8] [--limit N]   (Q5; heavy: Verda)
    py -3.12 -I fail0.py --check
"""
import collections
import gzip
import hashlib
import json
import pickle
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'MBX-A0-S0-diagnostics'))
import run as D  # noqa: E402

IN = ['input']
MAX_PER_TASK = 3


def _size(t):
    return 1 + sum(_size(c) for c in t[1:] if isinstance(c, list)) if isinstance(t, list) else 0


def _exec(p, x):
    from rei import deduce as DD                 # deduce's own binding: metered (charged) in work mode
    return DD.execute(p, x, {})


def chains(xs, max_depth=3):
    """Deduce's structural chains, deduplicated by outputs on the visible inputs: [(program, outputs)]."""
    from rei import deduce as DD
    from exnihilo.cosmos import dump, substitute
    out, seen, frontier = [], {dump(xs)}, [(IN, [list(x) for x in xs])]
    for _ in range(max_depth):
        nxt = []
        for prog, vals in frontier:
            for op in DD.STRUCT([]):
                ys = []
                for v in vals:
                    try:
                        y = _exec(op, v)
                    except DD.ERR:
                        ys = None; break
                    ys.append(y)
                if ys is None or not all(isinstance(y, list) for y in ys):
                    continue
                k = dump(ys)
                if k in seen:
                    continue
                seen.add(k)
                p2 = substitute(op, prog)
                nxt.append((p2, ys)); out.append((p2, ys))
        frontier = nxt
    return out


def _subseq(o, t):
    i = 0
    for v in o:
        if i < len(t) and v == t[i]:
            i += 1
    return i == len(t)


def residual(o, t):
    if len(o) == len(t) and o and all(type(a) is int and type(b) is int for a, b in zip(o, t)):
        d = {b - a for a, b in zip(o, t)}
        if len(d) == 1 and 0 not in d:
            return 'offset'
    if o[::-1] == t and o != t:
        return 'reverse'
    if (o[1:] == t or o[:-1] == t or t[1:] == o or t[:-1] == o) and o != t:
        return 'end element'
    if all(type(v) is int for v in o) and sorted(o) == t and o != t:
        return 'sort'
    return None


def extract(task):
    """At most 3 fragments (PF, CP, NM) from one failed task's visible cases."""
    xs = [c['input'] for c in task['cases']]; ts = [c['output'] for c in task['cases']]
    n = len(ts)
    if not all(isinstance(x, list) for x in xs) or not all(isinstance(t, list) for t in ts):
        return []
    pf, cp, nm = [], [], []
    for p, ys in chains(xs):
        if _size(p) < 3:
            continue
        exact = sum(y == t for y, t in zip(ys, ts))
        if 2 <= exact < n and exact >= n // 2 + 1:
            pf.append(p)
        if all(len(y) == len(t) or _subseq(y, t) for y, t in zip(ys, ts)) and exact < n:
            cp.append(p)
        rs = {residual(y, t) for y, t in zip(ys, ts)}
        if len(rs) == 1 and None not in rs:
            nm.append((p, rs.pop()))
    out = []
    if pf:
        out.append(('PF', min(pf, key=_size), None))
    if cp:
        out.append(('CP', min(cp, key=_size), None))
    if nm:
        p, r = min(nm, key=lambda t: _size(t[0]))
        out.append(('NM', p, r))
    return out[:MAX_PER_TASK]


def signature(p, probes):
    from exnihilo.cosmos import dump
    sig = []
    for x in probes:
        try:
            sig.append(dump(_exec(p, x)))
        except Exception:  # noqa: BLE001
            return None                          # not total on REI's probes: rejected (design 4.2)
    return hashlib.sha256('|'.join(sig).encode()).hexdigest()[:16]


def later_solution_signatures(a0_out, probes):
    """{signature: earliest stream-session index} of list -> list subtrees (base operators only) of REI's own solutions,
    from the final trunk checkpoint's experience pool."""
    import glob
    import re
    from rei.solver import subtrees
    res = {}
    for d in sorted(glob.glob(str(Path(a0_out) / 'trunk' / '*' / 'ckpt' / '*'))):
        fs = sorted(glob.glob(d + '/s*.r0.pkl'), key=lambda p: int(re.search(r's(\d+)\.r0', p).group(1)))
        if not fs:
            continue
        obj = pickle.load(open(fs[-1], 'rb')); rei = obj['rei'] if isinstance(obj, dict) and 'rei' in obj else obj
        order = {}
        for e in rei.pool:
            sess = str(e.get('source', '')).split(':')[0]
            order.setdefault(sess, len(order))
        for e in rei.pool:
            si = order.get(str(e.get('source', '')).split(':')[0], 0)
            for q in subtrees(e['program']):
                if _size(q) < 3 or any(isinstance(n, str) and n.startswith(('d_m', 'd_l')) and len(n) in (11, 13)
                                        for n in _names(q)):
                    continue
                s = signature(q, probes)
                if s is not None:
                    res[s] = min(res.get(s, si), si)
    return res


def _names(q):
    out = []
    if isinstance(q, list) and q and isinstance(q[0], str):
        out.append(q[0])
        for c in q[1:]:
            out += _names(c)
    return out


def cmd_extract(a0_out, out_dir):
    from rei import admission, work as W
    from rei.solver import ab_ctx, language
    caps = [json.loads(l) for l in open(Path(a0_out) / 'captures.jsonl', encoding='utf-8')]
    caps.sort(key=lambda c: (c['stream'], c['si'], c['capture_index']))
    probes = admission.probes()
    frags, costs = [], []
    with language(), ab_ctx():
        for c in caps:
            if c['trunk']['program'] is not None:
                continue
            cap = pickle.load(gzip.open(D.resolve_cap(a0_out, c['file'])))
            task = pickle.loads(cap['task'])
            m = W.Meter()
            with W.work_mode(m):
                fs = extract(task)
                rows = [(kind, p, r, signature(p, probes)) for kind, p, r in fs]
            costs.append(m.units())
            for kind, p, r, s in rows:
                if s is not None:
                    frags.append({'key': c['key'], 'si': c['si'], 'stream': c['stream'], 'kind': kind, 'residual': r,
                                  'size': _size(p), 'sig': s, 'program': p})
        tasks_of = collections.defaultdict(set)
        for f in frags:
            tasks_of[f['sig']].add(f['key'])
        recurring = {s for s, ks in tasks_of.items() if len(ks) >= 2}
        first_si = {}
        for f in frags:
            first_si[f['sig']] = min(first_si.get(f['sig'], f['si']), f['si'])
        later = later_solution_signatures(a0_out, probes)
    pred = {s for s in recurring if s in later and later[s] > first_si[s]}
    failed = sum(c['trunk']['program'] is None for c in caps)
    summary = {
        'diagnostic': 'FAIL-0 extraction (Q1-Q4; LABELLED DIAGNOSTIC; development)',
        'failed captured tasks': failed,
        'Q1 failed tasks with >= 1 fragment': len({f['key'] for f in frags}),
        'Q1 fragments by type': dict(collections.Counter(f['kind'] for f in frags)),
        'Q1 near-miss residuals': dict(collections.Counter(f['residual'] for f in frags if f['kind'] == 'NM')),
        'Q2 distinct fragment signatures': len(tasks_of),
        'Q2 recurring signatures (>= 2 failed tasks)': len(recurring),
        'Q2 failed tasks containing a recurring fragment': len({f['key'] for f in frags if f['sig'] in recurring}),
        'Q3 recurring fragments found later inside REI solutions': len(pred),
        'Q3 non-recurring fragments found later inside REI solutions': len({s for s in tasks_of if s not in recurring and s in later and later[s] > first_si[s]}),
        'Q4 extraction units per failed task (median, max; 1e11 = 1 reference s)': (sorted(costs)[len(costs) // 2] if costs else None, max(costs) if costs else None),
        'Q4 store size (distinct fragments)': len(tasks_of),
    }
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / 'fragments.json').write_text(json.dumps({'fragments': frags, 'recurring': sorted(recurring)}, indent=0))
    (out / 'extract_summary.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def _inject_one(args):
    cap_file, entries = args
    try:
        from rei import context as CX, intervene as I
        cap = pickle.load(gzip.open(cap_file))
        real = CX.activation_set

        def act(rei, task, ranked, _real=real):
            return list(_real(rei, task, ranked)) + entries
        b = I.branch(cap, patches=[(CX, 'activation_set', act)] if entries else [])
        return {'fit': b['program'] is not None, 'hidden_ok': bool(b.get('hidden_ok')), 'contaminated': b['contaminated']}
    except BaseException as e:  # noqa: BLE001
        return {'error': type(e).__name__}


def cmd_inject(a0_out, out_dir):
    import multiprocessing as mp
    fr = json.loads((Path(out_dir) / 'fragments.json').read_text())
    frags, recurring = fr['fragments'], set(fr['recurring'])
    caps = [json.loads(l) for l in open(Path(a0_out) / 'captures.jsonl', encoding='utf-8')]
    caps.sort(key=lambda c: (c['stream'], c['si'], c['capture_index']))
    first = {}
    for f in frags:
        if f['sig'] in recurring:
            first.setdefault(f['sig'], (f['si'], f))
    rng = random.Random(20261220)
    pool_nonrec = [f for f in frags if f['sig'] not in recurring]
    jobs, meta = [], []
    for c in caps:
        if c['trunk']['program'] is not None:
            continue
        avail = sorted((f for s, (si, f) in first.items() if si < c['si'] and f['stream'] == c['stream']),
                       key=lambda f: (-sum(1 for g in frags if g['sig'] == f['sig']), f['size']))[:4]
        if not avail:
            continue
        sizes = [f['size'] for f in avail]
        rand = []
        for sz in sizes:
            cand = [f for f in pool_nonrec if f['size'] == sz and f['si'] < c['si'] and f['stream'] == c['stream']] or \
                   [f for f in pool_nonrec if f['si'] < c['si'] and f['stream'] == c['stream']]
            if cand:
                rand.append(rng.choice(cand))
        ent = lambda fs, tag: [{'id': hashlib.sha256((tag + f['sig']).encode()).hexdigest()[:16], 'program': f['program'], 'deps': {}}  # noqa: E731
                               for f in fs]
        cf = D.resolve_cap(a0_out, c['file'])
        for arm, es in (('NONE', []), ('FRAG', ent(avail, 'F')), ('RAND', ent(rand, 'R'))):
            jobs.append((cf, es)); meta.append({'key': c['key'], 'arm': arm, 'phase': c['phase']})
    if D.opt('--limit'):
        n = int(D.opt('--limit')) * 3
        jobs, meta = jobs[:n], meta[:n]
    backend = json.loads((Path(a0_out) / 'trunk_config.json').read_text())['cfg']['backend']
    with mp.get_context('spawn').Pool(int(D.opt('--workers', 2)), initializer=D._init, initargs=(backend,)) as pool:
        res = pool.map(_inject_one, jobs)
    rows = [dict(m, **r) for m, r in zip(meta, res)]
    by = collections.defaultdict(dict)
    for r in rows:
        by[r['key']][r['arm']] = r
    hv = lambda a: sum(bool(v.get(a, {}).get('hidden_ok')) for v in by.values())  # noqa: E731
    gain = lambda a: sum(bool(v.get(a, {}).get('hidden_ok')) and not v.get('NONE', {}).get('hidden_ok') for v in by.values())  # noqa: E731
    loss = lambda a: sum(bool(v.get('NONE', {}).get('hidden_ok')) and not v.get(a, {}).get('hidden_ok') for v in by.values())  # noqa: E731
    wrong = lambda a: sum(bool(v.get(a, {}).get('fit')) and not v.get(a, {}).get('hidden_ok') for v in by.values())  # noqa: E731
    g_f, g_r = gain('FRAG'), gain('RAND')
    summary = {'diagnostic': 'FAIL-0 injection (Q5; LABELLED DIAGNOSTIC; development)', 'tasks': len(by),
               'errors': sum('error' in r for r in rows), 'contaminated': sum(bool(r.get('contaminated')) for r in rows),
               'hidden-valid': {a: hv(a) for a in ('NONE', 'FRAG', 'RAND')},
               'gained vs NONE': {'FRAG': g_f, 'RAND': g_r}, 'lost vs NONE (interference)': {'FRAG': loss('FRAG'), 'RAND': loss('RAND')},
               'visible fit, hidden wrong': {a: wrong(a) for a in ('NONE', 'FRAG', 'RAND')},
               'go rule (FRAG - NONE >= +5 and FRAG gain >= 2 x RAND gain)': (hv('FRAG') - hv('NONE') >= 5) and g_f >= 2 * max(g_r, 0) and g_f > 0}
    (Path(out_dir) / 'inject_rows.json').write_text(json.dumps(rows, indent=0))
    (Path(out_dir) / 'inject_summary.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def check():
    D._init('native2')
    from rei.solver import ab_ctx, language
    from rei import admission
    with language(), ab_ctx():
        xs = [[3, 1, 4, 1, 5], [9, 2, 6], [5, 3, 5, 8], [2, 7, 1, 8, 2]]
        t1 = {'cases': [{'input': x, 'output': sorted(x)[1:]} for x in xs]}           # d_tail(d_nsort): exact -> no PF
        t2 = {'cases': [{'input': x, 'output': [v + 7 for v in sorted(x)[1:]]} for x in xs]}  # NM: offset after 2 steps
        f1, f2 = extract(t1), extract(t2)
        assert any(k == 'NM' and r == 'offset' for k, _, r in f2), f2
        assert all(k != 'PF' for k, _, _ in f1)
        s = [signature(p, admission.probes()) for _, p, _ in f2]
        assert all(x is not None for x in s)
        assert residual([1, 2, 3], [3, 2, 1]) == 'reverse' and residual([1, 2], [1, 2, 9]) == 'end element'
    print('fail0 check PASSED', [(k, r) for k, _, r in f2])


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        check()
    elif sys.argv[1] == 'extract':
        D._init('native2'); cmd_extract(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'inject':
        cmd_inject(sys.argv[2], sys.argv[3])
