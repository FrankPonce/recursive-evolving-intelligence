"""REACH-0 audit (docs/INVENTION_ENGINE.md section 15.9): are the reported budget multiples what the reach curves
say, is a step application the same amount of computation in every arm, and how do a library's price and gain change
with its size? Development only.

  1 recount   From the recorded rows of a finished run (nothing executed): every reach count of summary.json is
              recomputed from costs; budget multiples per environment with censoring stated; the smallest no-library
              budget that matches the library's reach at each budget.
  2 timing    On CALIBRATION worlds (indices from 100, never in a run): CPU seconds, step applications and library
              moves per construction, for no library, the lineage library and first-generation moves only.
              A step application is the budget unit; this measures what it costs in CPU per arm.
  3 size      On the same calibration worlds: never-met targets (off2) under random libraries of 0 to 48 moves
              (the price as a function of size), and generation 2 under the lineage library padded with 0 to 42
              random moves (does the gain survive a growing library).

Timing runs in a worker pool, so CPU seconds are per process under shared load: compare arms inside this run only.

  python examples/ie3_audit.py RUN_DIR OUT [--workers 12] [--worlds 4]
"""
import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
import ie3_reach as R  # noqa: E402

CAL_FIRST = 100
PAD = (0, 3, 6, 12, 24)                 # random two-step compositions; each gives two moves (encoder and decoder)


def med(x):
    x = sorted(x); return x[len(x) // 2] if x else None


# ------------------------------------------------------------------------------------------------- 1 recount
def recount(run):
    S = json.loads((run / 'summary.json').read_text()); W = json.loads((run / 'worlds.json').read_text())
    P = {(p['world'], p['budget']): p for p in json.loads((run / 'plan.json').read_text())}
    rows = {(r['env'], r['lib']): r for r in json.loads((run / 'rows.json').read_text())}
    ladder, big, top = S['ladder'], S['big'], S['top']; none = R.lkey([]); out = {'mismatches': [], 'multiples': {}, 'matching_budget': {}}
    cost = lambda e, key: rows[(e['name'], key)]['cost'] if rows[(e['name'], key)]['found'] else None
    stage = lambda g: 'stage2' if g in R.STAGE2 else 'stage3'
    for g, arms in S['summary']['reach'].items():
        for arm, rec in arms.items():
            for b in ladder:
                n = sum(1 for w in W for e in w['envs'] if e['grp'] == g
                        and (cost(e, P[w['world'], b][stage(g)][arm]['key']) or 10 ** 18) <= b)
                if n != rec[str(b)]: out['mismatches'].append([g, arm, b, n, rec[str(b)]])
    for g in ('g2', 'g3'):
        per = []
        for w in W:
            key = P[w['world'], top][stage(g)]['G']['key']
            for e in w['envs']:
                if e['grp'] != g: continue
                c, c0 = cost(e, key), cost(e, none)
                if c is not None: per.append({'env': e['name'], 'library_cost': c, 'no_library_cost': c0, 'censored': c0 is None, 'multiple': (c0 or big) / c})
        m = sorted(p['multiple'] for p in per); cen = sum(p['censored'] for p in per)
        out['multiples'][g] = {'environments': len(per), 'censored_at_big': cen, 'median': round(med(m), 1), 'min': round(m[0], 1), 'max': round(m[-1], 1),
                               'median_is_a_lower_bound': cen > len(per) / 2,
                               'uncensored_only': {'n': len(per) - cen, 'median': (lambda u: u and round(med(u), 1))([p['multiple'] for p in per if not p['censored']])},
                               'share_at_least': {str(k): round(sum(x >= k for x in m) / len(m), 3) for k in (2, 10, 50, 100)}}
        # the smallest recorded no-library budget that reaches as many environments as the library does at b
        nl = sorted((cost(e, none) or 10 ** 18) for w in W for e in w['envs'] if e['grp'] == g)
        out['matching_budget'][g] = {}
        for b in ladder:
            need = S['summary']['reach'][g]['G'][str(b)]
            match = nl[need - 1] if need and nl[need - 1] <= big else None
            out['matching_budget'][g][str(b)] = {'library_reaches': need, 'no_library_budget_needed': match if need else 0,
                                                 'ratio': (round(match / b, 1) if match else (f'more than {big // b}' if need else None))}
    return out


# ------------------------------------------------------------------------------------------------- 2, 3 on calibration worlds
def job(a):
    W, env, lib, cap, tag = a
    t0 = time.process_time(); r = R.reach(W, env, lib, cap); cpu = time.process_time() - t0
    return {'tag': tag, 'world': W['world'], 'env': env['name'], 'grp': env['grp'], 'library_moves': len(lib), 'cap': cap, 'cpu': round(cpu, 4),
            **{k: r[k] for k in ('found', 'cost', 'used', 'moves', 'oversize', 'macro_attempts')}, 'spec': r['spec']}


def calibration(pool, n, cap=16000):
    Ws = [W for W in pool.map(R.world, range(CAL_FIRST, CAL_FIRST + 3 * n)) if W is not None][:n]
    by = lambda W, g: [e for e in W['envs'] if e['grp'] == g]
    s1 = pool.map(job, [(W, e, [], cap, 'NONE') for W in Ws for e in by(W, 'g1')], chunksize=1)
    A1 = {W['world']: [r['spec'] for r in s1 if r['world'] == W['world'] and r['found']] for W in Ws}
    L1 = {w: R.macros(a) for w, a in A1.items()}
    s2 = pool.map(job, [(W, e, lib, cap, tag) for W in Ws for e in by(W, 'g2') for tag, lib in (('NONE', []), ('G', L1[W['world']]))], chunksize=1)
    A2 = {W['world']: [r['spec'] for r in s2 if r['world'] == W['world'] and r['tag'] == 'G' and r['found']] for W in Ws}
    L2 = {w: R.macros(A1[w] + A2[w]) for w in A1}
    s3 = pool.map(job, [(W, e, lib, cap, tag) for W in Ws for e in by(W, 'g3')
                        for tag, lib in (('NONE', []), ('G', L2[W['world']]), ('G1', L1[W['world']]))], chunksize=1)
    rp = {W['world']: R.rand_pool(W) for W in Ws}
    rnd = lambda W, k, seed: R.macros(R.random_library(rp[W['world']], [[0, 0]] * k, seed)) if k else []
    price = pool.map(job, [(W, e, rnd(W, k, 977 * W['world'] + k), 2 * cap, f'RAND{2 * k}') for W in Ws for e in by(W, 'off2') for k in PAD], chunksize=1)
    price += pool.map(job, [(W, e, L1[W['world']], 2 * cap, 'G') for W in Ws for e in by(W, 'off2')], chunksize=1)
    dilute = pool.map(job, [(W, e, L1[W['world']] + rnd(W, k, 977 * W['world'] + 500 + k), cap, f'G+RAND{2 * k}')
                            for W in Ws for e in by(W, 'g2') for k in PAD[:-1] + (21,)], chunksize=1)
    return Ws, s1 + s2 + s3, price, dilute


def timing_summary(rows):
    out = {}
    for g in ('g1', 'g2', 'g3'):
        for tag in ('NONE', 'G', 'G1'):
            rs = [r for r in rows if r['grp'] == g and r['tag'] == tag]
            if not rs: continue
            steps = sum(r['used'] for r in rs); cpu = sum(r['cpu'] for r in rs)
            out[f'{g}|{tag}'] = {'constructions': len(rs), 'reached': sum(r['found'] for r in rs), 'steps': steps, 'cpu_seconds': round(cpu, 1),
                                 'cpu_ms_per_step': round(1000 * cpu / max(1, steps), 3),
                                 'median_cpu_seconds_when_reached': (lambda x: x and round(med(x), 3))([r['cpu'] for r in rs if r['found']])}
    for g in ('g2', 'g3'):                                           # paired: the same environment under both arms
        N = {r['env']: r for r in rows if r['grp'] == g and r['tag'] == 'NONE'}; pairs = []
        for r in rows:
            if r['grp'] == g and r['tag'] == 'G' and r['found']:
                n = N[r['env']]; pairs.append({'steps': n['used'] / r['used'], 'cpu': n['cpu'] / max(r['cpu'], 1e-4), 'censored': not n['found']})
        out[f'{g}|multiple'] = {'pairs': len(pairs), 'no_library_not_reached_at_cap': sum(p['censored'] for p in pairs),
                                'median_step_multiple': pairs and round(med([p['steps'] for p in pairs]), 1),
                                'median_cpu_multiple': pairs and round(med([p['cpu'] for p in pairs]), 1)}
    return out


def size_summary(rows, base):
    """Per library size: environments reached at the cap, median cost, and the median paired cost ratio to `base`."""
    B = {r['env']: r for r in rows if r['tag'] == base}; out = {}
    for tag in sorted({r['tag'] for r in rows}, key=lambda t: (len(t), t)):
        rs = [r for r in rows if r['tag'] == tag]
        ratio = [r['cost'] / B[r['env']]['cost'] for r in rs if r['found'] and B[r['env']]['found']]
        out[tag] = {'environments': len(rs), 'library_moves': med([r['library_moves'] for r in rs]), 'reached_at_cap': sum(r['found'] for r in rs),
                    'median_cost_when_reached': med([r['cost'] for r in rs if r['found']]),
                    'median_cost_ratio_to_' + base: ratio and round(med(ratio), 2), 'pairs_in_ratio': len(ratio),
                    'cpu_ms_per_step': round(1000 * sum(r['cpu'] for r in rs) / max(1, sum(r['used'] for r in rs)), 3)}
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('run'); ap.add_argument('out'); ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--worlds', type=int, default=4); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'audit.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'audit.json'))
    pulsar.profile(pulsar.dev_default()); rec = recount(Path(a.run))
    with Pool(a.workers) as pool: Ws, timing, price, dilute = calibration(pool, a.worlds)
    res = {'status': 'audit of REACH-0; recount from recorded rows; timing and size on calibration worlds only; development only',
           'run': str(a.run), 'calibration_worlds': [W['world'] for W in Ws], 'recount': rec, 'timing': timing_summary(timing),
           'price_on_never_met_targets': size_summary(price, 'RAND0'), 'gain_under_a_growing_library': size_summary(dilute, 'G+RAND0'),
           'stamp': pulsar.stamp(CAL_FIRST, 16000)}
    (out / 'audit.json').write_text(json.dumps(res, indent=1)); (out / 'rows.json').write_text(json.dumps({'timing': timing, 'price': price, 'dilute': dilute}, indent=1))
    print('mismatches', len(rec['mismatches'])); print(json.dumps(rec['multiples'])); print(json.dumps(rec['matching_budget']))
    for k in ('timing', 'price_on_never_met_targets', 'gain_under_a_growing_library'):
        print(k)
        for kk, v in res[k].items(): print(' ', kk, json.dumps(v))


if __name__ == '__main__':
    main()
