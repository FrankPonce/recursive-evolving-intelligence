"""Architecture audit before IE-2, from RECORDED data only (no session, probe, evaluation or timing is run).

Inputs: results/ie0-signal-2026-12-04/features.json (per environment: the true encoding and 200 seeded random other
candidates, each with inv/sol task counts for 252 signatures over 8 tasks) and results/ie1-2026-12-04 (sessions,
priors). Ranks below are among those 201 sampled candidates, not among the ~3,000 of a session.

  1. selective evaluation: recall of the true encoding when only k of the 27 level-1 signatures are evaluated
  2. applicability: where the IE-1 prior helps or harms, and whether a label-free check on a small scored sample
     predicts it
  3. mechanism language: the organism's own enumerated programs used as rankers of the count vector (the engineer's
     `both` policy is one of them); selected on the generated environments, read on the human-authored ones

Usage: python examples/ie_arch_audit.py [OUT_DIR]
"""
import json
import random
import statistics as st
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import witnesses as W  # noqa: E402
import ie0_signal as S0  # noqa: E402

F0 = ROOT / 'results/ie0-signal-2026-12-04/features.json'
R1 = ROOT / 'results/ie1-2026-12-04'
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'results/ie-arch-audit-2026-12-04')
L1 = 27                                    # level-1 signatures come first in the recorded list
DEV = ('bits', 'runs', 'perm', 'grid')


def rank(rows, key):
    """Mid-rank of the true row under a score (higher first); 0 = strictly first."""
    t = next(r for r in rows if r['true']); s = key(t)
    return sum(key(r) > s for r in rows) + (sum(key(r) == s for r in rows) - 1) / 2


def bigrams(text):
    s = [(x.split('(')[0].split('^')[0].strip(), 'i' if '^-1' in x else 'f') for x in text.split(' then ')]
    t = ['^'] + [a + b for a, b in s] + ['$']
    return [f'{a}>{b}' for a, b in zip(t, t[1:])]


def main():
    data = json.load(open(F0, encoding='utf-8')); envs = data['environments']; names = data['signatures']
    prior = set(json.load(open(R1 / 'summary.json', encoding='utf-8'))['summary']['priors']['A'])
    mem = [json.loads(x) for x in open(R1 / 'memory.jsonl', encoding='utf-8')]
    out = {'note': 'recorded data only; ranks among the true encoding and 200 sampled candidates per environment', 'environments': [e['env'] for e in envs]}
    lv1 = lambda r, keep=None: sum(r['f'][2 * k] + r['f'][2 * k + 1] for k in (keep if keep is not None else range(L1)))

    # ---- 0. cost structure from the recorded sessions: CPU per scored candidate against the number of tasks
    per = {}
    for r in mem:
        s = r['plan'].get('stages') or []
        if r['body'].get('order') == 'screen' and len(s) == 1 and r['body']['stages'][0]['level'] == 1 and s[0]['scored']:
            per.setdefault(r['body']['stages'][0]['tasks'] or r['tasks'], []).append(1000 * r['cost_cpu']['scoring'] / s[0]['scored'])
    out['ms_per_candidate_by_tasks_level1'] = {k: {'sessions': len(v), 'mean_ms': round(st.mean(v), 1)} for k, v in sorted(per.items())}

    # ---- 1. selective evaluation
    fire = [sum(1 for e in envs for r in e['rows'] if r['f'][2 * k] != e['raw'][2 * k] or r['f'][2 * k + 1] != e['raw'][2 * k + 1]) for k in range(L1)]
    live = [k for k in range(L1) if fire[k]]
    sel = {'signatures_that_never_differ_from_raw': [names[k] for k in range(L1) if not fire[k]], 'live': len(live)}
    rr = random.Random(3); curve = {}
    for k in (27, 14, 7, 3):
        top1 = top10 = 0; n = 0
        for _ in range(1 if k == 27 else 200):
            keep = list(range(L1)) if k == 27 else rr.sample(range(L1), k)
            for e in envs:
                x = rank(e['rows'], lambda r: lv1(r, keep)); top1 += x < 1; top10 += x < 10; n += 1
        curve[k] = {'cost_share': round(k / L1, 2), 'true_first': round(16 * top1 / n, 1), 'true_in_top10': round(16 * top10 / n, 1)}
    sel['random_subsets_of_k_signatures_out_of_16_environments'] = curve
    sel['live_only'] = {'true_first': sum(rank(e['rows'], lambda r: lv1(r, live)) < 1 for e in envs), 'cost_share': round(len(live) / L1, 2)}
    sel['zero_gain_share_of_candidates'] = round(st.mean(st.mean(lv1(r) <= sum(e['raw'][:2 * L1]) for r in e['rows'] if not r['true']) for e in envs), 2)
    out['selective_evaluation'] = sel

    # ---- 2. applicability of the IE-1 prior
    app = {}
    for e in envs:
        rows = e['rows']
        for r in rows: r['hit'] = sum(b in prior for b in bigrams(r['text'])) / (len(r['text'].split(' then ')) + 1)
        t = next(r for r in rows if r['true']); base = rank(rows, lv1)
        by_prior = sorted(rows, key=lambda r: -r['hit']); half = {id(r) for r in by_prior[:int(0.55 * len(rows))]}
        in_half = id(t) in half
        hp = rank([r for r in rows if id(r) in half], lv1) if in_half else None
        rs = random.Random(11); pilot = rs.sample([r for r in rows if not r['true']], 40)         # label-free: scored whatever the prior says
        hi = [lv1(r) for r in pilot if r['hit'] >= 0.5]; lo = [lv1(r) for r in pilot if r['hit'] < 0.5]
        gate = (st.mean(hi) - st.mean(lo)) if hi and lo else None
        app[e['env']] = {'true_text': t['text'], 'true_prior_hit': round(t['hit'], 2), 'share_of_candidates_with_hit_at_least_true': round(st.mean(r['hit'] >= t['hit'] for r in rows), 2),
                         'rank_all_scored': base, 'rank_all_scored_prior_breaks_ties': rank(rows, lambda r: (lv1(r), r['hit'])),
                         'half_budget_prior_first': {'true_scored': in_half, 'rank_among_scored': hp},
                         'pilot_gain_of_prior_favoured_minus_rest': None if gate is None else round(gate, 2), 'gate_says_use_prior': bool(gate and gate > 0)}
    out['prior_applicability'] = app
    # a second label-free check: is an environment's raw signature profile close to the generated ones (leave-one-out)?
    prof = {e['env']: [x / len(e['task_levels']) for x in e['raw']] for e in envs}; truth = {e['env']: set(bigrams(next(r for r in e['rows'] if r['true'])['text'])) for e in envs}
    dist = lambda a, b: sum(abs(x - y) for x, y in zip(prof[a], prof[b]))
    jac = lambda a, b: len(truth[a] & truth[b]) / len(truth[a] | truth[b])
    gen_names = [e['env'] for e in envs if e['env'] not in DEV]; near = {}
    for e in envs:
        n = e['env']; others = [g for g in gen_names if g != n]; nn = min(others, key=lambda g: dist(n, g))
        near[n] = {'nearest_generated': nn, 'distance': round(dist(n, nn), 2), 'truth_overlap_with_nearest': round(jac(n, nn), 2),
                   'truth_overlap_mean_over_generated': round(st.mean(jac(n, g) for g in others), 2), 'prior_harms_at_half_budget': not app[n]['half_budget_prior_first']['true_scored']}
    out['raw_profile_similarity'] = near

    # ---- 3. the organism's own programs as rankers of the level-1 count vector
    with W.substrate():
        progs = S0.signatures(2); table = {}
        for e in envs:
            for r in e['rows']: r['v'] = r['f'][:2 * L1]
        for q in progs:
            vals = []; ok = True
            for e in envs:
                row = []
                for r in e['rows']:
                    a = S0._run(q, r['v']); a = None if a is None else json.loads(a)
                    if not isinstance(a, int) or isinstance(a, bool): ok = False; break
                    row.append(a)
                if not ok: break
                vals.append(row)
            if ok and any(len(set(v)) > 1 for v in vals): table[S0.dump(q)] = vals
    res = {}
    for name, vals in table.items():
        rk = []
        for e, v in zip(envs, vals):
            for r, a in zip(e['rows'], v): r['s'] = a
            rk.append(min(rank(e['rows'], lambda r: r['s']), rank(e['rows'], lambda r: -r['s'])))      # a ranker may order either way
        res[name] = rk
    gen = [i for i, e in enumerate(envs) if e['env'] not in DEV]; dev = [i for i, e in enumerate(envs) if e['env'] in DEV]
    score = lambda rk, idx: (sum(rk[i] < 1 for i in idx), -round(st.mean(rk[i] for i in idx), 1))
    order = sorted(res, key=lambda n: score(res[n], gen), reverse=True)
    human = '["sum",["input"]]'
    show = lambda n: {'program': n, 'generated_true_first_of_12': score(res[n], gen)[0], 'generated_mean_rank': -score(res[n], gen)[1],
                      'dev_ranks': {envs[i]['env']: res[n][i] for i in dev}}
    out['programs_as_rankers'] = {'programs_enumerated': len(progs), 'integer_valued_and_not_constant': len(res), 'distinct_rank_profiles': len({tuple(v) for v in res.values()}),
                                  'engineer_policy_both_is_the_program': human, 'engineer': show(human) if human in res else None,
                                  'best_on_generated': [show(n) for n in order[:8]],
                                  'better_than_engineer_on_generated': sum(score(res[n], gen) > score(res[human], gen) for n in res) if human in res else None,
                                  'best_on_dev_in_hindsight': [show(n) for n in sorted(res, key=lambda n: st.mean(res[n][i] for i in dev))[:5]]}

    OUT.mkdir(parents=True, exist_ok=True); json.dump(out, open(OUT / 'audit.json', 'w', encoding='utf-8'), indent=1)
    print('ms per candidate by tasks (level 1):', out['ms_per_candidate_by_tasks_level1'])
    print('selective:', json.dumps(sel, indent=1))
    for k, v in app.items(): print(k.ljust(6), json.dumps({a: b for a, b in v.items() if a != 'true_text'}))
    print(json.dumps(out['programs_as_rankers'], indent=1))


if __name__ == '__main__':
    main()
