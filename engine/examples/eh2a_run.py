"""EH2-A0 runner: representation SELECTION, within supplied environment groups, from a supplied library
(design and pre-run amendments: docs/EVENT_HORIZON.md "EH2-A").

Phases, in this order:
  0  behaviour pools (examples/eh2_pool.py; enumerated, partitioned into DEV and REGISTERED)
  1  acquisition tasks are drawn
  2  candidates are validated and probed on acquisition tasks; selection.json is frozen (hash printed)
  3  ONLY NOW are evaluation tasks drawn (their inputs and outcomes do not exist before the freeze)
  4  every arm is evaluated in one shuffled pool

  python examples/eh2a_run.py OUT --smoke        DEV part of the pools only; short budgets; NOT a result
  python examples/eh2a_run.py OUT --registered   REGISTERED part; acquisition seed 2, evaluation seed 3

Arms (current Genesis: scheduled P20-50-30, sel1gi, 18 first-generation witnesses; accelerated). Every arm runs under
one outer deadline that covers compatibility checks, loading, conversion and search; scoring is timed separately.
  RAW, RAW-3x      raw search at T and 3T
  MACRO            every validated library pair as free operators
  STRUCT-PORT      structured portfolio over the whole validated library in opaque-id order (first fit; no training)
  STRUCT-PORT-R    the same in reverse order (declared order-sensitivity check; never "best of both")
  STRUCT-PORT+     STRUCT-PORT with A0's amortised acquisition CPU added to T (30 % of the extra still goes to raw)
  CONV-BEST        the conventional transform best at the second probe on acquisition tasks
  RANDOM           a seeded random validated distractor or decoy
  FIXED-BEST       one candidate for all environments: best pooled score UNDER THE DEPLOYMENT POLICY (raw where it is
                   not admissible), environments weighted equally, top 3 refined at the second probe
  DISPATCH         type-and-domain dispatcher's choice (compatibility and specificity only)
  A0               per-environment selection by utility on acquisition tasks (adoption margin 2)
  ORACLE           the true pair under the same policy; ORACLE-PURE without the raw share (EH2-0's F)
  A1               per-environment selection among CONSTRUCTED candidates (examples/eh2a1_build.py; depth <= 4), probed in
                   enumeration order as far as the acquisition CPU budget allows (A0's cost); same probes, margin, policy
  A1-SEL0          the same procedure and budget restricted to depth-1 candidates (single primitives)
  RANDOM-A1        a seeded random validated constructed candidate, not selected
"""
import hashlib
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
import eh2_envs as V  # noqa: E402
import eh2_pool as P  # noqa: E402
import eh2a_lib as L  # noqa: E402
import eh2a1_build as C  # noqa: E402
from eh2_oracle import organism  # noqa: E402

ARMS = ('RAW', 'RAW-3x', 'MACRO', 'STRUCT-PORT', 'STRUCT-PORT-R', 'STRUCT-PORT+', 'CONV-BEST', 'RANDOM', 'FIXED-BEST', 'DISPATCH', 'A0',
        'ORACLE', 'ORACLE-PURE', 'A1', 'A1-SEL0', 'RANDOM-A1')
LIB_SEED = 17
N_ACQ, N_EVAL = 12, 24      # registered minimum counts per environment; a shortfall stops the run (no underfilled verdict)
ENVS = ('bits', 'runs', 'poly', 'perm', 'grid', 'null')
_LIB = None


def lib():
    global _LIB
    if _LIB is None: L.install_null(); _LIB = {r.cid: r for r in L.library(LIB_SEED)}
    return _LIB


def rep_of(c):
    """A library id, or a constructed candidate travelling as data {'cid', 'spec'} and rebuilt in the worker."""
    return lib()[c] if isinstance(c, str) else C.rebuild(c['spec'], c['cid'])


# ------------------------------------------------------------------------------------------------------------ tasks
def pool_job(env): L.install_null(); return P.pool(env)


def spent_signatures():
    """Raw behaviours (on the pool's probe inputs) of the spent EH2-0 seed-1 tasks: never drawn in a registered run."""
    from exnihilo import witnesses as W
    ts = json.loads((ROOT / 'results/eh2-oracle-2026-12-03/tasks.json').read_text(encoding='utf-8')); out = {}
    with W.substrate():
        for t in ts:
            ys = P.raw_behaviour(t['env'], t['latent_reference'], P.probe_inputs(t['env']))
            if ys is not None: out.setdefault(t['env'], set()).add(L.dump(ys))
    return out


# ------------------------------------------------------------------------------------------------------------ jobs
def probe_job(a):
    cid, task, org, secs, env, stage = a; pulsar.profile('accelerated'); L.warm(); t0 = time.perf_counter(); c0 = time.process_time()
    if cid is None:
        p = L.reason_raw(org, task['cases'], secs); fn = L.raw_fn(p) if p is not None else None
    else: r = rep_of(cid); cid = r.cid; fn = L.coded(org, task, r, secs)
    w = time.perf_counter() - t0; c = time.process_time() - c0
    ok = fn is not None and w <= secs * (1 + L.LATE_TOLERANCE) and L.fits(fn, task['hidden'])
    return {'env': env, 'stage': stage, 'cid': cid, 'task': task['id'], 'budget': secs, 'valid': ok, 'wall': round(w, 4), 'cpu': round(c, 4)}


def eval_job(a):
    arm, task, org, cids, T, rf = a; pulsar.profile('accelerated'); sub = L.warm(); t0 = time.perf_counter(); c0 = time.process_time(); used = None

    def done(fn, used):
        w = time.perf_counter() - t0; c = time.process_time() - c0; t1 = time.perf_counter()
        late = fn is not None and w > T * (1 + L.LATE_TOLERANCE)
        if late: fn = None                       # enforced: a late answer is no answer
        ok = fn is not None and L.fits(fn, task['hidden'])
        return {'arm': arm, 'task': task['id'], 'env': task['env'], 'level': task.get('level'), 'valid': ok, 'answered': fn is not None, 'late': late,
                'substrate_seconds': round(sub, 4),
                'answer_wall': round(w, 4), 'answer_cpu': round(c, 4), 'score_wall': round(time.perf_counter() - t1, 4),
                'budget': round(T, 3), 'overrun': round(max(0.0, w - T), 4), 'used': used}
    if arm in ('RAW', 'RAW-3x'):
        p = L.reason_raw(org, task['cases'], T); return done(L.raw_fn(p) if p is not None else None, 'raw')
    if arm == 'MACRO':
        ops = {}
        for c in cids: ops[f'd_rep_{c}_enc'] = (('list',), 'list', lib()[c].E); ops[f'd_rep_{c}_dec'] = (('list',), 'list', lib()[c].D)
        with installed(ops):
            sub += L.warm(); t0 = time.perf_counter(); c0 = time.process_time()   # the pool for this operator set, off the clock
            p = L.reason_raw(org, task['cases'], T); return done(L.raw_fn(p) if p is not None else None, 'macro')
    fn, used = L.deploy(org, task, [rep_of(c) for c in cids], T, rf); return done(fn, used)


# ------------------------------------------------------------------------------------------------------ acquisition
def _table(rows, env, stage, records):
    tab, raw = {}, set()
    for r in rows:
        if r['env'] != env or r['stage'] != stage: continue
        if r['cid'] is None:
            if r['valid']: raw.add(r['task'])
            continue
        t = tab.setdefault(r['cid'], {'solved': set(), 'tasks': set(), 'wall': []}); t['wall'].append(r['wall']); t['tasks'].add(r['task'])
        if r['valid']: t['solved'].add(r['task'])
    for c, t in tab.items():
        t['mean_seconds'] = sum(t['wall']) / len(t['wall']); t['conversion'] = records[c]['validation']['conversion_seconds_per_case']
    return tab, raw


def _policy_scores(tabs, tasks_of, cids):
    """score[cid][env]: share of acquisition tasks solved if cid were deployed everywhere (raw where not admissible)."""
    s = {}
    for c in cids:
        for env, (tab, raw) in tabs.items():
            t = tab.get(c, {'tasks': set(), 'solved': set()}); ids = [x['id'] for x in tasks_of[env]]
            s.setdefault(c, {})[env] = sum((i in t['solved']) if i in t['tasks'] else (i in raw) for i in ids) / max(1, len(ids))
    return s


def acquire(acq, org, workers, probe, seed, min_ok=L.MIN_OK):
    """Sees stripped acquisition tasks (grouped by environment, without labels), unlabelled inputs drawn from the same
    environment, and candidates. Decisions use opaque ids only. This is selection WITHIN supplied environment groups."""
    library = lib(); lab = L.labels(library.values()); S = {}; jobs = []
    for env, ts in acq.items():
        st = [L.strip(t, k) for k, t in enumerate(ts)]; draws = V.inputs(env, random.Random(seed * 977 + len(env)), 200); recs = {}
        for cid, r in library.items():
            v = L.validate(r, draws, min_ok=min_ok); rec = dict(r.public(), validation=v, status='candidate', reason=None)
            if not v['valid']: rec.update(status='rejected', reason=v['reason'])
            elif not all(L.admissible(r, t) for t in st): rec.update(status='not a candidate', reason='not admissible on every acquisition task')
            recs[cid] = rec
        cands = sorted(c for c, r in recs.items() if r['status'] == 'candidate')
        S[env] = {'tasks': st, 'records': recs, 'candidates': cands, 'dispatcher': L.dispatch([library[c] for c in cands], st)}
        for c, r in sorted(recs.items()):   # first probe: every validated pair on every task where it is admissible
            if r['validation']['valid']: jobs += [(c, t, org, probe[0], env, 1) for t in st if L.admissible(library[c], t)]
        jobs += [(None, t, org, probe[0], env, 1) for t in st]
    random.Random(seed).shuffle(jobs)
    with Pool(workers) as p: rows = p.map(probe_job, jobs, chunksize=1)
    tasks_of = {e: S[e]['tasks'] for e in S}; tab1 = {e: _table(rows, e, 1, S[e]['records']) for e in S}
    valid_any = sorted({c for e in S for c, r in S[e]['records'].items() if r['validation']['valid']})
    fixed1 = L.pooled_rank(_policy_scores(tab1, tasks_of, valid_any)); fixed_top = [c for c, _ in fixed1[:3]]
    want = {}                                   # second probe: who gets it, and why (costs are charged by purpose)
    for env in S:
        cand1 = {c: v for c, v in tab1[env][0].items() if c in S[env]['candidates']}
        S[env]['promoted'] = L.promote(cand1, tab1[env][1]) if cand1 else []
        for c in S[env]['promoted']: want.setdefault((env, c), set()).add('A0')
        for c in S[env]['candidates']:
            if lab[c]['family'] == 'conventional': want.setdefault((env, c), set()).add('CONV')
        for c in fixed_top:
            if c in tab1[env][0]: want.setdefault((env, c), set()).add('FIXED')
    jobs2 = []
    for (env, c), _ in sorted(want.items()):
        jobs2 += [(c, t, org, probe[1], env, 2) for t in S[env]['tasks'] if L.admissible(library[c], t)]
    for env in S: jobs2 += [(None, t, org, probe[1], env, 2) for t in S[env]['tasks']]
    random.Random(seed + 1).shuffle(jobs2)
    with Pool(workers) as p: rows += p.map(probe_job, jobs2, chunksize=1)
    tab2 = {e: _table(rows, e, 2, S[e]['records']) for e in S}
    fixed2 = L.pooled_rank(_policy_scores(tab2, tasks_of, fixed_top)); out = {}
    cost = lambda f: {'cpu': round(sum(r['cpu'] for r in rows if f(r)), 2), 'wall': round(sum(r['wall'] for r in rows if f(r)), 2)}
    for env in S:
        recs = S[env]['records']; t1, raw1 = tab1[env]; t2, raw2 = tab2[env]; cands = set(S[env]['candidates'])
        a0tab = {c: v for c, v in t2.items() if c in S[env]['promoted']}; d = L.decide(a0tab, raw2)
        for stage, (tab, raw) in ((1, (t1, raw1)), (2, (t2, raw2))):
            for c, u in L.rank(tab, raw):
                recs[c][f'probe{stage}'] = {'utility': u, 'solved': sorted(tab[c]['solved']), 'tasks_probed': len(tab[c]['tasks']),
                                            'mean_wall_seconds': round(tab[c]['mean_seconds'], 4)}
        for c in cands:
            if c == d['adopted']: recs[c].update(status='adopted', reason=d['reason'])
            elif c in S[env]['promoted']: recs[c].update(status='not adopted', reason='lower utility at the second probe' if d['adopted'] else d['reason'])
            else: recs[c].update(status='not adopted', reason='not promoted after the first probe')
        conv = [c for c, _ in L.rank({c: v for c, v in t2.items() if c in cands and lab[c]['family'] == 'conventional'}, raw2)]
        distract = sorted(c for c in cands if lab[c]['family'] in ('random', 'decoy'))
        val = round(sum(v['validation']['validation_cpu_seconds'] for v in recs.values()), 3)
        a0 = cost(lambda r: r['env'] == env and (r['cid'] is None or (r['stage'] == 1 and r['cid'] in cands) or (r['stage'] == 2 and r['cid'] in S[env]['promoted'])))
        out[env] = {'decision': d, 'dispatcher': S[env]['dispatcher'], 'n_candidates': len(cands), 'promoted': S[env]['promoted'],
                    'raw_solved': {'probe1': sorted(raw1), 'probe2': sorted(raw2)}, 'conv_best': conv[0] if conv else None,
                    'random': random.Random(seed * 31 + len(env)).choice(distract) if distract else None,
                    'cost': {'validation_cpu': val, 'A0_probes': a0, 'A0_acquisition_cpu': round(val + a0['cpu'], 2),
                             'all_probes': cost(lambda r: r['env'] == env)}, 'records': recs}
    sel = {'environments': out, 'fixed_best': fixed2[0][0] if fixed2 else None,
           'fixed': {'pooled_probe1': fixed1, 'refined_top3_probe2': fixed2, 'pooling': 'mean over environments of the solved share under the deployment policy',
                     'cost': {'validation_cpu': round(sum(e['cost']['validation_cpu'] for e in out.values()), 2), 'probes': cost(lambda r: True)}},
           'probe_seconds': list(probe), 'adopt_margin': L.ADOPT_MARGIN, 'raw_fraction': L.RAW_FRACTION, 'min_round_trips': min_ok, 'library_seed': LIB_SEED}
    return sel, rows


# ----------------------------------------------------------------------------------------------- A1 acquisition
def a1_values(tasks): return [c[k] for t in tasks for c in t['cases'] + t['hidden'] for k in ('input', 'output')]


def a1_worst(n, nt, probe): return n * nt * probe[0] + (min(n, max(2, -(-n // 5))) * nt * probe[1] if n else 0)


def acquire_a1(acq, org, workers, probe, seed, budgets, rows0, min_ok=L.MIN_OK):
    """Construction + selection per environment under an acquisition CPU budget (budgets[env], normally A0's cost).
    Charged against the budget: construction, validation, the shared raw probes, and the WORST-CASE probe cost of the
    candidates taken (so the measured cost can only be lower). Candidates are taken in enumeration order; the rest are
    cut and counted. A1-SEL0 runs the same controller over the depth-1 candidates only."""
    S = {}; jobs = {}
    for env, ts in acq.items():
        st = [L.strip(t, k) for k, t in enumerate(ts)]; draws = V.inputs(env, random.Random(seed * 977 + len(env)), 200); nt = len(st)
        cands, crep = C.construct(a1_values(st), draws[:100])
        for i, c in enumerate(cands): c['cid'] = f'k{i:04d}'
        raw_cpu = sum(r['cpu'] for r in rows0 if r['env'] == env and r['cid'] is None); recs = {}; arms = {}

        def check(c):
            if c['cid'] not in recs:
                r = C.rebuild(c['spec'], c['cid']); v = L.validate(r, draws, min_ok=min_ok)
                ok = v['valid'] and all(L.admissible(r, t) for t in st)
                recs[c['cid']] = {'cid': c['cid'], 'spec': c['spec'], 'text': C.text(c['spec']), 'depth': c['depth'], 'provenance': 'constructed',
                                  'validation': v, 'status': 'candidate' if ok else 'rejected',
                                  'reason': None if ok else (v.get('reason') or 'not admissible on every acquisition task')}
            return recs[c['cid']]
        for arm, source in (('A1', cands), ('A1-SEL0', [c for c in cands if c['depth'] == 1])):
            left = budgets[env] - crep['construction_cpu_seconds'] - raw_cpu; took, val, seen = [], 0.0, 0
            for c in source:
                if val + a1_worst(len(took) + 1, nt, probe) > left: break
                seen += 1; r = check(c); val += r['validation']['validation_cpu_seconds']
                if r['status'] == 'candidate': took.append(c['cid'])
            arms[arm] = {'taken': took, 'validated': seen, 'cut': len(source) - seen, 'available': len(source), 'validation_cpu': round(val, 3)}
        order = list(cands); random.Random(seed * 131 + len(env)).shuffle(order)
        rnd = next((c['cid'] for c in order if check(c)['status'] == 'candidate'), None)       # control: not charged
        S[env] = {'tasks': st, 'cands': {c['cid']: c for c in cands}, 'construction': crep, 'records': recs, 'arms': arms, 'raw_cpu': raw_cpu, 'random': rnd}
        for cid in sorted(set(arms['A1']['taken']) | set(arms['A1-SEL0']['taken'])):
            jobs.setdefault(1, []).extend(({'cid': cid, 'spec': S[env]['cands'][cid]['spec']}, t, org, probe[0], env, 1) for t in st)
    random.Random(seed + 7).shuffle(jobs.setdefault(1, []))
    with Pool(workers) as p: rows = p.map(probe_job, jobs[1], chunksize=1)
    base = [r for r in rows0 if r['cid'] is None]; jobs[2] = []
    for env, s in S.items():
        tab, raw = _table(base + rows, env, 1, s['records'])
        for arm, a in s['arms'].items():
            a['promoted'] = L.promote({c: tab[c] for c in a['taken']}, raw) if a['taken'] else []
        for cid in sorted({c for a in s['arms'].values() for c in a['promoted']}):
            jobs[2] += [({'cid': cid, 'spec': s['cands'][cid]['spec']}, t, org, probe[1], env, 2) for t in s['tasks']]
    random.Random(seed + 8).shuffle(jobs[2])
    with Pool(workers) as p: rows += p.map(probe_job, jobs[2], chunksize=1)
    out = {}
    for env, s in S.items():
        recs = s['records']; t1, raw1 = _table(base + rows, env, 1, recs); t2, raw2 = _table(base + rows, env, 2, recs); e = {}
        for stage, (tab, raw) in ((1, (t1, raw1)), (2, (t2, raw2))):
            for c, u in L.rank(tab, raw):
                recs[c][f'probe{stage}'] = {'utility': u, 'solved': sorted(tab[c]['solved']), 'mean_wall_seconds': round(tab[c]['mean_seconds'], 4)}
        for arm, a in s['arms'].items():
            d = L.decide({c: t2[c] for c in a['promoted']}, raw2); k = d['adopted']
            pc = sum(r['cpu'] for r in rows if r['env'] == env and ((r['stage'] == 1 and r['cid'] in a['taken']) or (r['stage'] == 2 and r['cid'] in a['promoted'])))
            e[arm] = {'decision': d, 'adopted': {'cid': k, 'spec': recs[k]['spec']} if k else None, 'adopted_text': recs[k]['text'] if k else None,
                      'adopted_effective_depth': recs[k]['depth'] if k else None, 'probed': len(a['taken']), 'validated': a['validated'],
                      'available': a['available'], 'cut_by_budget': a['cut'], 'promoted': a['promoted'],
                      'cost': {'budget_cpu': round(budgets[env], 2), 'construction_cpu': s['construction']['construction_cpu_seconds'], 'validation_cpu': a['validation_cpu'],
                               'raw_probes_cpu': round(s['raw_cpu'], 2), 'candidate_probes_cpu': round(pc, 2),
                               'total_cpu': round(s['construction']['construction_cpu_seconds'] + a['validation_cpu'] + s['raw_cpu'] + pc, 2)}}
        rnd = s['random']
        out[env] = dict(e, construction=s['construction'], random={'cid': rnd, 'spec': recs[rnd]['spec']} if rnd else None,
                        random_text=recs[rnd]['text'] if rnd else None, records=recs)
    return out, rows


# ---------------------------------------------------------------------------------------------------------- summary
def summarize(rows, ev, sel, lab, T):
    by = {}
    for r in rows: by.setdefault(r['env'], {}).setdefault(r['task'], {})[r['arm']] = r
    name = lambda c: lab[c]['name'] if c else None; summ = {}
    for env, ts in ev.items():
        e = sel['environments'][env]; B = by.get(env, {}); s = {'of': len(ts), 'arms': {}}
        for a in ARMS:
            R = [B[t][a] for t in B]; ok = [r for r in R if r['valid']]
            s['arms'][a] = {'valid': len(ok), 'wrong_answers': sum(r['answered'] and not r['valid'] for r in R),
                            'mean_seconds_to_valid': round(sum(r['answer_wall'] for r in ok) / len(ok), 3) if ok else None,
                            'mean_seconds_failures_at_budget': round(sum(r['answer_wall'] if r['valid'] else max(r['budget'], r['answer_wall']) for r in R) / max(1, len(R)), 3),
                            'mean_cpu': round(sum(r['answer_cpu'] for r in R) / max(1, len(R)), 3), 'max_overrun': max([r['overrun'] for r in R] or [0]),
                            'mean_overrun': round(sum(r['overrun'] for r in R) / max(1, len(R)), 4), 'late_answers': sum(r['late'] for r in R)}
        for a in ARMS:
            if a == 'A0': continue
            both = [t for t in B if B[t]['A0']['valid'] and B[t][a]['valid']]
            s['arms'][a]['A0_minus_arm'] = {'gained': sum(B[t]['A0']['valid'] and not B[t][a]['valid'] for t in B),
                                             'lost': sum(B[t][a]['valid'] and not B[t]['A0']['valid'] for t in B), 'shared': len(both),
                                             'shared_seconds_A0': round(sum(B[t]['A0']['answer_wall'] for t in both) / len(both), 3) if both else None,
                                             'shared_seconds_arm': round(sum(B[t][a]['answer_wall'] for t in both) / len(both), 3) if both else None}
        acq_cpu = e['cost']['A0_acquisition_cpu']; n = max(1, len(ts))
        save = s['arms']['STRUCT-PORT']['mean_cpu'] - s['arms']['A0']['mean_cpu']
        s['lifecycle'] = {'A0_acquisition_cpu': acq_cpu, 'amortisation_horizon_tasks': len(ts),
                          'A0_cpu_per_task_including_acquisition': round(s['arms']['A0']['mean_cpu'] + acq_cpu / n, 3),
                          'STRUCT_PORT_cpu_per_task': s['arms']['STRUCT-PORT']['mean_cpu'],
                          'break_even_tasks_vs_STRUCT_PORT': round(acq_cpu / save, 1) if save > 0 else None}
        s['selection'] = {'admissible_candidates': e['n_candidates'], 'A0_adopted': name(e['decision']['adopted']), 'A0_reason': e['decision']['reason'],
                          'dispatcher_chose': name(e['dispatcher']['chosen']), 'dispatcher_tied': [name(c) for c in e['dispatcher']['tied_at_best_specificity']],
                          'conv_best': name(e['conv_best']), 'random': name(e['random'])}
        a = sel['a1'][env]
        s['construction'] = {'distinct_candidates': a['construction']['distinct'], 'by_depth': a['construction']['by_depth'], 'cap_hit': a['construction']['cap_hit'],
                             'random_a1': a['random_text'],
                             **{k: {'adopted': a[k]['adopted_text'], 'effective_depth': a[k]['adopted_effective_depth'], 'reason': a[k]['decision']['reason'],
                                    'probed': a[k]['probed'], 'available': a[k]['available'], 'cut_by_budget': a[k]['cut_by_budget'],
                                    'cpu': a[k]['cost']['total_cpu'], 'budget_cpu': a[k]['cost']['budget_cpu']} for k in ('A1', 'A1-SEL0')}}
        summ[env] = s
    return summ


def readings(summ):
    """The primary readings exactly as committed (docs/EVENT_HORIZON.md); diagnostics never override them."""
    non_null = [e for e in summ if e != 'null']; v = lambda e, a: summ[e]['arms'][a]['valid']
    wins = [e for e in non_null if v(e, 'A0') > v(e, 'FIXED-BEST') and v(e, 'A0') > v(e, 'STRUCT-PORT')]
    null_loss = v('null', 'RAW') - v('null', 'A0') if 'null' in summ else None
    a1 = [e for e in non_null if v(e, 'A1') > v(e, 'A1-SEL0')]; tot = lambda a: sum(v(e, a) for e in non_null)
    deep = [e for e in non_null if (summ[e]['construction']['A1']['effective_depth'] or 0) >= 2]
    return {'A0_beats_FIXED_BEST_and_STRUCT_PORT_in': wins, 'needed': 4, 'null_loss_vs_RAW': null_loss,
            'A0_supported': len(wins) >= 4 and null_loss is not None and null_loss <= 1,
            'A1_beats_A1_SEL0_in': a1, 'A1_needed': 3, 'A1_total_vs_RANDOM_A1_total': [tot('A1'), tot('RANDOM-A1')],
            'A1_adopted_depth_ge_2_in': deep, 'A1_supported': len(a1) >= 3 and tot('A1') > tot('RANDOM-A1') and len(deep) >= 1}


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); smoke = '--smoke' in argv
    if smoke == ('--registered' in argv): raise SystemExit('choose exactly one of --smoke and --registered')
    if (out / 'selection.json').exists(): raise SystemExit('refusing to overwrite an existing run')
    out.mkdir(parents=True, exist_ok=True); workers = int(opt('--workers', 12)); seed = int(opt('--seed', 1)); org = organism(out)
    L.install_null(); part = 'dev' if smoke else 'registered'
    n_acq, n_eval = (int(opt('--acq', 5)), int(opt('--eval', 6))) if smoke else (N_ACQ, N_EVAL)
    T = float(opt('--T', 3.0)) if smoke else 10.0; probe = ((0.3, 1.0) if '--probes-registered' not in argv else L.PROBE) if smoke else L.PROBE; seeds = (1, 101) if smoke else (2, 3)
    import prop1b_discover as B1
    load0 = B1.machine_load(); t0 = time.perf_counter()
    with Pool(len(ENVS)) as p: pools = dict(zip(ENVS, p.map(pool_job, ENVS)))                                   # phase 0
    spent = spent_signatures(); gen = {e: {'pool': pools[e][1]} for e in ENVS}; acq = {}
    for e in ENVS:                                                                                               # phase 1
        entries = [o for o in pools[e][0] if o['part'] == part]
        acq[e], gen[e]['acquisition'] = P.draw(e, entries, n_acq, seeds[0], 'a', exclude=() if smoke else spent.get(e, ()))
    (out / 'tasks_acquisition.json').write_text(json.dumps(acq), encoding='utf-8')
    sel, probes = acquire(acq, org, workers, probe, seed)                                                         # phase 2
    (out / 'acquisition_probes.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in probes), encoding='utf-8')
    if smoke: budgets = {e: float(opt('--a1-scale', 1)) * sel['environments'][e]['cost']['A0_acquisition_cpu'] for e in ENVS}
    else:
        bf = ROOT / 'examples/eh2a_budget.json'                 # fixed from a DEV calibration before the registered round
        if not bf.exists(): raise SystemExit('no committed A1 acquisition budget (examples/eh2a_budget.json): refusing to run')
        budgets = json.loads(bf.read_text(encoding='utf-8'))['cpu_seconds']
    sel['a1'], probes1 = acquire_a1(acq, org, workers, probe, seed, budgets, probes); sel['a1_budget_scale'] = float(opt('--a1-scale', 1)) if smoke else 1.0
    (out / 'acquisition_probes_a1.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in probes1), encoding='utf-8')
    blob = json.dumps(sel, indent=1, sort_keys=True); (out / 'selection.json').write_text(blob, encoding='utf-8')
    sha = hashlib.sha256(blob.encode()).hexdigest(); print('selection frozen', sha, flush=True)
    sel = json.loads((out / 'selection.json').read_text(encoding='utf-8'))
    lab = L.labels(lib().values()); (out / 'labels.json').write_text(json.dumps(lab, indent=1), encoding='utf-8')
    ev = {}
    for e in ENVS:                                                                                               # phase 3
        entries = [o for o in pools[e][0] if o['part'] == part]; used = {t['sig'] for t in acq[e]} | (set() if smoke else set(spent.get(e, ())))
        ev[e], gen[e]['evaluation'] = P.draw(e, entries, n_eval, seeds[1], 'e', exclude=used)
    (out / 'tasks_evaluation.json').write_text(json.dumps(ev), encoding='utf-8'); (out / 'generation.json').write_text(json.dumps(gen, indent=1), encoding='utf-8')
    by_name = {v['name']: c for c, v in lab.items()}; jobs = []                                                   # phase 4
    for env, ts in ev.items():
        e = sel['environments'][env]; ok = sorted(c for c, r in e['records'].items() if r['validation']['valid'])
        one = lambda c: [c] if c else []; rf = L.RAW_FRACTION; orc = [by_name['identity' if env == 'null' else f'oracle:{env}']]
        spec = {'RAW': ([], T, 0), 'RAW-3x': ([], 3 * T, 0), 'MACRO': (ok, T, 0), 'STRUCT-PORT': (ok, T, rf), 'STRUCT-PORT-R': (ok[::-1], T, rf),
                'STRUCT-PORT+': (ok, T + e['cost']['A0_acquisition_cpu'] / max(1, len(ts)), rf), 'CONV-BEST': (one(e['conv_best']), T, rf),
                'RANDOM': (one(e['random']), T, rf), 'FIXED-BEST': (one(sel['fixed_best']), T, rf), 'DISPATCH': (one(e['dispatcher']['chosen']), T, rf),
                'A0': (one(e['decision']['adopted']), T, rf), 'ORACLE': (orc, T, rf), 'ORACLE-PURE': (orc, T, 0.0),
                'A1': (one(sel['a1'][env]['A1']['adopted']), T, rf), 'A1-SEL0': (one(sel['a1'][env]['A1-SEL0']['adopted']), T, rf),
                'RANDOM-A1': (one(sel['a1'][env]['random']), T, rf)}
        jobs += [(a, t, org, *spec[a]) for a in ARMS for t in ts]
    random.Random(seed + 2).shuffle(jobs)
    with Pool(workers) as p: rows = p.map(eval_job, jobs, chunksize=1)
    summ = summarize(rows, ev, sel, lab, T); pulsar.profile('accelerated')
    res = {'status': 'SMOKE on the DEV part of the pools: infrastructure check, not a result' if smoke else 'development round (EH2-A0; REGISTERED part; seeds 2 and 3)',
           'selection_sha256': sha, 'fixed_best': lab[sel['fixed_best']]['name'] if sel['fixed_best'] else None, 'budget_seconds': T,
           'summary': summ, 'primary_readings': None if smoke else readings(summ),
           'cpu_load_percent_start_end': [load0, B1.machine_load()], 'wall': round(time.perf_counter() - t0, 1),
           'stamp': pulsar.stamp(seed, {'wall_seconds': T, 'probe_seconds': list(probe)})}
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    (out / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    for env, s in summ.items():
        print(env, s['of'], {a: s['arms'][a]['valid'] for a in ARMS}, s['selection']['A0_adopted'], '| dispatch', s['selection']['dispatcher_chose'],
              '| A1', s['construction']['A1']['adopted'], s['construction']['A1']['probed'], 'of', s['construction']['A1']['available'], '| SEL0', s['construction']['A1-SEL0']['adopted'])
    print('fixed_best', res['fixed_best'], res['cpu_load_percent_start_end'], res['wall'])


if __name__ == '__main__':
    main(sys.argv)
