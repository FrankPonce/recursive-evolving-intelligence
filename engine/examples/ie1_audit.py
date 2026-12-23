"""IE-1 audit tables from the RECORDED sessions (read-only; runs nothing, measures nothing new).

Answers the four review questions of 2026-12-04 from results/ie1-2026-12-04:
  1. policy grammar: which policies work, which fail, and how the selected one was chosen
  2. the construction priors: what they contain, what the generator used, where they moved the true encoding
  3. depth 4: generated / scored / ranked / probed
  4. cost: CPU by component per arm, CPU per scored candidate, CPU at adoption

Usage: python examples/ie1_audit.py [RUN_DIR] [OUT_DIR]
"""
import collections
import json
import statistics as st
import sys
from pathlib import Path

RUN = Path(sys.argv[1] if len(sys.argv) > 1 else 'results/ie1-2026-12-04')
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else 'results/ie1-audit-2026-12-04')
PARTS = ('construction', 'raw_probes', 'scoring', 'validation', 'probes_stage1', 'probes_stage2', 'total')


def short(b):
    tail = '+prior' if b.get('prior') else ''
    if b.get('order') != 'screen': return b['order'] + tail
    return ' > '.join(f"{g['family']}/L{g['level']}/t{g['tasks']}/k{g['keep']}" for g in b['stages']) + tail


def stages(r): return [[x.get('scored'), x.get('of')] for x in (r['plan'].get('stages') or [])]


def line(r):
    l, a = r['label'], r['adopted'] or {}
    return {'policy': short(r['body']), 'scored': stages(r), 'true_depth': l.get('true_depth'), 'true_rank': l.get('true_rank_in_order'),
            'true_probed': l.get('true_probed'), 'probes': r['probed'], 'adopted_depth': a.get('depth'), 'adopted_is_true': l.get('adopted_is_true'),
            'cpu_at_adoption': a.get('cpu_at_probe'), 'scoring_cpu': r['cost_cpu'].get('scoring', 0), 'decision_utility': r['decision'].get('utility'),
            'first_probed': [p['cid'] for p in r['probes'][:5]]}


def main():
    mem = [json.loads(x) for x in open(RUN / 'memory.jsonl', encoding='utf-8')]
    summary = json.load(open(RUN / 'summary.json', encoding='utf-8'))['summary']
    envs = json.load(open(RUN / 'environments.json', encoding='utf-8'))
    out = {'source': str(RUN).replace('\\', '/'), 'sessions': len(mem), 'note': 'derived from recorded sessions only; nothing was re-run'}

    # 1. grammar: outcome of every policy in the first elimination round (one environment), then the final ranking
    first = envs['phase1'][0]; p1 = [r for r in mem if r['phase'] == 1]
    rnd = {short(r['body']): line(r) for r in p1 if r['env'] == first}
    works = sorted(k for k, v in rnd.items() if v['adopted_depth']); fails = sorted(k for k in rnd if k not in works)
    out['grammar'] = {'round1_environment': first, 'adopting': works, 'not_adopting': fails, 'round1': rnd,
                      'final_ranking': summary['phase1']['rounds'][-1]['ranking'],
                      'phase1_by_environment': {e: {'sessions': sum(r['env'] == e for r in p1), 'adopted': sum(bool(r['adopted']) for r in p1 if r['env'] == e)} for e in envs['phase1']},
                      'randpol_draws': {r['env']: line(r) for r in mem if r['phase'] == 2 and r['arm'] == 'RANDPOL'}}

    # 2. priors against what the generator used
    use = collections.Counter(s[0] for e in envs['procedural'] for s in e['coding'])
    pa, pb = summary['priors']['A'], summary['priors']['B']
    out['priors'] = {'A': pa, 'B': pb, 'shared': len(set(pa) & set(pb)), 'only_A': sorted(set(pa) - set(pb)), 'only_B': sorted(set(pb) - set(pa)),
                     'generator_primitive_use': use.most_common(), 'generator_depths': dict(collections.Counter(e['coding_depth'] for e in envs['procedural'])),
                     'generator_kinds': dict(collections.Counter(e['kind'] for e in envs['procedural']))}

    # 3. phase 3, per environment and arm (full and half budget)
    p3 = collections.defaultdict(dict)
    for r in mem:
        if r['phase'] == 3: p3[r['env']][r['arm'] + r.get('tag', '')] = dict(line(r), candidates=r['candidates'], by_depth=r['by_depth'])
    out['phase3'] = p3
    out['phase2'] = collections.defaultdict(dict)
    for r in mem:
        if r['phase'] == 2: out['phase2'][r['env']][r['arm']] = line(r)

    # 4. cost
    by = collections.defaultdict(list)
    for r in mem: by[f"p{r['phase']}:{r['arm'] if r['phase'] != 1 else r['body']['order']}{r.get('tag', '')}"].append(r)
    cost = {}
    for k, rs in sorted(by.items()):
        scored = sum(sum(x.get('scored') or 0 for x in (r['plan'].get('stages') or [])) for r in rs); cpu = sum(r['cost_cpu'].get('scoring', 0) for r in rs)
        ad = [r['adopted']['cpu_at_probe'] for r in rs if r['adopted']]
        cost[k] = dict({p: round(st.mean(r['cost_cpu'].get(p, 0) for r in rs), 1) for p in PARTS}, sessions=len(rs), mean_probes=round(st.mean(r['probed'] for r in rs), 1),
                       mean_scored=round(scored / len(rs)), ms_per_scored=round(1000 * cpu / scored, 1) if scored else None,
                       adoptions=len(ad), mean_cpu_at_adoption=round(st.mean(ad), 1) if ad else None)
    out['cost'] = cost

    OUT.mkdir(parents=True, exist_ok=True); json.dump(out, open(OUT / 'audit.json', 'w', encoding='utf-8'), indent=1, sort_keys=True)
    print(f"round 1 on {first}: {len(works)} of {len(rnd)} policies adopt; not adopting: {fails}")
    print('final ranking (adoptions, utility, CPU):', summary['phase1']['rounds'][-1]['ranking'])
    print('priors: shared', out['priors']['shared'], 'only A', out['priors']['only_A'], 'only B', out['priors']['only_B'], '| generator use', use.most_common())
    for k, c in cost.items(): print(f"{k:18s} scoring {c['scoring']:5.1f}  probes {c['probes_stage1'] + c['probes_stage2']:6.1f}  total {c['total']:6.1f}  ms/scored {c['ms_per_scored']}  CPU at adoption {c['mean_cpu_at_adoption']} (n={c['adoptions']})")
    for e in ('bits', 'runs', 'perm', 'grid'):
        print(e, {a: (v['true_rank'], v['true_probed'], v['adopted_depth']) for a, v in sorted(p3[e].items())})


if __name__ == '__main__':
    main()
