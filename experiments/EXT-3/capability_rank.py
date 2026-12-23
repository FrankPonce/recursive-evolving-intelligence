"""EXT-3 capability ranking (development directive, Astra 2026-12-20): which capability next?

score(phase) = (development problems newly representable with that phase alone) x (expected solve rate once
representable). The first factor comes from compat_audit.py --packing (per-task phase requirements on the development
split; aggregate counts on the full benchmarks). The second is a PRIOR until the capability exists: REI's measured
hidden-valid accuracy on the compatible development subset of the same source (pilot_rei_dev_10s.json and
pilot_rei_dev_p2_10s.json). Sources without hidden tests (LCB) or without compatible tasks use the pooled EvalPlus prior,
flagged as such. After each coverage step the measured solve counts replace the prior (--measured FILE: {phase: solved}).
Direct function induction only (examples in, function out); natural-language programming is a separate track.

    python -I experiments/EXT-3/capability_rank.py --audit experiments/EXT-3/results/compat_audit_p2.json \
        --out experiments/EXT-3/results/capability_rank.json
"""
import argparse
import json
from math import sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = {'mbppplus': 'mbppplus', 'humanevalplus': 'humanevalplus', 'lcb_v6': 'lcb_v6', 'list_functions': 'list_functions'}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); r = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - r) / d, 3), round((c + r) / d, 3))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--audit', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--pilots', default=f"{HERE / 'results' / 'pilot_rei_dev_10s.json'},{HERE / 'results' / 'pilot_rei_dev_p2_10s.json'}")
    ap.add_argument('--measured', default=None, help='JSON {phase: {"unlocked": n, "solved": k}} measured after a coverage step')
    a = ap.parse_args(argv)
    audit = json.load(open(a.audit, encoding='utf-8'))
    phases = audit['phases']
    # priors: REI's compatible-subset hidden-valid accuracy per source (dev; 10 reference s)
    solved, scored = {}, {}
    seen = set()
    for f in a.pilots.split(','):
        for r in json.load(open(f, encoding='utf-8'))['rows']:
            if r['id'] in seen or not r.get('n_hidden'):
                continue
            seen.add(r['id']); s = r['id'].split('/')[0]
            scored[s] = scored.get(s, 0) + 1; solved[s] = solved.get(s, 0) + bool(r.get('hidden_kernel'))
    pooled_k = solved.get('mbppplus', 0) + solved.get('humanevalplus', 0)
    pooled_n = scored.get('mbppplus', 0) + scored.get('humanevalplus', 0)
    prior = {}
    for s in ('mbppplus', 'humanevalplus', 'lcb_v6'):
        if scored.get(s, 0) >= 10:
            prior[s] = {'rate': solved[s] / scored[s], 'basis': f'REI dev compatible {solved[s]}/{scored[s]}', 'ci95': wilson(solved[s], scored[s])}
        else:
            prior[s] = {'rate': pooled_k / pooled_n if pooled_n else 0.0, 'ci95': wilson(pooled_k, pooled_n),
                        'basis': f'pooled EvalPlus {pooled_k}/{pooled_n} (own sample {solved.get(s, 0)}/{scored.get(s, 0)} too small or unscored)'}
    measured = json.load(open(a.measured)) if a.measured else {}
    rows = []
    for ph in phases:
        dev_single = {b: v['dev']['phase_single'][ph] for b, v in audit['benchmarks'].items() if isinstance(v, dict)}
        full_single = {b: v['all']['phase_single'][ph] for b, v in audit['benchmarks'].items() if isinstance(v, dict)}
        exp = sum(n * prior.get(b, {'rate': 0})['rate'] for b, n in dev_single.items())
        row = {'phase': ph, 'dev_newly_representable': sum(dev_single.values()), 'dev_by_source': dev_single,
               'full_newly_representable': sum(full_single.values()), 'full_by_source': full_single,
               'expected_dev_solved_prior': round(exp, 2)}
        if ph in measured:
            row['measured'] = measured[ph]; row['score'] = measured[ph]['solved']
        else:
            row['score'] = round(exp, 2)
        rows.append(row)
    # combinations that unlock the most problems (dev + full), including the unlisted float and bound gaps
    combos = {}
    for b, v in audit['benchmarks'].items():
        if not isinstance(v, dict): continue
        for key, n in v['all']['phase_sets'].items():
            c = combos.setdefault(key, {'full': 0, 'dev': 0}); c['full'] += n
        for key, n in v['dev']['phase_sets'].items():
            combos.setdefault(key, {'full': 0, 'dev': 0})['dev'] += n
    top = sorted(combos.items(), key=lambda kv: -kv[1]['full'])[:12]
    rows.sort(key=lambda r: -r['score'])
    rep = {'ranking': rows, 'priors': prior, 'top_requirement_sets': [{'needs': k, **v} for k, v in top],
           'note': 'score = dev newly representable x prior solve rate (measured solves replace it after each coverage step); '
                   '3F (state machines, graphs) cannot be detected from argument types, so it shows 0 here; '
                   'stdin problems are mapped to 3G and their prior is an upper bound'}
    Path(a.out).write_text(json.dumps(rep, indent=1), encoding='utf-8')
    for r in rows:
        print(f"{r['phase']}: dev +{r['dev_newly_representable']} (full +{r['full_newly_representable']}), score {r['score']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
