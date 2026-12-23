"""Invention Engine v0: three-phase developmental experiment (docs/INVENTION_ENGINE.md "IE-1"). Development only.
No EH2 seed-2/3 material and no sealed task is touched: procedural environments (examples/ie_envs.py) and, in phase 3,
the DEV part of the EH2 pools.

  phase 1  (generation 0 -> 1)  the organism holds a GRAMMAR of search policies and no knowledge of which is good. It
           runs budgeted invention sessions and eliminates half of the policies after each environment. The survivor
           is M1, an acquired search policy. A linear ranker (LR) is fitted to the same phase's probe memory.
  phase 2  (generation 1 -> 2)  new environments, equal CPU budget per session:
             M1        the acquired policy
             RANDPOL   the counterfactual: the same grammar, no acquired preference (a seeded random policy)
             ENUM      enumeration order (the organism before this engine; EH2-A1 as committed)
             LR        the fitted linear ranker (statistical alternative; human-written learner, acquired parameters)
             ORACLE-FIRST  labelled ceiling: the true encoding is probed first
           Adopted representations are M2. From each lineage's own adoptions a construction prior is derived:
           PRIOR_A from M1's adoptions, PRIOR_B from RANDPOL's.
  phase 3  (generation 2 -> 3)  new procedural environments and the six EH2 DEV environments, at the budget and at
           half of it:  A = M1 + PRIOR_A,  B = M1 + PRIOR_B (deprived of M1 during phase 2),  A0 = M1 alone,  ENUM.
  evaluation  after phases 2 and 3: unseen tasks, 3 s, RAW / each arm's adopted representation / ORACLE, one shuffled
           pool per phase. An arm that adopted nothing IS raw search, and arms with the same adopted spec share a row.

  python examples/ie_run.py OUT [--seed 11] [--workers 12] [--budget 150] [--n1 4] [--n2 8] [--n3 8]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
import eh2_envs as V  # noqa: E402
import eh2_pool as P  # noqa: E402
import eh2a_lib as L  # noqa: E402
import eh2a1_build as C  # noqa: E402
import eh2a_run as R  # noqa: E402
import ie_envs as IE  # noqa: E402
import ie_engine as G  # noqa: E402
from eh2_oracle import organism  # noqa: E402

N_ACQ, N_EVAL, T_EVAL = 6, 6, 3.0
EH2 = ('bits', 'runs', 'poly', 'perm', 'grid', 'null')


def _setup(spec):
    pulsar.profile('accelerated'); L.install_null()
    if spec: IE.install(spec)


def task_job(a):
    env, spec, seed = a; _setup(spec); entries, counts = P.pool(env)
    if spec is None: entries = [o for o in entries if o['part'] == 'dev']
    acq, _ = P.draw(env, entries, N_ACQ, seed, 'a'); ev, _ = P.draw(env, entries, N_EVAL, seed + 1, 'e', exclude={t['sig'] for t in acq})
    return env, acq, ev, counts['distinct_behaviours']


def session_job(a):
    sid, env, spec, tasks, org, mech, budget, seed, oracle_first, meta = a; _setup(spec); t0 = time.perf_counter()
    r = G.session(env, tasks, org, mech, budget, seed, oracle_first=oracle_first); r['wall_seconds'] = round(time.perf_counter() - t0, 1)
    r.update(id=sid, **meta); return r


def eval_job(a):
    key, task, org, how, spec = a; _setup(spec); L.warm(); t0 = time.perf_counter(); c0 = time.process_time()
    if how is None:
        p = L.reason_raw(org, task['cases'], T_EVAL); fn = L.raw_fn(p) if p is not None else None; used = 'raw'
    else:
        if 'spec' in how: rep = C.rebuild(how['spec'], 'adopted')
        elif 'inv' in how:
            S = how['inv']; rep = L.Rep('oracle', lambda x: C.decode(S, x), lambda z: C.encode(S, z), V._ints, 'integer lists', 'oracle'); rep.cid = 'oracle'
        else: rep = R.lib()[how['lib']]
        fn, used = L.deploy(org, task, [rep], T_EVAL)
    w = time.perf_counter() - t0; late = fn is not None and w > T_EVAL * (1 + L.LATE_TOLERANCE)
    if late: fn = None
    return {'key': key, 'task': task['id'], 'env': task['env'], 'level': task['level'], 'valid': fn is not None and L.fits(fn, task['hidden']),
            'answered': fn is not None, 'late': late, 'used': used, 'wall': round(w, 3), 'cpu': round(time.process_time() - c0, 3)}


def run_sessions(jobs, workers, mem):
    random.Random(len(jobs)).shuffle(jobs)
    with Pool(workers) as p: out = p.map(session_job, jobs, chunksize=1)
    with open(mem, 'a', encoding='utf-8') as f:
        for r in out: f.write(json.dumps(r) + '\n')
    return out


def evaluate(recs, envs, ev, org, workers, arms, phase):
    """Unseen tasks: RAW, ORACLE, and each distinct adopted spec. Returns rows per (env, arm, budget tag)."""
    lab = L.labels(R.lib().values()); by_name = {v['name']: c for c, v in lab.items()}; jobs, how = [], {}
    for env, spec in envs:
        how[(env, 'RAW')] = None
        how[(env, 'ORACLE')] = {'inv': spec['coding']} if spec else (None if env == 'null' else {'lib': by_name[f'oracle:{env}']})
        for r in recs:
            if r['env'] == env: how[(env, r['arm'] + r['tag'])] = {'spec': r['adopted']['spec']} if r['adopted'] else None
    distinct = {}
    for (env, arm), h in how.items(): distinct.setdefault((env, json.dumps(h, sort_keys=True)), h)
    for (env, hk), h in distinct.items():
        spec = dict(envs)[env]; jobs += [((env, hk), t, org, h, spec) for t in ev[env]]
    random.Random(phase).shuffle(jobs)
    with Pool(workers) as p: rows = p.map(eval_job, jobs, chunksize=1)
    got = {}
    for r in rows: got.setdefault(tuple(r['key']), []).append(r)
    table = {}
    for (env, arm), h in how.items():
        rs = got[(env, json.dumps(h, sort_keys=True))]; table.setdefault(arm, {})[env] = sum(r['valid'] for r in rs)
    return table, rows


def arm_summary(recs, arm, tag, table, envs):
    rs = [r for r in recs if r['arm'] == arm and r['tag'] == tag]; ad = [r for r in rs if r['adopted']]; names = [e for e, _ in envs]
    reach = [r for r in rs if r['label']['true_cid']]
    return {'sessions': len(rs), 'adopted': len(ad), 'adopted_is_true_encoding': sum(r['label']['adopted_is_true'] for r in rs),
            'true_encoding_probed': sum(r['label']['true_probed'] for r in rs), 'environments_with_constructible_truth': len(reach),
            'adopted_depths': sorted(r['adopted']['depth'] for r in ad), 'mean_cpu_to_adopted': round(sum(r['adopted']['cpu_at_probe'] for r in ad) / len(ad), 1) if ad else None,
            'mean_probes': round(sum(r['probed'] for r in rs) / max(1, len(rs)), 1), 'mean_session_cpu': round(sum(r['cost_cpu']['total'] for r in rs) / max(1, len(rs)), 1),
            'unseen_valid_total': sum(table[arm + tag][e] for e in names), 'unseen_valid_by_env': {e: table[arm + tag][e] for e in names},
            'adopted_by_env': {r['env']: (r['adopted']['text'] if r['adopted'] else None) for r in rs}}


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True); seed = int(opt('--seed', 11)); workers = int(opt('--workers', 12)); B = float(opt('--budget', 150))
    n1, n2, n3 = int(opt('--n1', 4)), int(opt('--n2', 8)), int(opt('--n3', 8)); mem = out / 'memory.jsonl'
    if mem.exists(): raise SystemExit('refusing to overwrite an existing run')
    pulsar.profile('accelerated'); L.install_null(); org = organism(out); t0 = time.perf_counter(); specs, k = [], 0
    while len(specs) < n1 + n2 + n3:
        e = IE.make(seed, k); k += 1
        if e: specs.append(e)
    envs = [(e['name'], e) for e in specs] + [(e, None) for e in EH2]; E1, E2, E3 = envs[:n1], envs[n1:n1 + n2], envs[n1 + n2:]
    with Pool(workers) as p: tk = p.map(task_job, [(e, s, seed) for e, s in envs], chunksize=1)
    acq = {e: a for e, a, _, _ in tk}; ev = {e: v for e, _, v, _ in tk}
    (out / 'environments.json').write_text(json.dumps({'procedural': specs, 'phase1': [e for e, _ in E1], 'phase2': [e for e, _ in E2], 'phase3': [e for e, _ in E3],
                                                       'behaviours': {e: n for e, _, _, n in tk}}, indent=1), encoding='utf-8')
    (out / 'tasks.json').write_text(json.dumps({'acquisition': acq, 'evaluation': ev}), encoding='utf-8')
    job = lambda sid, env, spec, m, budget, arm, tag, phase, of=False: (sid, env, spec, acq[env], org, m, budget, seed, of, {'arm': arm, 'tag': tag, 'phase': phase})
    # ------------------------------------------------------------------------------------------------ phase 1
    alive = [G.mechanism('search-policy', b, 'grammar', 0) for b in G.grammar()]; mechs = {m['id']: m for m in alive}; stats = {m['id']: [0, 0, 0.0] for m in alive}
    rounds = []; mem1 = []
    for r, (env, spec) in enumerate(E1):
        rs = run_sessions([job(f'p1-{env}-{m["id"]}', env, spec, m, B, m['id'], '', 1) for m in alive], workers, mem); mem1 += rs
        for x in rs:
            s = stats[x['mechanism']]; s[0] += bool(x['adopted']); s[1] += max(0, x['best_stage1']['utility']) if x['best_stage1'] else 0
            s[2] += x['adopted']['cpu_at_probe'] if x['adopted'] else B
        alive.sort(key=lambda m: (-stats[m['id']][0], -stats[m['id']][1], stats[m['id']][2], m['id']))
        rounds.append({'environment': env, 'tested': len(alive), 'ranking': [(m['id'], stats[m['id']]) for m in alive]})
        alive = alive[:max(1, -(-len(alive) // 2))]; print('phase 1', env, 'kept', len(alive), 'best', alive[0]['body'], stats[alive[0]['id']], flush=True)
    M1 = alive[0]; M1['provenance'].update(origin='acquired', generation=1, derived_from=[x['id'] for x in mem1 if x['mechanism'] == M1['id']],
                                           note='survivor of successive elimination over the policy grammar'); M1['status'] = 'adopted'
    rows = [(p['f'], int(p['utility'] >= 1)) for x in mem1 for p in x['probes'] if p['f'] is not None]
    LR = None
    if sum(y for _, y in rows) >= 3:
        w = G.fit_logit(rows); LR = G.mechanism('ranker-weights', {'order': 'logit', 'weights': w}, 'acquired', 1, note='human-written learner; parameters fitted to phase-1 probe memory')
    enum = G.mechanism('search-policy', {'order': 'enum'}, 'innate', 0)
    # ------------------------------------------------------------------------------------------------ phase 2
    gr = [m for m in mechs.values()]; jobs = []; rp = {}
    for env, spec in E2:
        rp[env] = random.Random(seed * 53 + len(env) + sum(map(ord, env))).choice(sorted(gr, key=lambda m: m['id']))
        jobs += [job(f'p2-{env}-M1', env, spec, M1, B, 'M1', '', 2), job(f'p2-{env}-RANDPOL', env, spec, rp[env], B, 'RANDPOL', '', 2),
                 job(f'p2-{env}-ENUM', env, spec, enum, B, 'ENUM', '', 2), job(f'p2-{env}-ORACLE-FIRST', env, spec, enum, B, 'ORACLE-FIRST', '', 2, True)]
        if LR: jobs.append(job(f'p2-{env}-LR', env, spec, LR, B, 'LR', '', 2))
    rec2 = run_sessions(jobs, workers, mem); tab2, rows2 = evaluate(rec2, E2, ev, org, workers, None, 2)
    arms2 = ['M1', 'RANDPOL', 'ENUM', 'ORACLE-FIRST'] + (['LR'] if LR else [])
    prior = {}
    for lineage, arm in (('A', 'M1'), ('B', 'RANDPOL')):
        src = [x for x in rec2 if x['arm'] == arm and x['adopted']]; bg = sorted({b for x in src for b in G.bigrams(x['adopted']['spec'])})
        prior[lineage] = G.mechanism('construction-prior', {'bigrams': bg}, 'acquired', 2, derived_from=[x['id'] for x in src],
                                     note=f'step bigrams of the {len(src)} representations adopted in phase 2 by {arm}')
    print('phase 2', {a: (sum(bool(x['adopted']) for x in rec2 if x['arm'] == a), sum(tab2[a].values())) for a in arms2}, 'RAW', sum(tab2['RAW'].values()), 'ORACLE', sum(tab2['ORACLE'].values()), flush=True)
    # ------------------------------------------------------------------------------------------------ phase 3
    with_prior = lambda lin: G.mechanism('search-policy', dict(M1['body'], prior=prior[lin]['body']['bigrams']), 'acquired', 3, derived_from=[M1['id'], prior[lin]['id']])
    arm3 = {'A': with_prior('A'), 'B': with_prior('B'), 'A0': M1, 'ENUM': enum}; jobs = []
    for env, spec in E3:
        for tag, b in (('', B), ('@half', B / 2)):
            jobs += [job(f'p3-{env}-{a}{tag}', env, spec, m, b, a, tag, 3) for a, m in arm3.items()]
    rec3 = run_sessions(jobs, workers, mem); tab3, rows3 = evaluate(rec3, E3, ev, org, workers, None, 3)
    # ------------------------------------------------------------------------------------------------ summary
    proc3 = [(e, s) for e, s in E3 if s]; eh3 = [(e, s) for e, s in E3 if not s]
    S = {'phase1': {'rounds': rounds, 'M1': M1, 'sessions': len(mem1), 'cpu': round(sum(x['cost_cpu']['total'] for x in mem1), 1),
                    'LR': None if LR is None else {k: v for k, v in LR['body']['weights'].items() if k in ('rows', 'positives', 'training_cpu_seconds')}},
         'phase2': {'RAW_unseen_valid_total': sum(tab2['RAW'].values()), 'ORACLE_unseen_valid_total': sum(tab2['ORACLE'].values()), 'unseen_tasks': N_EVAL * len(E2),
                    'RAW_by_env': tab2['RAW'], 'ORACLE_by_env': tab2['ORACLE'], 'randpol_policies': {e: m['body'] for e, m in rp.items()},
                    'arms': {a: arm_summary(rec2, a, '', tab2, E2) for a in arms2}},
         'priors': {k: v['body']['bigrams'] for k, v in prior.items()},
         'phase3': {grp: {'RAW_unseen_valid_total': sum(tab3['RAW'][e] for e, _ in es), 'ORACLE_unseen_valid_total': sum(tab3['ORACLE'][e] for e, _ in es),
                          'unseen_tasks': N_EVAL * len(es), 'RAW_by_env': {e: tab3['RAW'][e] for e, _ in es}, 'ORACLE_by_env': {e: tab3['ORACLE'][e] for e, _ in es},
                          'arms': {a + tag: arm_summary([r for r in rec3 if r['env'] in dict(es)], a, tag, tab3, es) for a in arm3 for tag in ('', '@half')}}
                    for grp, es in (('procedural', proc3), ('eh2_dev', eh3))}}
    mech_all = list(mechs.values()) + [enum] + ([LR] if LR else []) + list(prior.values()) + [arm3['A'], arm3['B']]
    (out / 'mechanisms.json').write_text(json.dumps(mech_all, indent=1), encoding='utf-8')
    (out / 'eval_rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows2 + rows3), encoding='utf-8')
    res = {'status': 'development experiment (procedural environments and EH2 DEV part); not a confirmation', 'budget_cpu_seconds': B, 'probe_seconds': list(G.PROBE),
           'evaluation_seconds': T_EVAL, 'summary': S, 'wall': round(time.perf_counter() - t0, 1), 'stamp': pulsar.stamp(seed, {'session_cpu_seconds': B, 'wall_seconds': T_EVAL})}
    (out / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    for grp in ('procedural', 'eh2_dev'):
        g = S['phase3'][grp]; print('phase 3', grp, 'RAW', g['RAW_unseen_valid_total'], 'ORACLE', g['ORACLE_unseen_valid_total'],
                                    {a: (v['adopted'], v['unseen_valid_total']) for a, v in g['arms'].items()}, flush=True)
    print('wall', res['wall'])


if __name__ == '__main__':
    main(sys.argv)
