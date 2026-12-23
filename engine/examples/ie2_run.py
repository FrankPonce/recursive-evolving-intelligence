"""IE-2 (development experiment; design and readings in docs/INVENTION_ENGINE.md section 13, committed before the run).

Does a relation set the organism selects from its own probe experience, and do views taken from the representations it
adopted, improve later invention at matched work, beyond the generator the experience came from?

  phase 1  experience   n1 family-A environments, baseline channels + random candidates, probes -> rows
           REL1 = relation set selected by marginal utility over all pairs of base programs
  phase 2  discovery    n2 new family-A environments with REL1 in channel A -> adoptions (the genuine views) and more rows
           selected on ALL experience, same procedure, different pools:
             REL  base programs only          GEN  + views of the organism's own adoptions
             UNREL + views of codings of generated environments it never met (matched number and depth)
             RAND  + views of random candidates of the same depth          HAND + three hand-written views
           LR = logistic ranker on base relation gains (control)
  phase 3  test         new environments: family A, family B (primitives absent from all experience), depth 4,
                        human-authored DEV (bits, runs, perm, grid), controls (poly, null)
           arms FIXED, ALLPAIRS, REL, GEN, UNREL, RAND, HAND, LR; identical channels B and E, identical work in A, shared probes

  python examples/ie2_run.py OUT [--seed 21] [--workers 12] [--n1 8] [--n2 8] [--na 8] [--nb 8] [--nd 4] [--no-dev]
"""
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
import eh2a_lib as L  # noqa: E402
import ie_envs as IE  # noqa: E402
import ie_engine as G  # noqa: E402
import ie_run as RUN  # noqa: E402
import ie2_engine as E2  # noqa: E402
from eh2_oracle import organism  # noqa: E402

FAMILY_A = ('divmod', 'diff', 'fst', 'snd', 'swap')
in_a = lambda spec: all(s[0] in FAMILY_A for s in spec)
in_b = lambda spec: any(s[0] not in FAMILY_A for s in spec)
DEV = ('bits', 'runs', 'perm', 'grid'); CONTROLS = ('poly', 'null')


def stream(seed, n, **kw):
    out, k = [], 0
    while len(out) < n and k < 40 * n + 40:
        e = IE.make(seed, k, **kw); k += 1
        if e: out.append(e)
    return out


def rows_of(results, gg):
    """Selection rows: probed candidates with their probe utility, and background candidates with utility 0."""
    gains = {e: g for e, g, _, _, _ in gg}; bg = {e: b for e, _, _, b, _ in gg}; rows = []
    for r in results:
        e = r['env']
        for cid, p in r['probes'].items():
            if p['utility'] is not None and cid in gains[e]: rows.append({'env': e, 'cid': cid, 'y': p['utility'], 'g': gains[e][cid]})
        rows += [{'env': e, 'cid': cid, 'y': 0, 'bg': True, 'g': gains[e][cid]} for cid in bg[e] if cid in gains[e]]
    return rows


def group_summary(res, arms):
    truth = [r for r in res if r['true']]; out = {'environments': len(res), 'with_constructible_truth': len(truth), 'unseen_tasks': sum(r['unseen']['tasks'] for r in res),
                                                   'RAW': sum(r['unseen']['RAW'] for r in res), 'ORACLE': sum(r['unseen']['ORACLE'] or 0 for r in res if r['unseen']['ORACLE'] is not None),
                                                   'truth_in_baseline_or_explore_slots': sum(r['true']['cid'] in r['arms'][arms[0]]['slots']['B'] + r['arms'][arms[0]]['slots']['E'] for r in truth), 'arms': {}}
    for a in arms:
        x = [r['arms'][a] for r in res]; t = [r['arms'][a] for r in truth]
        out['arms'][a] = {'truth_in_slots': sum(v['true_in_slots'] for v in t), 'truth_top_a': sum(v['true_top_a'] for v in t), 'truth_in_a_slots': sum(v['true_in_a_slots'] for v in t), 'truth_scored_in_a': sum(v['true_scored_a'] for v in t),
                          'mean_scored_in_a': round(sum(v['scored_a'] for v in x) / max(1, len(x))), 'adopted': sum(v['adopted'] is not None for v in x),
                          'adopted_is_true': sum(bool(v['adopted'] and v['adopted']['is_true']) for v in x), 'unseen_valid': sum(r['unseen'][a] for r in res),
                          'by_env': {r['env']: {'in_slots': r['arms'][a]['true_in_slots'], 'rank_a': r['arms'][a]['true_rank_a'], 'unseen': r['unseen'][a],
                                                'adopted': (r['arms'][a]['adopted'] or {}).get('text')} for r in res}}
    return out


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True); seed = int(opt('--seed', 21)); workers = int(opt('--workers', 12))
    n1, n2, na, nb, nd = (int(opt(k, d)) for k, d in (('--n1', 8), ('--n2', 8), ('--na', 8), ('--nb', 8), ('--nd', 4)))
    if (out / 'summary.json').exists(): raise SystemExit('refusing to overwrite an existing run')
    pulsar.profile('accelerated'); L.install_null(); org = organism(out); t0 = time.perf_counter()
    fa = stream(seed, n1 + n2 + na, keep=in_a, tag='a'); fb = stream(seed, nb, keep=in_b, tag='b'); fd = stream(seed, nd, tag='d', depths=(4,), max_depth=4) if nd else []
    unrel = stream(seed + 1000, 24, keep=in_a, tag='u')
    spec = {e['name']: e for e in fa + fb + fd}; dev = [] if '--no-dev' in argv else list(DEV + CONTROLS)
    for e in dev: spec[e] = None
    groups = {'phase1': [e['name'] for e in fa[:n1]], 'phase2': [e['name'] for e in fa[n1:n1 + n2]], 'test_A': [e['name'] for e in fa[n1 + n2:]],
              'test_B': [e['name'] for e in fb], 'test_D': [e['name'] for e in fd], 'test_DEV': [e for e in dev if e in DEV], 'controls': [e for e in dev if e in CONTROLS]}
    with Pool(workers) as p: tk = p.map(RUN.task_job, [(e, s, seed) for e, s in spec.items()], chunksize=1)
    acq = {e: a for e, a, _, _ in tk}; ev = {e: v for e, _, v, _ in tk}
    (out / 'environments.json').write_text(json.dumps({'specs': [s for s in spec.values() if s], 'groups': groups, 'family_A': FAMILY_A, 'unrelated_codings': unrel}, indent=1), encoding='utf-8')
    (out / 'tasks.json').write_text(json.dumps({'acquisition': acq, 'evaluation': ev}), encoding='utf-8')
    job = lambda e, arms, mode: (e, spec[e], acq[e], ev[e], org, arms, seed, mode)
    gjob = lambda results, views: [(r['env'], spec[r['env']], acq[r['env']], seed, views, sorted(i for i, p in r['probes'].items() if p['utility'] is not None)) for r in results]
    mechs = []; log = lambda *a: print(*a, flush=True)

    with Pool(workers) as p:
        # ---- phase 1
        r1 = p.map(E2.env_job, [job(e, {'FIXED': {'set': 'diag'}}, 'experience') for e in groups['phase1']], chunksize=1)
        g1 = p.map(E2.gain_job, gjob(r1, []), chunksize=1); nbase = g1[0][2]; rows1 = rows_of(r1, g1); acq_work = {'REL1': sum(x[4] for x in g1)}
        rel1, tr1 = E2.select(rows1, nbase); m1 = G.mechanism('relation-set', {'relations': rel1, 'views': []}, 'acquired', 1, [r['env'] for r in r1], 'REL1: marginal-utility selection on phase-1 probes')
        mechs.append(dict(m1, selection=tr1)); log('phase 1:', len(rows1), 'rows,', tr1['positives'], 'positive; REL1', len(rel1), 'relations, value', tr1['value'], 'cost', tr1['cost'])
        # ---- phase 2
        r2 = p.map(E2.env_job, [job(e, {'FIXED': {'set': 'diag'}, 'REL1': m1['body']}, 'experience') for e in groups['phase2']], chunksize=1)
        adopted = [r['arms']['REL1']['adopted'] for r in r2 if r['arms']['REL1']['adopted']]; seen = set(); gen, rnd = [], []
        for a in adopted:
            k = json.dumps(a['spec'])
            if k not in seen: seen.add(k); gen.append(a['spec']); rnd.append(a['random_same_depth'])
        un = []
        for s in gen:                                               # unrelated codings matched in depth, in stream order
            c = next((u for u in unrel if u['coding_depth'] == len(s) and u['coding'] not in un), None) or next(u for u in unrel if u['coding'] not in un)
            un.append(c['coding'])
        pools = {'REL': [], 'GEN': E2.views_of(gen, 'g'), 'UNREL': E2.views_of(un, 'u'), 'RAND': E2.views_of([s for s in rnd if s], 'r'), 'HAND': E2.hand_views()}
        log('phase 2:', len(adopted), 'adoptions,', len(gen), 'distinct;', {k: len(v) for k, v in pools.items()})
        arms = {'FIXED': {'set': 'diag'}, 'ALLPAIRS': {'set': 'all'}}; exp = r1 + r2; base_rows = None
        for name, views in pools.items():
            gg = p.map(E2.gain_job, gjob(exp, views), chunksize=1); rows = rows_of(exp, gg); acq_work[name] = sum(x[4] for x in gg)
            if name == 'REL': base_rows = rows
            H, tr = E2.select(rows, nbase); used = {k.split('|')[0].partition('/')[2] for k in H}
            body = {'relations': H, 'views': [{k: v for k, v in w.items() if k != 'fn'} for w in views if w['id'] in used]}
            origin = {'REL': 'acquired', 'GEN': 'acquired'}.get(name, 'control')
            m = G.mechanism('relation-set', body, origin, 2, [r['env'] for r in exp], f'{name}: marginal-utility selection on all experience; view pool = {name}')
            mechs.append(dict(m, arm=name, selection=tr, view_relations=sum(not k.startswith('base|') for k in H), selection_work_units=acq_work[name])); arms[name] = body
            log(' ', name, len(H), 'relations,', mechs[-1]['view_relations'], 'through views; value', tr['value'], 'cost', tr['cost'], 'pool', tr['pool'])
        lr = E2.fit_ranker(base_rows)
        if lr: arms['LR'] = {'logit': lr}; mechs.append({'arm': 'LR', 'kind': 'ranker-weights', 'body': lr, 'provenance': {'origin': 'control (human-written learner, fitted parameters)'}})
        (out / 'mechanisms.json').write_text(json.dumps({'mechanisms': mechs, 'views': {'genuine': gen, 'unrelated': un, 'random': rnd}, 'adoptions_phase2': adopted}, indent=1), encoding='utf-8')
        (out / 'experience.json').write_text(json.dumps({'phase1': r1, 'phase2': r2}), encoding='utf-8')
        # ---- phase 3
        test = [e for g in ('test_A', 'test_B', 'test_D', 'test_DEV', 'controls') for e in groups[g]]
        r3 = p.map(E2.env_job, [job(e, arms, 'test') for e in test], chunksize=1)
    (out / 'test.json').write_text(json.dumps(r3), encoding='utf-8'); names = list(arms); by = {r['env']: r for r in r3}
    summ = {g: group_summary([by[e] for e in groups[g]], names) for g in ('test_A', 'test_B', 'test_D', 'test_DEV', 'controls') if groups[g]}
    summ['all_with_truth'] = group_summary([r for r in r3 if r['true']], names)
    summ['phase2'] = {'adoptions_REL1': len(adopted), 'adoptions_FIXED': sum(r['arms']['FIXED']['adopted'] is not None for r in r2),
                      'truth_in_slots': {a: sum(r['arms'][a]['true_in_slots'] for r in r2 if r['true']) for a in ('FIXED', 'REL1')}}
    (out / 'summary.json').write_text(json.dumps({'status': 'development experiment; not a confirmation', 'slots': {'B': E2.KB, 'A': E2.KA, 'E': E2.KE, 'R_experience_only': E2.KR},
                                                  'selection': {'lambda': E2.LAMBDA, 'cap': E2.CAP, 'pool': E2.POOL}, 'summary': summ, 'wall': round(time.perf_counter() - t0, 1),
                                                  'cpu_env_jobs': round(sum(r['cpu'] for r in r1 + r2 + r3), 1), 'stamp': pulsar.stamp(seed, 0)}, indent=1), encoding='utf-8')
    for g, s in summ.items():
        if g == 'phase2': continue
        log(g, 'envs', s['environments'], 'truth', s['with_constructible_truth'], 'in B/E slots', s['truth_in_baseline_or_explore_slots'], '| RAW', s['RAW'], 'ORACLE', s['ORACLE'], 'of', s['unseen_tasks'])
        for a, v in s['arms'].items(): log('   ', a.ljust(9), 'truth in slots', v['truth_in_slots'], 'top of A', v['truth_top_a'], '(A slots:', v['truth_in_a_slots'], ') adopted', v['adopted'], 'true', v['adopted_is_true'], 'unseen', v['unseen_valid'], 'scored', v['mean_scored_in_a'])


if __name__ == '__main__':
    main(sys.argv)
