"""NATIVE-LOOKUP verdict under PLAN.md (frozen).      python verdict.py OUT [--smoke]      prints verdict.md; exit 1 if a gate fails"""
import importlib.util
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location('peer_meter_verdict', HERE.parent / 'PEER-METER' / 'verdict.py'); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
LIMIT, STREAM = 0.03, 'FIXED__S0-S3_XYZW.jsonl'


def main():
    out = Path(sys.argv[1]); smoke = '--smoke' in sys.argv; p = print; gates = {}
    ids = {json.loads(x)['id'] for x in open(out / 'tasks' / 'all.jsonl', encoding='utf-8') if x.strip()}
    R = {a: [V.rows(out / f'{a}_{i}') for i in (1, 2, 3)] for a in ('BASE', 'NEW')}; ref = R['BASE'][0]
    gates['every task has a row in all six runs, no error rows'] = all(set(r) == ids and not any('error' in x for x in r.values()) for a in R for r in R[a]) and (smoke or len(ids) == 724)
    bad = {f'{a}_{i + 1}': V.identical(ref, r) for a in R for i, r in enumerate(R[a])}
    same_label = len({x.get('accounting') for a in R for r in R[a] for x in r.values()}) == 1
    gates['all six runs have the same rows and accounting label'] = not any(bad.values()) and same_label
    C = {a: {x['id']: x for x in V.load(out / f'counters_{a}.jsonl')} for a in R}
    diff = sorted(i for i in ids if C['BASE'].get(i) != C['NEW'].get(i)); gates['every work counter of every task is the same'] = set(C['BASE']) == ids and not diff
    KEYS = V.module(HERE.parent / 'PEER-METER' / 'life_keys.py').KEYS
    L = {a: [{k: x.get(k) for k in KEYS} for x in V.load(out / f'life_{a}' / STREAM)] for a in R}
    gates['one lifelong stream has the same rows'] = bool(L['BASE']) and L['BASE'] == L['NEW'] and (smoke or sum(x['kind'] == 'session' for x in L['NEW']) == 8)
    U = {a: json.loads((out / f'suite_{a}.json').read_text(encoding='utf-8')) for a in R}
    fresh = {m: b for m, r in U['NEW'].items() for b in [sorted(set(r['bad']) - set(U['BASE'].get(m, {'bad': []})['bad']))] if b}
    fewer = [m for m, r in U['BASE'].items() if not r['bad'] and U['NEW'].get(m, {'ran': 0})['ran'] < r['ran']]
    gates['no unit test fails that passes at the base'] = not fresh and not fewer
    logs = ''.join((out / f).read_text(encoding='utf-8') if (out / f).exists() else '' for f in ('check_suite.log', 'check_724.log'))
    n = {k: sum(int(x) for x in re.findall(rf'\b{k}=(\d+)', logs)) for k in ('hit', 'miss', 'plain')}
    broken = [x for x in logs.splitlines() if x.startswith('CHANGED')]; gates['no table changed without a version (debug mode)'] = not broken and n['hit'] > 0
    W = {a: [sum(x['wall_s'] for x in r.values()) for r in R[a]] for a in R}; M = {a: statistics.median(W[a]) for a in R}; cut = 1 - M['NEW'] / M['BASE']
    p('| arm | wall s, sum over the tasks, runs 1 / 2 / 3 | median | CPU s |\n|---|---|---|---|')
    for a in R: p('| {} | {} | {:.1f} | {} |'.format(a, ' / '.join(f'{w:.1f}' for w in W[a]), M[a], ' / '.join(f'{sum(x["cpu_s"] for x in r.values()):.1f}' for r in R[a])))
    p(f'\nMedian wall time: {100 * cut:.1f} % less (needed {100 * LIMIT:.0f} %).')
    p(f'Debug mode: {n["hit"]} fast answers compared, {n["miss"]} rebuilt after a change, {n["plain"]} on plain tables (processes that wrote their counts).')
    p(f'Unit suites: BASE {sum(r["ran"] for r in U["BASE"].values())} tests, NEW {sum(r["ran"] for r in U["NEW"].values())}; failing in both: {sorted(m for m, r in U["NEW"].items() if r["bad"] and m not in fresh)}\n')
    for k, v in gates.items(): p(f'- gate, {k}: {"PASS" if v else "FAIL"}')
    for k, b in bad.items():
        if b: p(f'  - {k}: {len(b)} rows differ from BASE_1, first {b[:3]}')
    if diff: p(f'  - counters: {len(diff)} tasks, first {diff[:3]}')
    if fresh or fewer: p(f'  - tests: {fresh} {fewer}')
    for b in broken[:5]: p(f'  - {b}')
    ok = all(gates.values()); v = 'NO VERDICT (a gate failed)' if not ok else 'ADOPT' if cut >= LIMIT else 'DO NOT ADOPT (too little wall time saved)'
    p(f'\n**{"SMOKE, no verdict; gates " + ("pass" if ok else "FAIL") if smoke else "VERDICT: " + v}**')
    (out / 'verdict.json').write_text(json.dumps({'wall_s': W, 'median': M, 'cut': cut, 'gates': gates, 'debug': n, 'verdict': None if smoke else v}, indent=1), encoding='utf-8')
    return 0 if ok else 1


if __name__ == '__main__': sys.exit(main())
