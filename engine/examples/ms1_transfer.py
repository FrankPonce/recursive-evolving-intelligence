"""MS1-A transfer (Astra): do discovered schedules transfer between lineages, so acquisition need not be repaid per
lineage? Uses the MS1-A v2 recorded traces and the validity-aware simulation (v2 simulation matched live: H2 213 vs 214).

For each target lineage B (test split, 80 tasks):
  own       B's own P / C1 (acquired on B's control tasks)
  foreign   every other lineage A's P / C1 applied to B (mean over A)
  pooled    leave-B-out: P selected on the control tasks of all OTHER lineages pooled (one acquisition for all)
  human     H2_interleave (the strongest frozen human controller in 6/7 lineages)

  python examples/ms1_transfer.py results/ms1a-v2-2026-12-01 OUT.json
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ms1_controller as V1  # noqa: E402
import ms1_controller_v2 as V2  # noqa: E402

V1.simulate = V2.simulate


def boot(d, n=10000, seed=0):
    rng = random.Random(seed); k = len(d); ms = sorted(sum(rng.choice(d) for _ in range(k)) / k for _ in range(n))
    return [round(ms[int(.025 * n)], 2), round(ms[int(.975 * n)], 2)]


def main(argv):
    root = Path(argv[0]); L = {}
    for d in sorted(root.glob('seed*')):
        rec = json.loads((d / 'record.json').read_text(encoding='utf-8')); ctl = json.loads((d / 'controllers.json').read_text(encoding='utf-8'))
        L[rec['seed']] = {'ctl': [r for r in rec['rows'] if r['split'] == 'ctl'], 'test': [r for r in rec['rows'] if r['split'] == 'test'],
                          'P': ctl['controllers']['P'], 'C1': ctl['controllers']['C1']}
    scheds = V1.schedules(); rows = {}
    for b in L:
        ev = lambda c: V1.evaluate(c, L[b]['test'])[0]
        others = [a for a in L if a != b]
        pool_ctl = [r for a in others for r in L[a]['ctl']]
        pooledP = [max(scheds, key=lambda s: V1.evaluate([s], pool_ctl)[0])]
        rows[b] = {'own_P': ev(L[b]['P']), 'own_C1': ev(L[b]['C1']), 'H2': ev(V1.HUMAN['H2_interleave']),
                   'foreign_P': sum(ev(L[a]['P']) for a in others) / len(others), 'foreign_C1': sum(ev(L[a]['C1']) for a in others) / len(others),
                   'pooled_P': ev(pooledP), 'pooled_P_schedule': pooledP}
        print(b, {k: v for k, v in rows[b].items() if k != 'pooled_P_schedule'})
    pairs = {}
    for a, c in (('foreign_P', 'own_P'), ('pooled_P', 'own_P'), ('foreign_P', 'H2'), ('pooled_P', 'H2'), ('own_P', 'H2'), ('foreign_C1', 'own_C1')):
        d = [rows[b][a] - rows[b][c] for b in rows]
        pairs[f'{a}-{c}'] = {'mean': round(sum(d) / len(d), 2), 'ci95': boot(d), 'better': sum(x > 0 for x in d), 'worse': sum(x < 0 for x in d)}
    out = {'status': 'development (simulation on recorded v2 traces)', 'per_lineage': rows, 'paired': pairs,
           'totals': {k: round(sum(rows[b][k] for b in rows), 1) for k in ('own_P', 'own_C1', 'foreign_P', 'foreign_C1', 'pooled_P', 'H2')}}
    Path(argv[1]).write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(out['totals']); [print(k, v) for k, v in pairs.items()]


if __name__ == '__main__':
    main(sys.argv[1:])
