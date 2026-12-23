"""Pool MS1-A live results across lineages (v1: 'solved' = visible-case consistent; v2: 'valid' = hidden-case valid).

  python examples/ms1_pool.py RESULTS_DIR OUT.json
"""
import json
import random
import sys
from pathlib import Path


def boot(d, n=10000, seed=0):
    rng = random.Random(seed); k = len(d); ms = sorted(sum(rng.choice(d) for _ in range(k)) / k for _ in range(n))
    return [round(ms[int(.025 * n)], 2), round(ms[int(.975 * n)], 2)]


def main(argv):
    root = Path(argv[0]); live = []; ctl = []
    for d in sorted(root.glob('seed*')):
        if (d / 'live.json').exists():
            live.append(json.loads((d / 'live.json').read_text(encoding='utf-8')))
            ctl.append(json.loads((d / 'controllers.json').read_text(encoding='utf-8')))
    key = 'valid' if 'valid' in next(iter(live[0]['summary'].values())) else 'solved'
    arms = [a for a in live[0]['summary'] if not a.startswith('R1_')]
    per = {a: [L['summary'][a][key] for L in live] for a in arms}
    if 'R1_live_mean' in live[0]['summary']: per['R1_live_mean'] = [L['summary']['R1_live_mean'][key] for L in live]
    strongest = [c.get('strongest_human_on_ctl') for c in ctl]
    if all(strongest): per['H*_strongest_on_ctl'] = [L['summary'][s][key] for L, s in zip(live, strongest)]
    sim = {a: [c['sim'][a]['test'][0] for c in ctl] for a in arms if a in ctl[0]['sim']}
    pairs = {}
    for a in ('C1', 'C2', 'P'):
        for b in ('H1_portfolio', 'H2_interleave', 'H3_relevance', 'H*_strongest_on_ctl', 'P', 'R1_live_mean'):
            if a == b or b not in per: continue
            d = [x - y for x, y in zip(per[a], per[b])]; tot = sum(per[b])
            pairs[f'{a}-{b}'] = {'per_lineage': [round(x, 2) for x in d], 'mean': round(sum(d) / len(d), 2), 'ci95': boot(d),
                                 'relative_pct': round(100 * sum(d) / tot, 1) if tot else None,
                                 'better': sum(x > 0 for x in d), 'worse': sum(x < 0 for x in d)}
    disc = [{'record_ctl': c.get('record_cpu_seconds_ctl', c.get('record_cost_ctl')), 'search': c.get('discovery_search_seconds', c.get('discovery_search_cpu_seconds'))} for c in ctl]
    out = {'endpoint': key, 'lineages': [L['seed'] for L in live], 'tasks_per_lineage': 80, 'totals': {a: round(sum(v), 2) for a, v in per.items()},
           'per_lineage': per, 'sim_test_per_lineage': sim, 'strongest_human_on_ctl': strongest, 'paired': pairs, 'discovery_cost': disc,
           'controllers': {L['seed']: {k: c['controllers'][k] for k in ('P', 'C1', 'C2')} for L, c in zip(live, ctl)}}
    Path(argv[1]).write_text(json.dumps(out, indent=1), encoding='utf-8')
    print('endpoint', key, 'lineages', out['lineages']); print('totals', out['totals']); print('sim totals', {a: sum(v) for a, v in sim.items()})
    print('strongest human (ctl)', strongest)
    for k, v in pairs.items(): print(k, v)


if __name__ == '__main__':
    main(sys.argv[1:])
