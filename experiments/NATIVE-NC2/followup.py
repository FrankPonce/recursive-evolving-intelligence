"""NATIVE-NC2's follow-up gate under FOLLOWUP.md.      python followup.py OUT [--smoke]      prints followup.md, writes followup.json; exit 1 if a gate fails"""
import contextlib
import importlib.util
import io
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS, ARMS, WHOLE = 2000, 'PAB', ('tests/test_const_compose.py', 'tests/test_stage_pools.py')


def identity(out, smoke):
    """The frozen verdict.py --identity: (its report, True if both steps are identical)"""
    s = importlib.util.spec_from_file_location('nc2_verdict', HERE / 'verdict.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    argv, text = sys.argv, io.StringIO(); sys.argv = ['verdict.py', str(out), '--identity', *(['--smoke'] if smoke else [])]
    try:
        with contextlib.redirect_stdout(text): m.main()
    finally: sys.argv = argv
    t = text.getvalue()
    return t, t.count('identical PASS**') == 2 and 'FAIL' not in t


def suites(U, smoke):
    """gates on the unit suites of the three arms, and the tests that fail in A or B only"""
    fresh = {a: {m: x for m, r in U[a].items() for x in [sorted(set(r['bad']) - set(U['P'].get(m, {'bad': []})['bad']))] if x} for a in 'AB'}
    G = {'the same test modules in all arms': bool(U['P']) and set(U['P']) == set(U['A']) == set(U['B']),
         'no test fails in A or B that passes in P': not any(fresh.values())}
    whole = all(m in U[a] and U[a][m]['ran'] > 0 and not U[a][m]['bad'] and U[a][m]['ran'] == U['P'][m]['ran'] for a in ARMS for m in WHOLE)
    G['test_const_compose and test_stage_pools pass completely in every arm' + (' (not required in a smoke)' if smoke else '')] = smoke or whole
    return G, fresh


def main():
    out = Path(sys.argv[1]); smoke = '--smoke' in sys.argv
    text, same = identity(out, smoke); n = re.search(r'check run: (\d+) runs of the stage enumerators', text); n = int(n.group(1)) if n else 0
    U = {a: json.loads((out / f'suite_{a}.json').read_text(encoding='utf-8')) for a in ARMS}
    G = {'identity gates of 1b and 3a': same, f'at least {RUNS} enumerator runs compared' + (' (a smoke: any)' if smoke else ''): n >= (1 if smoke else RUNS)}
    g, fresh = suites(U, smoke); G.update(g); ok = all(G.values())
    print('# NATIVE-NC2 follow-up gate\n\n' + text)
    for a in ARMS: print(f'- suite {a}: {len(U[a])} modules, {sum(r["ran"] for r in U[a].values())} tests, failing: {", ".join(sorted(m for m, r in U[a].items() if r["bad"])) or "none"}')
    print()
    for k, v in G.items(): print(f'- gate, {k}: {"PASS" if v else "FAIL"}')
    if any(fresh.values()): print(f'- tests that fail beside P: {fresh}')
    print(f'\n**FOLLOW-UP GATE: {"smoke " if smoke else ""}{"PASS" if ok else "FAIL"}**')
    (out / 'followup.json').write_text(json.dumps({'gates': G, 'pass': ok, 'smoke': smoke, 'pool_runs': n, 'fresh': fresh}, indent=1), encoding='utf-8')
    return 0 if ok else 1


if __name__ == '__main__': sys.exit(main())
