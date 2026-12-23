"""STORE-GAP: knowledge REI constructs but cannot keep (CAPABILITY-0 follow-up; design only, no solver change).
LABELLED DIAGNOSTIC: development and spent material (REI's own trunk checkpoints; no reference material).

For each trunk checkpoint (final session of each stream):
  lost        programs REI found and remembered as experience (Rei.pool: visible cases, program, component) that are not
              in the procedural store, by component, by stage-only operator, and by recorded rejection reason
  library     library candidates (subtrees of REI's solutions) the consolidation type filter rejects, counted through
              the recorded-only hook rei.solver.LIBRARY_REJECT_HOOK (until now silent), by reason and operator
Remedies, evaluated on every lost program (its own visible cases, plus probe inputs for equivalence):
  tagged      stage-tagged memory: validate and execute in the environment that built it (reibest:<component>)
  common      a common environment: base stages extended with REI-best's operators; validation there (op-table growth
              reported as the branching proxy; a real guard needs a run)
  translate   rewrite stage-only operators into base-stage operators where an exact equivalent exists:
                e_scan0(b, L)  -> e_scan2(pair(b[in := [s0, x]], 0), L)
                e_fold0(b, L)  -> d_last(d_cons(0, e_scan2(pair(b[in := [s0, x]], 0), L)))
                e_reduce(b, L) -> d_last(e_scan2h(pair(b[in := [s0, x]], s1), L))
              where [s0, x] is built from the scan's [s0, s1, x] as d_cons(d_head(in), d_single(d_last(in)));
              then validated in the store environment and checked equal to the original on probe inputs

    py -3.12 -I store_gap.py OUT_DIR TRUNK_ROOT [TRUNK_ROOT ...]
    py -3.12 -I store_gap.py --check
"""
import collections
import glob
import hashlib
import json
import pickle
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'CAPABILITY-0'))
sys.path.insert(0, str(HERE.parent / 'MBX-A0-S0-diagnostics'))
import run as D  # noqa: E402
import stages as S  # noqa: E402

STAGE_ONLY = ('d_div', 'd_floor', 'e_filter', 'e_fold0', 'e_fold2', 'e_fold2h', 'e_map', 'e_mapn', 'e_reduce', 'e_scan0')
IN = ['input']


def calls(p, acc=None):
    acc = collections.Counter() if acc is None else acc
    if isinstance(p, list) and p and isinstance(p[0], str):
        acc[p[0]] += 1
        for c in p[1:]:
            calls(c, acc)
    return acc


def pid_of(p):
    from exnihilo.cosmos import dump
    return hashlib.sha256(dump(p).encode()).hexdigest()[:16]


def _pair_input():
    return ['d_cons', ['d_head', IN], ['d_single', ['d_last', IN]]]


def translate(p):
    """Exact rewrite of the scan / fold family into base-stage operators; None where no exact equivalent exists."""
    from exnihilo.cosmos import substitute
    if not (isinstance(p, list) and p and isinstance(p[0], str)):
        return p
    op = p[0]
    if op in ('e_scan0', 'e_fold0', 'e_reduce'):
        body, lst = p[1], translate(p[2])
        if lst is None:
            return None
        b2 = substitute(body, _pair_input())
        if op == 'e_scan0':
            return ['e_scan2', ['pair', b2, ['d_k0', IN]], lst]
        if op == 'e_fold0':
            return ['d_last', ['d_cons', ['d_k0', IN], ['e_scan2', ['pair', b2, ['d_k0', IN]], lst]]]
        return ['d_last', ['e_scan2h', ['pair', b2, ['d_nth', IN, ['d_k1', IN]]], lst]]
    if op in ('e_mapn', 'e_filter'):
        # row operators over a list of PAIRS (const-compose's rewrite, a0c6084): the body's row [a, b] is recovered from
        # e_mapi / e_filteri's [i, [a, b]] as d_tail(flatten(input)). Only where the list's elements are pairs by
        # construction (zip, adjacent); elsewhere the original raises on non-row elements and the rewrite would not.
        body, lst = p[1], p[2]
        if not (isinstance(lst, list) and lst and lst[0] in ('zip', 'adjacent')):
            return None
        lst2 = translate(lst)
        if lst2 is None:
            return None
        b2 = substitute(body, ['d_tail', ['flatten', IN]])
        return ['e_mapi' if op == 'e_mapn' else 'e_filteri', b2, lst2]
    if op in STAGE_ONLY:
        return None
    out = [op]
    for c in p[1:]:
        t = translate(c) if isinstance(c, list) else c
        if t is None:
            return None
        out.append(t)
    return out


def runs_ok(p, cases):
    from exnihilo.cosmos import dump, execute
    try:
        return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
    except Exception:  # noqa: BLE001
        return False


def outputs(p, xs):
    from exnihilo.cosmos import dump, execute
    out = []
    for x in xs:
        try:
            out.append(dump(execute(p, x, {})))
        except Exception as e:  # noqa: BLE001
            out.append('error')
    return out


def probes(cases, n=60, seed=7):
    xs = [c['input'] for c in cases if isinstance(c['input'], list)]
    vals = [v for x in xs for v in x if type(v) is int] or [0, 9]
    lo, hi = min(vals), max(vals)
    rng = random.Random(seed)
    return [[rng.randint(lo - 5, hi + 5) for _ in range(rng.randint(0, 10))] for _ in range(n)]


def analyse_checkpoint(f):
    from rei import solver
    obj = pickle.load(open(f, 'rb'))
    rei = obj['rei'] if isinstance(obj, dict) and 'rei' in obj else obj
    c = rei.ctx
    ids = {e['id'] for e in c['store']}
    seen, lost = set(), []
    for e in rei.pool:
        k = pid_of(e['program'])
        if k in ids or k in seen:
            continue
        seen.add(k); lost.append(e)
    rows = []
    for e in lost:
        p = e['program']
        ops = sorted(set(calls(p)) & set(STAGE_ONLY))
        r = {'via': e['via'], 'source': e['source'], 'stage_only_ops': ops, 'size': sum(calls(p).values())}
        with S.stage_env('store'):
            r['store_env_executes'] = runs_ok(p, e['cases'])
        with S.stage_env(f"reibest:{e['via']}" if e['via'] in S.reibest_peers() else 'union', g=rei.g):
            r['tagged_env_executes'] = runs_ok(p, e['cases'])
            orig_probe = outputs(p, probes(e['cases']))
        with S.stage_env('union', g=rei.g):
            r['common_env_executes'] = runs_ok(p, e['cases'])
        t = translate(p)
        if t is None:
            r['translation'] = 'no exact equivalent'
        else:
            with S.stage_env('store'):
                ok = runs_ok(t, e['cases'])
                same = outputs(t, probes(e['cases'])) == orig_probe
            r['translation'] = ('exact (validated; probe-equal)' if ok and same else
                                'validated, probe-different' if ok else 'fails validation')
            r['translated_size'] = sum(calls(t).values())
        rows.append(r)
    lib = collections.Counter()
    lib_ops = collections.Counter()

    lib_unknown = collections.Counter()

    def hook(q, cnt, e):
        from exnihilo import cosmos
        lib[str(e).split(':')[0][:40]] += 1
        for o in set(calls(q)) & set(STAGE_ONLY):
            lib_ops[o] += 1
        if 'unknown operator' in str(e):
            for o in set(calls(q)) - set(cosmos.OPS) - set(cosmos.HIGHER) - {'input'}:
                lib_unknown['activated memory (d_m...)' if o.startswith('d_m') else
                            'library name (d_l...)' if o.startswith('d_l') else
                            'stage-only operator' if o in STAGE_ONLY else 'other: ' + o[:12]] += 1
    solver.LIBRARY_REJECT_HOOK = hook
    try:
        with S.stage_env('language'):                     # candidate_counts enters the consolidate stage (ab_ctx) itself
            progs = rei.solutions if c['vocab'] == 'all' else [p for v in c['solutions_of'].values() for p in v]
            rei.candidate_counts(progs)
    finally:
        solver.LIBRARY_REJECT_HOOK = None
    return {'checkpoint': '/'.join(Path(f).parts[-4:]), 'pool': len(rei.pool), 'store': len(c['store']),
            'recorded store rejections': dict(c.get('rejected', {})), 'lost (distinct programs)': len(rows),
            'lost': rows, 'library candidates rejected by the type filter': dict(lib),
            'library rejections involving stage-only operators': dict(lib_ops),
            'unknown names in rejected library candidates': dict(lib_unknown)}


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    D._init('native2')
    files = []
    for root in sys.argv[2:]:
        for d in sorted(glob.glob(str(Path(root) / 'trunk' / '*' / 'ckpt' / '*'))):
            fs = sorted(glob.glob(d + '/s*.r0.pkl'), key=lambda p: int(re.search(r's(\d+)\.r0', p).group(1)))
            if fs:
                files.append(fs[-1])
    res = [analyse_checkpoint(f) for f in files]
    tot = collections.Counter()
    for r in res:
        for x in r['lost']:
            tot['lost'] += 1
            tot['lost with stage-only operators'] += bool(x['stage_only_ops'])
            tot['tagged storage would keep'] += x['tagged_env_executes'] and not x['store_env_executes']
            tot['common environment would keep'] += x['common_env_executes'] and not x['store_env_executes']
            tot['exact translation keeps'] += x['translation'].startswith('exact') and not x['store_env_executes']
    summary = {'diagnostic': 'STORE-GAP (LABELLED DIAGNOSTIC; REI trunk checkpoints)', 'checkpoints': len(res),
               'totals': dict(tot), 'per checkpoint': res}
    (out / 'store_gap.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1)[:6000])


def check():
    D._init('native2')
    from exnihilo.cosmos import execute
    X = IN
    cases = [{'input': x} for x in ([3, 1, 4, 1, 5], [9, 2, 6], [], [-4, -7, -2], [5])]
    progs = {'running max': ['e_scan0', ['d_max', X], X],
             'reversed running sum': ['reverse', ['e_scan0', ['sum', X], X]],
             'fold sum': ['d_single', ['e_fold0', ['sum', X], X]],
             'reduce max': ['d_single', ['e_reduce', ['d_max', X], X]]}
    with S.stage_env('union'):
        for k, p in progs.items():
            for c in cases:
                try:
                    c.setdefault(k, execute(p, c['input'], {}))
                except Exception:  # noqa: BLE001
                    c.setdefault(k, 'error')
    for k, p in progs.items():
        t = translate(p)
        assert t is not None and not (set(calls(t)) & set(STAGE_ONLY)), (k, t)
        with S.stage_env('store'):
            for c in cases:
                try:
                    got = execute(t, c['input'], {})
                except Exception:  # noqa: BLE001
                    got = 'error'
                assert got == c[k], (k, c['input'], got, c[k])
    assert translate(['e_mapn', ['sum', X], X]) is None                 # not a list of pairs by construction
    assert translate(['e_map', ['reverse', X], ['zip', X, X]]) is None    # row -> row: no e_mapi equivalent
    rows = {'zip add': ['e_mapn', ['add', ['d_head', X], ['d_last', X]], ['zip', X, ['reverse', X]]],
            'zip max': ['e_mapn', ['d_max', X], ['zip', ['d_tail', X], X]],
            'zip abs diff': ['e_mapn', ['abs', ['subtract', ['d_head', X], ['d_last', X]]], ['zip', X, ['d_nsort', X]]],
            'adjacent sum': ['e_mapn', ['sum', X], ['adjacent', X]],
            'zip filter': ['e_filter', ['d_gt', ['d_head', X], ['d_last', X]], ['zip', X, ['reverse', X]]],
            'nested': ['reverse', ['e_mapn', ['d_min', X], ['zip', ['e_scan0', ['sum', X], X], X]]]}
    rng = random.Random(3)
    xs = [[], [5], [-3, 7]] + [[rng.randint(-20, 40) for _ in range(rng.randint(0, 9))] for _ in range(200)]
    mism = 0
    for k, p in rows.items():
        t = translate(p)
        assert t is not None and not (set(calls(t)) & set(STAGE_ONLY)), (k, t)
        with S.stage_env('union'):
            orig = outputs(p, xs)
        with S.stage_env('store'):
            new = outputs(t, xs)
        mism += sum(a != b for a, b in zip(orig, new))
    assert mism == 0, mism
    print('store_gap check PASSED (scan/fold and pair-row translations exact incl. errors, empty and negative lists;',
          len(rows), 'row programs x', len(xs), 'inputs)')


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        check()
    else:
        main()
