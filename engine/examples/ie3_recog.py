"""RECOG-0 (docs/INVENTION_ENGINE.md section 17): where is the evidence that a representation explains the tasks,
and can it be had cheaply enough to decide what gets probed? Oracle-labelled, deterministic diagnostic on IE-2's 24
recorded test environments (development data). Nothing is probed or timed; work is counted in table units.

IE-2's FIXED screening is reproduced exactly (its constructor, the two IE-1 tests on 2 tasks for every candidate, the
8 + 8 + 4 probe slots). Three questions:

  1 staged explanation   Take the top K candidates by the two tests and re-order them by DEEPER explanation evidence,
                         computed on all acquisition tasks from one execution table:
                           x1   every pair of level-1 programs:  p(E(x)) = q(E(y))
                           x2   level-2 programs (and level-1 programs on pair lists) as explanations:
                                q(E(x)) = E(y)  and  q(E(x)) = q(E(y))
                         Is the reference then among the 20 probe slots? At what work?
  2 blind spots          The same evidence computed for EVERY candidate: where does the reference rank when cost is
                         ignored? (A ceiling for this kind of evidence.)
  3 path signal          For each proper prefix of the reference encoding that exists as a candidate: how does the
                         PARTIAL encoding rank among candidates of its own depth? If prefixes do not stand out, evidence
                         of this kind cannot guide construction step by step, whatever the search.

  python examples/ie3_recog.py results/ie2-2026-12-04 OUT [--workers 12] [--only env,env]
"""
import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo import witnesses as W  # noqa: E402
import eh2a_lib as L  # noqa: E402
import eh2a1_build as B  # noqa: E402
import ie2_table as T  # noqa: E402
from ie3_shapes import HUMAN  # noqa: E402

SEED = 21; KS = (60, 220); VARIANTS = ('x1', 'x2', 'x12')


def job(a):
    env, spec, acq = a
    import ie2_engine as E2
    import ie_run as RUN
    RUN._setup(spec); ctx = E2.context(env, acq, SEED); cands = ctx['cands']; true = (ctx['true'] or {}).get('cid')
    out = {'env': env, 'candidates': len(cands), 'reference': true, 'reference_depth': (ctx['true'] or {}).get('depth')}
    with W.substrate():
        b1, _ = T.enumerate_programs('L', 1); b_order, b_score, wb = E2.channel_b(ctx, b1); pos = {c: i for i, c in enumerate(b_order)}
        fixed = E2.slots(b_order, [], cands); chosen = [i for ch in ('B', 'A', 'E') for i in fixed[ch]]
        out.update(work_two_tests=wb, rank_two_tests=pos.get(true), in_fixed_slots=true in chosen)
        l2, _ = T.enumerate_programs('L', 2); p1, _ = T.enumerate_programs('P', 1); deep = l2 + [p for p in p1 if p['id'] not in {q['id'] for q in l2}]
        left1 = b1 + [T.IDENT]; left2 = deep + [T.IDENT]
        fam = {'x1': (left1, left1), 'x2': (left2, left2)}
        pairs = {'x1': {(p['id'], q['id']) for p in left1 for q in left1}, 'x2': {(p['id'], p['id']) for p in deep} | {(p['id'], 'id') for p in deep}}
        out['programs'] = {'level1': len(b1), 'deep': len(deep)}
        raw = T.counts(ctx['tasks'], lambda x: x, fam, pairs); score = {}; work = {}
        for c in cands:
            w0 = T.work(); cn = T.counts(ctx['tasks'], (lambda x, s=c['spec']: B.encode(s, x)), fam, pairs); work[c['cid']] = T.work() - w0
            if cn is None: continue
            g = T.gains(cn, raw); s1 = sum(v for k, v in g.items() if k[0] == 'x1'); s2 = sum(v for k, v in g.items() if k[0] == 'x2')
            score[c['cid']] = {'x1': s1, 'x2': s2, 'x12': s1 + s2}
    order = lambda v, ids: sorted((i for i in ids if i in score), key=lambda i: (-score[i][v], pos[i]))
    out['work_deep_all_candidates'] = sum(work.values()); out['staged'] = {}; out['unrestricted_rank'] = {}
    for v in VARIANTS:
        full = order(v, b_order); out['unrestricted_rank'][v] = full.index(true) if true in full else None
        for K in KS:
            short = b_order[:K]; a_order = order(v, short); sl = E2.slots(b_order, a_order, cands); ch = [i for k in ('B', 'A', 'E') for i in sl[k]]
            out['staged'][f'{v}|{K}'] = {'reference_in_shortlist': true in short, 'reference_rank_in_shortlist': a_order.index(true) if true in a_order else None,
                                        'in_slots': true in ch, 'work': sum(work.get(i, 0) for i in short), 'slots_changed': len(set(ch) - set(chosen))}
    # 3: do partial encodings on the way to the reference stand out among candidates of their own depth?
    out['path'] = []
    if true:
        ref = ctx['by'][true]['spec']; by_spec = {json.dumps(c['spec']): c for c in cands}
        for k in range(1, len(ref)):
            c = by_spec.get(json.dumps(ref[:k])); rec = {'steps': k, 'of': len(ref), 'is_candidate': c is not None}
            if c is not None and c['cid'] in score:
                same = [x['cid'] for x in cands if x['depth'] == c['depth'] and x['cid'] in score]; rec['same_depth'] = len(same)
                for v in ('x12',): rec[f'rank_{v}'] = sorted(same, key=lambda i: (-score[i][v], pos[i])).index(c['cid'])
                rec['rank_two_tests'] = sorted(same, key=lambda i: pos[i]).index(c['cid']); rec['score_x12'] = score[c['cid']]['x12']
            out['path'].append(rec)
        out['reference_score'] = score.get(true); out['best_score'] = {v: max(s[v] for s in score.values()) for v in VARIANTS}
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('ie2'); ap.add_argument('out'); ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--only', default=None); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    pulsar.profile('accelerated'); L.install_null(); d = Path(a.ie2)
    E = json.loads((d / 'environments.json').read_text()); Tk = json.loads((d / 'tasks.json').read_text())['acquisition']
    specs = {s['name']: s for s in E['specs']}; G = E['groups']
    names = G['test_A'] + G['test_B'] + G['test_D'] + list(HUMAN)
    if a.only: names = [n for n in names if n in a.only.split(',')]
    with Pool(a.workers) as pool: rows = pool.map(job, [(n, specs.get(n), Tk[n]) for n in names], chunksize=1)
    have = [r for r in rows if r['reference']]
    probed = [r['env'] for r in have if r['in_fixed_slots']]
    near = [r['env'] for r in have if not r['in_fixed_slots'] and r['rank_two_tests'] is not None and r['rank_two_tests'] < max(KS)]
    blind = [r['env'] for r in have if not r['in_fixed_slots'] and r['env'] not in near]
    by = {r['env']: r for r in rows}; summ = {'reference_constructed': len(have), 'in_fixed_slots': probed, 'near_misses': near, 'blind_spots': blind, 'staged': {}}
    for v in VARIANTS:
        for K in KS:
            k = f'{v}|{K}'
            summ['staged'][k] = {'in_slots': sum(r['staged'][k]['in_slots'] for r in have), 'near_recovered': [n for n in near if by[n]['staged'][k]['in_slots']],
                                 'probed_lost': [n for n in probed if not by[n]['staged'][k]['in_slots']],
                                 'blind_recovered': [n for n in blind if by[n]['staged'][k]['in_slots']],
                                 'mean_work': round(sum(r['staged'][k]['work'] for r in rows) / len(rows)),
                                 'work_relative_to_two_tests': round(sum(r['staged'][k]['work'] for r in rows) / max(1, sum(r['work_two_tests'] for r in rows)), 2)}
    summ['unrestricted'] = {v: {'reference_first': sum(r['unrestricted_rank'][v] == 0 for r in have), 'reference_in_top_20': sum((r['unrestricted_rank'][v] or 10 ** 9) < 20 or r['unrestricted_rank'][v] == 0 for r in have),
                                'blind_spot_ranks': {n: by[n]['unrestricted_rank'][v] for n in blind}} for v in VARIANTS}
    summ['two_tests_rank'] = {r['env']: r['rank_two_tests'] for r in have}
    pre = [(r['env'], p) for r in have for p in r['path'] if p.get('same_depth')]
    top = lambda p, key: p[key] < max(1, 0.2 * p['same_depth'])
    refs = {r['env'] for r in have if any(p.get('same_depth') for p in r['path'])}
    summ['path_signal'] = {'prefixes_scored': len(pre), 'prefixes_that_are_not_candidates': sum(not p['is_candidate'] for r in have for p in r['path']),
                           'in_top_fifth_of_their_depth_by_deep_evidence': sum(top(p, 'rank_x12') for _, p in pre),
                           'in_top_fifth_by_two_tests': sum(top(p, 'rank_two_tests') for _, p in pre),
                           'references_with_prefixes': len(refs),
                           'references_whose_every_prefix_is_in_the_top_fifth': sum(all(top(p, 'rank_x12') for p in by[n]['path'] if p.get('same_depth')) and all(p['is_candidate'] for p in by[n]['path']) for n in refs)}
    (out / 'rows.json').write_text(json.dumps(rows, indent=1))
    (out / 'summary.json').write_text(json.dumps({'status': 'RECOG-0: oracle-labelled deterministic diagnostic on recorded development environments', 'ie2': str(a.ie2),
                                                   'environments': names, 'shortlists': list(KS), 'summary': summ, 'stamp': pulsar.stamp(SEED, 0)}, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
