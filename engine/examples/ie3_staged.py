"""STAGED-1 (docs/INVENTION_ENGINE.md section 17.7): the staged screen end to end, on FRESH environments.

RECOG-0 chose the screen on IE-2's 24 environments with oracle labels, so those cannot test it. Here a new seed of
IE-2's generator gives 8 environments of family A, 8 of family B and 4 of depth 4, with tasks drawn as in IE-2.
IE-2's organism, constructor, probes, adoption rule and evaluation are unchanged (examples/ie2_engine.env_job); only
the order of channel A differs between arms, and probes are shared inside an environment:
    FIXED        channel A follows the two IE-1 tests (IE-2's FIXED arm)
    STAGED-60    channel A = the top 60 candidates by the two tests, re-ordered by deeper explanation evidence (x12 of
    STAGED-220   examples/ie3_recog.py: every pair of level-1 programs across input and output, and level-2 programs
                 and level-1 programs on pair lists as explanations), read from one execution table on all tasks
The four human-authored environments run too, with IE-2's recorded tasks; they are development material and are
reported separately. Engineering, credited to no acquisition. Timed probes: compare arms inside this run only.

  python examples/ie3_staged.py OUT [--seed 31] [--workers 12] [--only env,env]
"""
import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
import eh2a_lib as L  # noqa: E402
import eh2a1_build as B  # noqa: E402
import ie2_table as T  # noqa: E402
from ie3_shapes import HUMAN  # noqa: E402

ARMS = {'FIXED': {'set': 'diag'}, 'STAGED-60': {'staged': 60}, 'STAGED-220': {'staged': 220}}
_DEEP = {}


def _deep(base):
    if 'fam' not in _DEEP:
        l2, _ = T.enumerate_programs('L', 2); p1, _ = T.enumerate_programs('P', 1); deep = l2 + [p for p in p1 if p['id'] not in {q['id'] for q in l2}]
        left1 = base + [T.IDENT]; left2 = deep + [T.IDENT]
        _DEEP['fam'] = {'x1': (left1, left1), 'x2': (left2, left2)}
        _DEEP['pairs'] = {'x1': {(p['id'], q['id']) for p in left1 for q in left1}, 'x2': {(p['id'], p['id']) for p in deep} | {(p['id'], 'id') for p in deep}}
    return _DEEP['fam'], _DEEP['pairs']


def staged_channel(original):
    def channel_a(ctx, base, body, b_order, budget):
        if 'staged' not in body: return original(ctx, base, body, b_order, budget)
        fam, pairs = _deep(base); w0 = T.work(); raw = T.counts(ctx['tasks'], lambda x: x, fam, pairs); s = {}; pos = {c: i for i, c in enumerate(b_order)}
        for cid in b_order[:body['staged']]:
            cn = T.counts(ctx['tasks'], (lambda x, sp=ctx['by'][cid]['spec']: B.encode(sp, x)), fam, pairs)
            if cn is not None: s[cid] = sum(T.gains(cn, raw).values())
        return sorted(s, key=lambda i: (-s[i], pos[i])), s, T.work() - w0, {}
    return channel_a


def job(a):
    import ie2_engine as E2
    if not getattr(E2, '_staged_installed', False): E2.channel_a = staged_channel(E2.channel_a); E2._staged_installed = True
    out = E2.env_job(a); r = {'env': out['env'], 'candidates': out['candidates'], 'reference_constructed': out['true'] is not None,
                              'reference_depth': (out['true'] or {}).get('depth'), 'rank_two_tests': out['true_rank_b'], 'work_two_tests': out['work_b'],
                              'unseen': out['unseen'], 'cpu': out['cpu'], 'cpu_screen': out['cpu_screen'], 'probed': len(out['probes']), 'arms': {}}
    for n, v in out['arms'].items():
        ad = v['adopted']
        r['arms'][n] = {'in_slots': v['true_in_slots'], 'rank_a': v['true_rank_a'], 'work_a': v['work_a'], 'scored_a': v['scored_a'],
                        'adopted': None if ad is None else {'text': ad['text'], 'is_reference': ad['is_true'], 'median': ad['second_stage']['median']}}
    return r


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--seed', type=int, default=31); ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--only', default=None); ap.add_argument('--ie2', default='results/ie2-2026-12-04')
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    import ie2_run as R2
    import ie_run as RUN
    from eh2_oracle import organism
    pulsar.profile('accelerated'); L.install_null(); org = organism(out); seed = a.seed; t0 = time.perf_counter()
    fa = R2.stream(seed, 8, keep=R2.in_a, tag='a'); fb = R2.stream(seed, 8, keep=R2.in_b, tag='b'); fd = R2.stream(seed, 4, tag='d', depths=(4,), max_depth=4)
    spec = {e['name']: e for e in fa + fb + fd}
    groups = {'family A': [e['name'] for e in fa], 'family B': [e['name'] for e in fb], 'depth 4': [e['name'] for e in fd], 'human-authored (development)': list(HUMAN)}
    fresh = [n for g in ('family A', 'family B', 'depth 4') for n in groups[g]]; names = fresh + list(HUMAN)
    if a.only: names = [n for n in names if n in a.only.split(',')]
    old = json.loads((ROOT / a.ie2 / 'tasks.json').read_text())
    with Pool(a.workers) as p: tk = p.map(RUN.task_job, [(n, spec[n], seed) for n in names if n in spec], chunksize=1)
    acq = {e: x for e, x, _, _ in tk}; ev = {e: v for e, _, v, _ in tk}
    for n in names:
        if n in HUMAN: acq[n] = old['acquisition'][n]; ev[n] = old['evaluation'][n]
    (out / 'environments.json').write_text(json.dumps({'seed': seed, 'specs': [spec[n] for n in names if n in spec], 'groups': groups}, indent=1))
    (out / 'tasks.json').write_text(json.dumps({'acquisition': acq, 'evaluation': ev}))
    with Pool(a.workers) as p: rows = p.map(job, [(n, spec.get(n), acq[n], ev[n], org, ARMS, seed, 'test') for n in names], chunksize=1)
    by = {r['env']: r for r in rows}

    def tally(ns):
        rs = [by[n] for n in ns if n in by]; o = {'environments': len(rs), 'reference_constructed': sum(r['reference_constructed'] for r in rs),
                                                  'unseen_tasks': sum(r['unseen']['tasks'] for r in rs), 'RAW': sum(r['unseen']['RAW'] for r in rs),
                                                  'ORACLE': sum(r['unseen']['ORACLE'] or 0 for r in rs), 'arms': {}}
        for n in ARMS:
            o['arms'][n] = {'reference_in_slots': sum(r['arms'][n]['in_slots'] for r in rs), 'adopted': sum(r['arms'][n]['adopted'] is not None for r in rs),
                            'adopted_reference': sum(bool(r['arms'][n]['adopted'] and r['arms'][n]['adopted']['is_reference']) for r in rs),
                            'unseen': sum(r['unseen'][n] for r in rs), 'screen_work_a': sum(r['arms'][n]['work_a'] for r in rs)}
        o['work_two_tests'] = sum(r['work_two_tests'] for r in rs)
        return o
    summ = {'fresh': tally(fresh), 'by_group': {g: tally(ns) for g, ns in groups.items()}, 'paired_vs_FIXED': {}}
    F = [n for n in fresh if n in by]
    for n in ('STAGED-60', 'STAGED-220'):
        d = {e: by[e]['unseen'][n] - by[e]['unseen']['FIXED'] for e in F}
        summ['paired_vs_FIXED'][n] = {'unseen_difference': sum(d.values()), 'better': {e: v for e, v in d.items() if v > 0}, 'worse': {e: v for e, v in d.items() if v < 0},
                                      'slots_gained': sorted(e for e in F if by[e]['arms'][n]['in_slots'] and not by[e]['arms']['FIXED']['in_slots']),
                                      'slots_lost': sorted(e for e in F if by[e]['arms']['FIXED']['in_slots'] and not by[e]['arms'][n]['in_slots'])}
    p220 = summ['paired_vs_FIXED']['STAGED-220']
    summ['readings'] = {'1_reference_in_slots': {'gained': len(p220['slots_gained']), 'lost': len(p220['slots_lost']), 'rule': 'at least 4 more than FIXED (net)',
                                                 'holds': len(p220['slots_gained']) - len(p220['slots_lost']) >= 4},
                        '2_unseen_tasks': {'difference': p220['unseen_difference'], 'environments_losing_2_or_more': [e for e, v in p220['worse'].items() if v <= -2],
                                           'rule': 'at least 8 more than FIXED and no environment losing 2 or more',
                                           'holds': p220['unseen_difference'] >= 8 and not any(v <= -2 for v in p220['worse'].values())}}
    (out / 'rows.json').write_text(json.dumps(rows, indent=1))
    (out / 'summary.json').write_text(json.dumps({'status': 'STAGED-1: timed probes, fresh generated environments; development only', 'seed': seed, 'wall': round(time.perf_counter() - t0, 1),
                                                   'cpu_jobs': round(sum(r['cpu'] for r in rows), 1), 'summary': summ, 'stamp': pulsar.stamp(seed, 0)}, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
