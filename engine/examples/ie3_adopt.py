"""REACH-1A, functional part (docs/INVENTION_ENGINE.md sections 16.1 and 16.4): when the constructor has a library,
does IE-2's organism ADOPT something better by its own probe rule, and does it solve more unseen tasks?

Reference recovery and functional utility are reported separately. Nothing here is told the reference encoding:
    constructor   examples/ie3_reach.construct on the acquisition values, IE-2's construction budget (5,000 step
                  applications, 4 moves), with the arm's library. NONE reproduces IE-2's constructor up to the value
                  bound of ie3_reach.
    screening     IE-2's FIXED arm, unchanged: channel B and channel A both order candidates by the two IE-1 tests,
                  channel E follows construction order; 20 probe slots (examples/ie2_engine.py).
    adoption      IE-2's rule, unchanged: timed probes, top 3 promoted, three repeats, margin 2.
    evaluation    IE-2's recorded evaluation tasks (results/ie2-2026-12-04/tasks.json), 3 s each: RAW, the adopted
                  representation under the 30/70 deployment policy, and the reference encoding as a ceiling.
Only the constructor's library differs between arms, so a difference is what the library changes downstream.

Arms: NONE, EXACT (IE-2's recorded adoptions as exact moves), SHAPE (the same as shape moves); on human-authored
environments also SHAPE-HAND (shapes of the other three human-authored encodings) and SHAPE<-s (one of them).
Probes are timed: all arms of all environments run in ONE shuffled pool; compare arms inside this run only.

  python examples/ie3_adopt.py results/ie2-2026-12-04 OUT [--workers 12] [--only env,env]
"""
import argparse
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
import eh2_envs as V  # noqa: E402
import eh2a_lib as L  # noqa: E402
import eh2a1_build as B  # noqa: E402
import ie_envs as IE  # noqa: E402
import ie3_reach as R  # noqa: E402
from ie3_shapes import HUMAN  # noqa: E402

SEED = 21                                 # IE-2's seed: its recorded tasks and draws


def job(a):
    env, spec, acq, ev, org, arm, library, shapes, reference = a
    import ie2_engine as E2
    import ie_run as RUN

    def context(env_, tasks, seed_):
        """ie2_engine.context with the library-equipped constructor; everything else as in IE-2."""
        stp = [L.strip(t, k) for k, t in enumerate(tasks)]; draws = V.inputs(env_, random.Random(seed_ * 977 + len(env_)), 200)
        vals = [c[k] for t in stp for c in t['cases'] + t['hidden'] for k in ('input', 'output')]
        cands, rep = R.construct(vals, draws[:100], library, cap=B.CAP, max_depth=B.MAX_DEPTH, shapes=shapes); by = {}
        for i, c in enumerate(cands): c['cid'] = f'k{i:04d}'; by[c['cid']] = c
        context.report = {k: rep[k] for k in ('used', 'distinct', 'macro_attempts', 'shape_attempts', 'oversize', 'cap_hit')}
        return {'env': env_, 'tasks': stp, 'draws': draws, 'cands': cands, 'by': by, 'true': IE.reachable(env_, cands, draws)}
    E2.context = context; t0 = time.process_time()
    out = E2.env_job((env, spec, acq, ev, org, {'FIXED': {'set': 'diag'}}, SEED, 'test')); f = out['arms']['FIXED']; ad = f['adopted']
    ref = sum(RUN.eval_job(((env, 'REF'), t, org, {'spec': reference}, spec))['valid'] for t in ev)
    return {'env': env, 'arm': arm, 'construction': context.report, 'candidates': out['candidates'],
            'reference_constructed': out['true'] is not None, 'reference_depth_in_moves': (out['true'] or {}).get('depth'),
            'reference_rank_by_tests': out['true_rank_b'], 'reference_in_probe_slots': f['true_in_slots'],
            'adopted': None if ad is None else {'text': ad['text'], 'steps': len(ad['spec']), 'moves': ad['depth'], 'is_reference': ad['is_true'],
                                               'second_stage': ad['second_stage']},
            'unseen': {'tasks': out['unseen']['tasks'], 'RAW': out['unseen']['RAW'], 'ARM': out['unseen']['FIXED'], 'REFERENCE': ref},
            'raw_probe': out['raw'], 'probed': len(out['probes']), 'cpu': round(time.process_time() - t0, 1)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('ie2'); ap.add_argument('out'); ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--only', default=None); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    from eh2_oracle import organism
    pulsar.profile('accelerated'); L.install_null(); org = organism(out); d = Path(a.ie2)
    E = json.loads((d / 'environments.json').read_text()); M = json.loads((d / 'mechanisms.json').read_text())['views']
    Tk = json.loads((d / 'tasks.json').read_text()); specs = {s['name']: s for s in E['specs']}; G = E['groups']
    groups = {'family A': G['test_A'], 'family B': G['test_B'], 'depth 4': G['test_D'], 'human-authored': list(HUMAN)}
    names = [n for g in groups.values() for n in g]
    if a.only: names = [n for n in names if n in a.only.split(',')]
    ref = lambda n: R.HAND[HUMAN.index(n)] if n in HUMAN else R.inverse(specs[n]['coding'])
    libs = {'NONE': ([], []), 'EXACT': (R.macros(M['genuine']), []), 'SHAPE': ([], R.shape_moves(M['genuine']))}
    jobs = []
    for n in names:
        base = (n, specs.get(n), Tk['acquisition'][n], Tk['evaluation'][n], org)
        for arm, (lib, sh) in libs.items(): jobs.append(base + (arm, lib, sh, ref(n)))
        if n in HUMAN:
            others = [s for s in HUMAN if s != n]
            jobs.append(base + ('SHAPE-HAND', [], R.shape_moves([R.HAND[HUMAN.index(s)] for s in others]), ref(n)))
            for s in others: jobs.append(base + (f'SHAPE<-{s}', [], R.shape_moves([R.HAND[HUMAN.index(s)]]), ref(n)))
    random.Random(SEED).shuffle(jobs); t0 = time.perf_counter()
    with Pool(a.workers) as pool: rows = pool.map(job, jobs, chunksize=1)
    by = {(r['env'], r['arm']): r for r in rows}; summ = {'arms': {}, 'by_group': {}, 'paired_vs_NONE': {}, 'human_authored': {}}
    def tally(rs):
        return {'environments': len(rs), 'reference_constructed': sum(r['reference_constructed'] for r in rs),
                'reference_in_probe_slots': sum(r['reference_in_probe_slots'] for r in rs), 'adopted': sum(r['adopted'] is not None for r in rs),
                'adopted_reference': sum(bool(r['adopted'] and r['adopted']['is_reference']) for r in rs),
                'adopted_other': sum(bool(r['adopted'] and not r['adopted']['is_reference']) for r in rs),
                'unseen_tasks': sum(r['unseen']['tasks'] for r in rs), 'unseen_RAW': sum(r['unseen']['RAW'] for r in rs),
                'unseen_ARM': sum(r['unseen']['ARM'] for r in rs), 'unseen_REFERENCE': sum(r['unseen']['REFERENCE'] for r in rs)}
    for arm in libs:
        summ['arms'][arm] = tally([by[n, arm] for n in names])
        summ['by_group'][arm] = {g: tally([by[n, arm] for n in ns if n in names]) for g, ns in groups.items()}
        if arm != 'NONE':
            d_ = {n: by[n, arm]['unseen']['ARM'] - by[n, 'NONE']['unseen']['ARM'] for n in names}
            summ['paired_vs_NONE'][arm] = {'unseen_difference': sum(d_.values()), 'environments_better': sorted(n for n, v in d_.items() if v > 0),
                                           'environments_worse': sorted(n for n, v in d_.items() if v < 0),
                                           'reference_constructed_gained': sorted(n for n in names if by[n, arm]['reference_constructed'] and not by[n, 'NONE']['reference_constructed']),
                                           'reference_constructed_lost': sorted(n for n in names if by[n, 'NONE']['reference_constructed'] and not by[n, arm]['reference_constructed'])}
    for n in names:
        if n in HUMAN:
            summ['human_authored'][n] = {r['arm']: {'reference_constructed': r['reference_constructed'], 'moves': r['reference_depth_in_moves'],
                                                    'rank_by_tests': r['reference_rank_by_tests'], 'in_probe_slots': r['reference_in_probe_slots'],
                                                    'adopted': r['adopted'] and r['adopted']['text'], 'adopted_is_reference': bool(r['adopted'] and r['adopted']['is_reference']),
                                                    'unseen': r['unseen']} for r in rows if r['env'] == n}
    (out / 'rows.json').write_text(json.dumps(rows, indent=1))
    (out / 'summary.json').write_text(json.dumps({'status': 'REACH-1A functional part; timed probes, one shuffled pool; development only', 'ie2': str(a.ie2),
                                                   'environments': names, 'wall': round(time.perf_counter() - t0, 1), 'cpu_jobs': round(sum(r['cpu'] for r in rows), 1),
                                                   'summary': summ, 'stamp': pulsar.stamp(SEED, B.CAP)}, indent=1))
    for arm, v in summ['arms'].items(): print(f'{arm:<6}', json.dumps(v))
    print(json.dumps(summ['paired_vs_NONE'], indent=1)); print(json.dumps(summ['human_authored'], indent=1))


if __name__ == '__main__':
    main()
