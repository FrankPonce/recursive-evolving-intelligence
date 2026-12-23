"""CPS-FULL: REI's full ordinary solver on the concept-presentation tasks (ACQUIRE-1). CUSTODIAN ONLY. LABELLED
DIAGNOSTIC: development and spent material.

concept_screen.py tested deduce and probe-only extensions. This arm asks whether REI's WHOLE ordinary solve
(deduce -> bidir -> REI-best, the configured backend, deterministic work accounting) finds each concept when it is
presented alone, at 0.2x / 1x / 3x / 4x the ordinary 10-reference-second allowance (2 / 10 / 30 / 40 s; 4x = FIXEDx4).

The single-concept task is byte-identical to concept_screen.py's (same builder, same seed). It is solved from a real
captured REI state, by rei/intervene.branch (private copy, nothing learned, contamination checked, hidden cases judged
after the charged allowance and reported uncharged):
  --base family   (default) the earliest capture of the same family in its stream: the knowledge and context REI
                  actually had when the family was current
  --base first    the stream's first capture (session 0): nearly empty knowledge
Output per concept: for each scale, visible fit, hidden validity, charged units, contamination; joined with
concept_screen.jsonl by concept digest when present. Counts only (no code, values or labels).

    py -3.12 -I concept_screen_full.py A0_OUT --families FAMILY_JSON_DIR [--base family|first] [--scales 0.2,1,3,4]
                                       [--arm B0|B1|I1] [--tag TAG] [--workers 8] [--limit N]
    py -3.12 -I concept_screen_full.py --check CAPTURE.pkl.gz      (a fake concept on one captured state)
"""
import collections
import gzip
import json
import multiprocessing as mp
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as D  # noqa: E402
import analyst as A  # noqa: E402
import concept_screen as CS  # noqa: E402

SCALES = (0.2, 1.0, 3.0, 4.0)


def with_task(cap, task):
    t = {'id': 'CPS-FULL', 'level': 1, 'cases': task['cases'], 'hidden': task['hidden']}
    return dict(cap, task=pickle.dumps(t))


def arm_patches(arm):
    """LANG-2b Stage A arms (docs/research/lang-2b-prereg.md): B0 incumbent; B1 the strongest fixed schedule (DECOMPOSE);
    I1 incumbent + body induction (rei/induce.py)."""
    if arm == 'B0':
        return []
    if arm == 'B1':
        return D.patches(D.schedules()['DECOMPOSE'])
    if arm in ('I1',):
        from rei import deduce, induce
        return [(deduce, 'INDUCE', induce.Inducer(arm))]
    raise ValueError(arm)


def solve_scales(cap, scales, arm='B0'):
    from rei import intervene as I
    out = {}
    for sc in scales:
        b = I.branch(cap, patches=arm_patches(arm), seconds_scale=sc)
        if b['program'] is not None and b.get('hidden_uncharged') is not True:
            raise RuntimeError('hidden evaluation was charged')
        out[str(sc)] = {'fit': b['program'] is not None, 'hidden_ok': bool(b.get('hidden_ok')),
                        'units': (b['solve'] or {}).get('units'), 'contaminated': b['contaminated'], 'via': b.get('via')}
        if out[str(sc)]['hidden_ok']:
            for later in scales[scales.index(sc) + 1:]:          # monotone reporting: a larger allowance is not re-run
                out[str(later)] = {'fit': True, 'hidden_ok': True, 'units': None, 'contaminated': False,
                                   'via': 'not run (solved at a smaller allowance)'}
            break
    return out


def one(args):
    fam_dir, family, label, digest, group, seed, cap_file, scales, arm = args
    try:
        srcs, _ = A.load_family(fam_dir, family)
        env = {}
        for s in srcs.values():
            exec(s, env)  # noqa: S102  (custodian-side author code)
        task = CS.make_task(env[label], seed)
        if task is None:
            return {'id': digest, 'group': group, 'note': 'could not build a task'}
        with gzip.open(cap_file, 'rb') as fh:
            cap = pickle.load(fh)
        return {'id': digest, 'group': group, 'arm': arm, 'scales': solve_scales(with_task(cap, task), scales, arm)}
    except BaseException:  # noqa: BLE001
        return {'id': digest, 'group': group, 'error': A.safe_error()}


def summarize(rs, scales, cps):
    ok = [r for r in rs if 'scales' in r]
    out = {'diagnostic': 'CPS-FULL: full ordinary solver on concept-presentation tasks (LABELLED DIAGNOSTIC)',
           'concepts': len(ok), 'errors': sum('error' in r for r in rs), 'not built': sum('note' in r for r in rs),
           'contaminated branches': sum(v['contaminated'] for r in ok for v in r['scales'].values())}
    for grp in ('never held', 'ever held'):
        g = [r for r in ok if r['group'] == grp]
        first = collections.Counter()
        for r in g:
            hit = next((sc for sc in scales if r['scales'].get(str(sc), {}).get('hidden_ok')), None)
            first[str(hit) if hit is not None else 'none'] += 1
        cum = {}
        run = 0
        for sc in scales:
            run += first.get(str(sc), 0); cum[f'hidden-valid by {sc}x'] = run
        none_cps = [r for r in g if cps.get(r['id']) == 'none']
        out[grp] = {'concepts': len(g), 'first allowance that solves (hidden-valid)': dict(first), 'cumulative': cum,
                    'visible fit, hidden wrong (largest allowance run)': sum(
                        any(v['fit'] and not v['hidden_ok'] for v in r['scales'].values()) and
                        not any(v['hidden_ok'] for v in r['scales'].values()) for r in g),
                    'CPS found nothing': len(none_cps),
                    'of these, full solver hidden-valid by allowance': {
                        str(sc): sum(r['scales'].get(str(sc), {}).get('hidden_ok', False) for r in none_cps) for sc in scales}}
    return out


def cps_reading(out):
    """digest -> 'deduce' | 'extension' | 'statistics' | 'none' from concept_screen.jsonl, if present."""
    p = Path(out) / 'concept_screen.jsonl'
    res = {}
    if not p.exists():
        return res
    for l in open(p, encoding='utf-8'):
        r = json.loads(l)
        if 'methods' not in r:
            continue
        h = lambda m: r['methods'].get(m) == 'hidden'  # noqa: E731
        res[r['id']] = ('deduce' if h('DEDUCE_2s') or h('DEDUCE_8s') else
                        'extension' if any(h(m) for m in ('E1', 'E2', 'E3', 'E4', 'E5')) else
                        'statistics' if h('S') else 'none')
    return res


def main():
    out = Path(sys.argv[1]).resolve()
    fam_dir = D.opt('--families')
    if not fam_dir:
        raise SystemExit('--families FAMILY_JSON_DIR is required (custodian path)')
    base = D.opt('--base', 'family')
    arm = D.opt('--arm', 'B0')
    scales = tuple(float(x) for x in D.opt('--scales', ','.join(map(str, SCALES))).split(','))
    groups = {}
    for l in open(out / 'acquirability.jsonl', encoding='utf-8'):
        r = json.loads(l)
        for e in r.get('concept_audit') or []:
            g = groups.setdefault(e['id'], {'family': r['meta']['family'], 'stream': r['meta']['stream'], 'held': False})
            g['held'] |= e['class'] == 'held'
    caps = [json.loads(l) for l in open(out / 'captures.jsonl', encoding='utf-8')]
    order = lambda c: (c['si'], c['capture_index'])  # noqa: E731
    first_of_stream = {s: min((c for c in caps if c['stream'] == s), key=order) for s in {c['stream'] for c in caps}}
    first_of_family = {}
    for c in sorted(caps, key=order):
        first_of_family.setdefault((c['stream'], c['family']), c)
    jobs = []
    for fam in sorted({g['family'] for g in groups.values()}):
        srcs, _ = A.load_family(fam_dir, fam)
        for label, src in sorted(srcs.items()):
            d = A.op_id(fam, label, src)
            if d not in groups:
                continue
            g = groups[d]
            c = first_of_family.get((g['stream'], fam)) if base == 'family' else first_of_stream[g['stream']]
            if c is None:
                continue
            jobs.append((fam_dir, fam, label, d, 'ever held' if g['held'] else 'never held', int(d[:8], 16),
                         D.resolve_cap(out, c['file']), scales, arm))
    if D.opt('--limit'):
        jobs = jobs[:int(D.opt('--limit'))]
    backend = json.loads((out / 'trunk_config.json').read_text())['cfg']['backend']
    tag = (base if arm == 'B0' else f'{base}_{arm}') + (f"_{D.opt('--tag')}" if D.opt('--tag') else '')
    path = out / f'concept_screen_full_{tag}.jsonl'
    res = []
    with mp.get_context('spawn').Pool(int(D.opt('--workers', 2)), initializer=D._init, initargs=(backend,)) as pool, \
            path.open('w', encoding='utf-8') as f:
        for r in pool.imap_unordered(one, jobs):
            f.write(json.dumps(r) + '\n'); f.flush(); res.append(r)
    summary = summarize(res, scales, cps_reading(out))
    summary.update({'base': base, 'arm': arm, 'scales': scales, 'backend': backend, 'matched concepts': len(jobs),
                    'concept digests in acquirability': len(groups)})
    (out / f'concept_screen_full_{tag}_summary.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def check(cap_file):
    D._init('native2')
    with gzip.open(cap_file, 'rb') as fh:
        cap = pickle.load(fh)
    easy = CS.make_task(lambda xs: [v * 3 + 1 for v in xs], 7)
    hard = CS.make_task(lambda xs: [((v * 7 + 3) % 11) ^ (i * 5) for i, v in enumerate(xs)], 7)
    r_easy = solve_scales(with_task(cap, easy), (0.2, 1.0))
    r_hard = solve_scales(with_task(cap, hard), (0.2,))
    assert r_easy['0.2']['hidden_ok'] and r_easy['1.0']['via'].startswith('not run'), r_easy
    assert not r_hard['0.2']['hidden_ok'] and not r_hard['0.2']['contaminated'], r_hard
    print('concept screen full check PASSED', json.dumps({'easy': r_easy, 'hard': r_hard}))


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        check(sys.argv[2])
    else:
        main()
