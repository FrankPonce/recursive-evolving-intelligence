"""NATIVE-NC2 verdict under PLAN.md.      python verdict.py OUT [--identity] [--smoke]

--identity: after steps 1 and 2; exit 1 if neither 1b nor 3a is identical. Without it: verdict.md; exit 1 if a gate of either step fails."""
import collections
import importlib.util
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location('peer_meter_verdict', HERE.parent / 'PEER-METER' / 'verdict.py'); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
STREAM, ARMS, RUNS = 'FIXED__S0-S3_XYZW.jsonl', ('P', 'A', 'B'), (1, 2, 3)
STEPS = {'1b, stage pools': ('P', 'A'), '3a, NEURO-C2 arithmetic': ('A', 'B')}
LESS, CALLS, REACHED = 0.03, 10000, 300                  # median wall at least 3 % less; propose calls compared; tasks that reached NEURO-C2


def same_rows(a, b):
    """V.identical, plus NEURO-C2's own record"""
    return sorted(set(V.identical(a, b)) | {i for i in a if i in b and a[i].get('nc2') != b[i].get('nc2')})


def log(f, pattern):
    return [(m := re.match(pattern, x)) and m.groups() for x in f.read_text(encoding='utf-8').splitlines()] if f.exists() else []


def main():
    out = Path(sys.argv[1]); smoke = '--smoke' in sys.argv; early = '--identity' in sys.argv; p = print
    ids = {json.loads(x)['id'] for x in open(out / 'tasks' / 'all.jsonl', encoding='utf-8') if x.strip()}
    S = {f'{a}_{i}': V.rows(out / f'ss_{a}_{i}') for a in ARMS for i in ((1,) if early else RUNS)}; S['check'] = V.rows(out / 'ss_check')
    whole = {k: set(r) == ids and not any('error' in x for x in r.values()) and (smoke or len(ids) == 724) and len({x.get('accounting') for x in [*r.values(), *S['P_1'].values()]}) == 1 for k, r in S.items()}
    KEYS = V.module(HERE.parent / 'PEER-METER' / 'life_keys.py').KEYS
    L = {a: [{x: r.get(x) for x in KEYS} for r in V.load(out / f'life_{a}' / STREAM)] for a in ARMS}
    sessions = sum(r['kind'] == 'session' for r in V.load(out / 'life_P' / STREAM))
    pools = log(out / 'check_pools.log', r'(\S+) (\S+) programs=(\d+) levels=(\d+) stopped=(\S+)'); props = log(out / 'check_nc2.log', r'(\S+) proposals=(\d+) tuples=(\d+) different=(\d+)')
    compared = sum(int(r[1]) for r in props if r); tuples = sum(int(r[2]) for r in props if r)
    reached = {i for i, r in S['check'].items() if r.get('nc2') is not None}; searched = {i for i in reached if S['check'][i]['nc2'].get('proposals')}
    U = {} if early else {a: json.loads((out / f'suite_{a}.json').read_text(encoding='utf-8')) for a in ARMS}
    G, M, extra = {}, {}, []
    for step, (a, b) in STEPS.items():
        g = G[step] = {}; runs = [k for k in S if k[0] in (a, b) or k == 'check']; bad = {k: same_rows(S[f'{a}_1'], S[k]) for k in runs}
        g['every task has a row in every run, no error rows, one accounting label'] = all(whole[k] for k in runs)
        g['rows, charged units and NEURO-C2 records equal in every run and in the check run'] = not any(bad.values())
        extra += [f'{step}: {k}: {len(v)} rows differ, first {v[:3]}' for k, v in bad.items() if v]
        g['lifelong rows equal'] = bool(L[a]) and L[a] == L[b] and (smoke or sessions == 3)
        if step[0] == '1': g['every pool run compared: programs, levels, order, values, trials, table, charges'] = bool(pools) and all(r and r[0] == 'same' for r in pools) and {r[1] for r in pools if r} >= ({'compose1'} if smoke else {'compose1', 'neuro_c2'})
        else:
            g['every propose call compared: tuples, score calls, generator'] = all(r and r[0] == 'same' and r[3] == '0' for r in props) and (smoke or compared >= CALLS)
            g[f'at least {REACHED} tasks reached NEURO-C2' + (' (not required in a smoke)' if smoke else '')] = smoke or len(searched) >= REACHED
        if not early:
            fresh = {m: x for m, r in U[b].items() for x in [sorted(set(r['bad']) - set(U[a].get(m, {'bad': []})['bad']))] if x}
            g['no unit test fails that passes in the arm before'] = not fresh and set(U[a]) == set(U[b])
            if fresh: extra.append(f'{step}: tests {fresh}')
    n = collections.Counter(r[1] for r in pools if r and int(r[2]) > 1)
    p(f'- **NEURO-C2 ran on {len(reached)} of {len(ids)} tasks and proposed programs on {len(searched)}**; it found {sum(S["check"][i]["nc2"].get("found") == "neuro_c2" for i in reached)} programs')
    p(f'- check run: {len(pools)} runs of the stage enumerators compared ({dict(n)} of them kept programs), {sum(bool(r) and r[4] != "no" for r in pools)} ended by the allowance; {len(props)} NEURO-C2 searches, {compared} propose calls, {tuples} tuples\n')
    verdict = {}
    if not early:
        W = {a: [sum(x['wall_s'] for x in S[f'{a}_{i}'].values()) for i in RUNS] for a in ARMS}; M = {a: statistics.median(v) for a, v in W.items()}
        name = {'P': 'P: both Python', 'A': 'A: Rust stage pools', 'B': 'B: and Rust arithmetic'}
        p('| arm | wall s in solves, runs 1 / 2 / 3 | median |\n|---|---|---|')
        for a, v in W.items(): p(f'| {name[a]} | {" / ".join(f"{x:.1f}" for x in v)} | {M[a]:.1f} |')
        p('')
    for step, (a, b) in STEPS.items():
        ok = all(G[step].values())
        for k, v in G[step].items(): p(f'- gate {step.split(",")[0]}, {k}: {"PASS" if v else "FAIL"}')
        if early or smoke: p(f'\n**{step}: {"identical" if early else "gates"} {"PASS" if ok else "FAIL"}**\n'); continue
        less = 1 - M[b] / M[a]; verdict[step] = 'NO VERDICT (a gate failed)' if not ok else 'ADOPT' if less >= LESS else 'DO NOT ADOPT (too little wall time saved)'
        p(f'\n**VERDICT {step}: {verdict[step]}.** {b} against {a}: {100 * less:.1f} % less wall time (needed {100 * LESS:.0f} %).\n')
    for x in extra: p(f'- {x}')
    good = [all(g.values()) for g in G.values()]
    if early: return 0 if any(good) else 1
    p(f'B against P: {100 * (1 - M["B"] / M["P"]):.1f} % less wall time.')
    (out / 'verdict.json').write_text(json.dumps({'wall_s': W, 'median': M, 'gates': G, 'verdict': None if smoke else verdict, 'tasks': len(ids), 'nc2_reached': len(reached), 'nc2_proposed': len(searched),
                                                  'propose_calls': compared, 'tuples': tuples, 'pool_runs': len(pools)}, indent=1), encoding='utf-8')
    return 0 if all(good) else 1


if __name__ == '__main__': sys.exit(main())
