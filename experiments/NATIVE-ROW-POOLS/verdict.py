"""NATIVE-ROW-POOLS verdict under PLAN.md.      python verdict.py OUT [--smoke]      prints verdict.md; exit 1 if a gate fails"""
import collections
import importlib.util
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location('peer_meter_verdict', HERE.parent / 'PEER-METER' / 'verdict.py'); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
STREAM, ARMS, RUNS = 'FIXED__S0-S3_XYZW.jsonl', ('python', 'native'), (1, 2, 3)
LIFE_LESS, SS_MORE = 0.03, 0.01                        # needed: lifelong wall at least 3 % less, single shot at most 1 % more


def log(f):
    rows = [re.match(r'(\S+) (\S+) operators=(\d+) python=(\S+) native=(\S+)', x) for x in f.read_text(encoding='utf-8').splitlines()] if f.exists() else []
    return [(m[1], m[2], int(m[3]), float(m[4]), float(m[5])) if m else ('UNREADABLE', '', 0, 0.0, 0.0) for m in rows]


def main():
    out = Path(sys.argv[1]); smoke = '--smoke' in sys.argv; p = print; G = {}
    ids = {json.loads(x)['id'] for x in open(out / 'tasks' / 'all.jsonl', encoding='utf-8') if x.strip()}
    S = {f'{a}_{i}': V.rows(out / f'ss_{a}_{i}') for a in ARMS for i in RUNS}; S['check'] = V.rows(out / 'ss_check'); ref = S['python_1']
    G['every task has a row in all seven runs, no error rows'] = all(set(r) == ids and not any('error' in x for x in r.values()) for r in S.values()) and (smoke or len(ids) == 724)
    bad = {k: V.identical(ref, r) for k, r in S.items()}
    G['the seven runs have the same rows, charged units and accounting label'] = not any(bad.values()) and len({x.get('accounting') for r in S.values() for x in r.values()}) == 1
    KEYS = V.module(HERE.parent / 'PEER-METER' / 'life_keys.py').KEYS
    L = {k: V.load(out / f'life_{k}' / STREAM) for k in [f'{a}_{i}' for a in ARMS for i in RUNS] + ['check']}; cut = {k: [{x: r.get(x) for x in KEYS} for r in v] for k, v in L.items()}
    G['the lifelong stream has the same rows in all seven runs'] = bool(cut['python_1']) and all(v == cut['python_1'] for v in cut.values()) and (smoke or sum(r['kind'] == 'session' for r in L['check']) == 8)
    C = {k: log(out / f'check_{k}.log') for k in ('ss', 'life')}
    G['every pool build of the check runs is equal: programs, levels, order'] = all(C.values()) and all(r[0] == 'same' for v in C.values() for r in v)
    U = {a: json.loads((out / f'suite_{a}.json').read_text(encoding='utf-8')) for a in ARMS}
    fresh = {m: b for m, r in U['native'].items() for b in [sorted(set(r['bad']) - set(U['python'].get(m, {'bad': []})['bad']))] if b}
    G['no unit test fails that passes with the Python builder'] = not fresh and set(U['native']) == set(U['python'])
    W = {('single shot', a): [sum(x['wall_s'] for x in S[f'{a}_{i}'].values()) for i in RUNS] for a in ARMS}
    W.update({('lifelong', a): [sum(x.get('wall_s') or 0 for x in L[f'{a}_{i}'] if x['kind'] == 'solve') for i in RUNS] for a in ARMS}); M = {k: statistics.median(v) for k, v in W.items()}
    p('| profile | builder | wall s in solves, runs 1 / 2 / 3 | median |\n|---|---|---|---|')
    for k, v in W.items(): p(f'| {k[0]} | {k[1]} | {" / ".join(f"{x:.1f}" for x in v)} | {M[k]:.1f} |')
    less = {q: 1 - M[q, 'native'] / M[q, 'python'] for q in ('single shot', 'lifelong')}
    p(f'\nMedian wall time saved: lifelong {100 * less["lifelong"]:.1f} % (needed {100 * LIFE_LESS:.0f} %), single shot {100 * less["single shot"]:.1f} % (at most {100 * SS_MORE:.0f} % slower).\n')
    for k, v in C.items():
        n = collections.Counter(r[0] for r in v); p(f'- check run, {k}: {len(v)} builds, {len({r[1] for r in v})} operator sets, {dict(n)}; {sum(r[3] for r in v):.1f} s in Python, {sum(r[4] for r in v):.1f} s in Rust')
    p('')
    for k, v in G.items(): p(f'- gate, {k}: {"PASS" if v else "FAIL"}')
    for k, b in bad.items():
        if b: p(f'  - single shot {k}: {len(b)} rows differ, first {b[:3]}')
    if fresh: p(f'  - tests: {fresh}')
    ok = all(G.values()); fast = less['lifelong'] >= LIFE_LESS and less['single shot'] >= -SS_MORE
    v = 'NO VERDICT (a gate failed)' if not ok else 'ADOPT' if fast else 'DO NOT ADOPT (too little wall time saved)'
    p(f'\n**{"SMOKE, no verdict; gates " + ("pass" if ok else "FAIL") if smoke else "VERDICT: " + v}**')
    (out / 'verdict.json').write_text(json.dumps({'wall_s': {' '.join(k): x for k, x in W.items()}, 'saved': less, 'gates': G, 'builds': {k: len(x) for k, x in C.items()},
                                                  'operator_sets': {k: len({r[1] for r in x}) for k, x in C.items()}, 'verdict': None if smoke else v}, indent=1), encoding='utf-8')
    return 0 if ok else 1


if __name__ == '__main__': sys.exit(main())
