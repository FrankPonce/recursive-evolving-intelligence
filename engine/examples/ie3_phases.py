"""Hierarchical search over declared phases, ladder DEV test (design: docs/INVENTION_ENGINE.md 27.3 and its amendment).

Phases are the stones GRAVITY-0 recorded as kept by the frozen rule. Level 1: every sequence of 1..3 stones applied to a
target's encoded examples (one charged step per application), ordered by generic-coder gain of the result (no
reference). Level 2: the frozen constructor with no library on each sequence's output, INNER steps each, in that order,
until the total budget is spent. Compared with FLAT (the same stones as macros everywhere), the best sub-library and no
stones, all read from GRAVITY-0's tables at the same total budget. Development only.

Usage: python examples/ie3_phases.py OUT --gravity results/ie3-gravity-judge1-2026-12-04 [--budget 12000] [--workers 16]
"""
import argparse
import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import ie3_ladder as L  # noqa: E402
import ie3_reach as R  # noqa: E402
from exnihilo import pulsar  # noqa: E402

INNER, DEPTH = 1000, 3


def apply_seq(vals, seq):
    for s in seq:
        vals = R._apply(vals, s)
        if vals is None: return None
    return vals


def phase_target(a):
    env, stones, budget = a; pulsar.profile(pulsar.dev_default())
    xs = env['xs'][:R.N_ACQ]; raw = R.bits_generic(xs); spent = 0; seqs = []
    for d in range(1, DEPTH + 1):
        for seq in itertools.product(range(len(stones)), repeat=d):
            v = apply_seq(xs, [stones[i] for i in seq]); spent += 1
            if v is not None: seqs.append((raw - R.bits_generic(v), seq))
    seqs.sort(key=lambda t: (-t[0], len(t[1]), t[1])); explored = 0
    order = seqs + [(0, ())]                                          # plain search (no phase) last
    for g, seq in order:
        if spent >= budget: break
        specs = [stones[i] for i in seq]; cap = min(INNER, budget - spent)
        vals = apply_seq(env['xs'], specs) if specs else env['xs']
        if vals is None: continue
        cands, rep = R.construct(vals[:R.N_ACQ], vals[R.N_ACQ:], [], cap, keep=True, measure=True)
        spent += rep['used']; explored += 1
        for c in cands:
            full = [st for sp in specs for st in sp] + c['spec']                # a stone is a list of steps
            if L.is_reference(env, full): return {'env': env['name'], 'reached': True, 'cost': spent - rep['used'] + c['cost'], 'sequence_len': len(seq), 'explored': explored}
        if specs and L.is_reference(env, [st for sp in specs for st in sp]): return {'env': env['name'], 'reached': True, 'cost': spent, 'sequence_len': len(seq), 'explored': explored}
    return {'env': env['name'], 'reached': False, 'cost': spent, 'explored': explored}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--gravity', required=True); ap.add_argument('--budget', type=int, default=12000)
    ap.add_argument('--workers', type=int, default=16); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    g = Path(a.gravity); meta = json.loads((g / 'worlds.json').read_text()); summ = json.loads((g / 'summary.json').read_text())
    pulsar.profile(pulsar.dev_default())
    with Pool(a.workers) as pool:
        Ws = {W['world']: W for W in pool.map(R.world, [int(w) for w in meta]) if W is not None}
        jobs = []
        for w, m in meta.items():
            stones = R.macros([s['spec'] for s in m['stones']])          # both directions, as the ladder offers them
            for e in Ws[int(w)]['envs']:
                if e['grp'] == 'g3': jobs.append((L.batch_env(Ws[int(w)], e), stones, a.budget))
        res = pool.map(phase_target, jobs, chunksize=1)
    T = len(res); reached = sum(r['reached'] for r in res); b = str(a.budget)
    G = summ['readings'].get(b, {}).get('G4', {})
    by = {}
    for r in res: w = r['env'].split('_')[0][1:]; by.setdefault(w, [0, 0]); by[w][0] += r['reached']; by[w][1] += 1
    out_s = {'status': 'hierarchical phases, ladder, DEVELOPMENT ONLY', 'budget': a.budget, 'targets': T, 'PHASES': reached,
             'FLAT_from_gravity': G.get('full'), 'BEST_SUBLIBRARY_oracle': G.get('possession'), 'NONE': G.get('empty'), 'by_world': by,
             'mean_sequences_explored': round(sum(r['explored'] for r in res) / T, 1), 'stamp': pulsar.stamp(0, a.budget)}
    (out / 'summary.json').write_text(json.dumps(out_s, indent=1)); (out / 'rows.json').write_text(json.dumps(res))
    print(json.dumps({k: v for k, v in out_s.items() if k != 'stamp'}))


if __name__ == '__main__':
    main()
