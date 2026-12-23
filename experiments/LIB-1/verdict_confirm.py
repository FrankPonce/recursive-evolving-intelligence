"""LIB-BOUND confirmation on the current main default (experiments/LIB-1/CONFIRM.md; rule frozen before any result).

    python3 -I experiments/LIB-1/verdict_confirm.py results/lib1-confirm [--unit-ok 0|1]

Lifelong (cascade rows, 8 dev592 streams): OUT/life_BASE, OUT/life_LB, OUT/life_LB_rep. Exams = cold + eval L3 + controls
(hidden-valid); learning = learning hidden-valid; wrong fits = learning + exam wrong generalizations.
Single shot (bench_mode summaries): OUT/ss_<SET>_<ARM>, SET in dev592, dev83, sm55 (work 10 s), ARM in BASE, LB.

LIB-1's rule (experiments/LIB-1/PLAN.md), LB vs BASE:
  adopt-safe   exams >= BASE in total; no stream more than 1 exam below; controls not lower by more than 1 per stream;
               determinism replicate identical (LB vs LB_rep: every solve row's task, phase, fit, hidden validity, program
               hash and work units)
  improvement  adopt-safe and exams >= BASE + 3 in total
  interference median operators offered per learning solve lower under LB; learning hidden-valid not lower by more than
               2 per stream
Added for this confirmation: lifelong wrong fits not higher in total; single shot hidden-valid not lower on any set and
wrong fits not higher in total.
ADOPT (LIB-BOUND into the lifelong default) only if improvement, interference and the added conditions all hold, and the
unit gate passed.
"""
import importlib.util
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETS = ['dev592', 'dev83', 'sm55']


def _cascade():
    spec = importlib.util.spec_from_file_location('cascade', HERE.parent / 'MBX-A0-S0-diagnostics' / 'cascade.py')
    C = importlib.util.module_from_spec(spec); argv = sys.argv; sys.argv = [argv[0]]
    try:
        spec.loader.exec_module(C)
    finally:
        sys.argv = argv
    return C


def streams(out, arm):
    d = out / f'life_{arm}'
    return {p.stem.split('__', 1)[1]: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
            for p in sorted(d.glob('*__*.jsonl'))}


def signature(rows):
    return [(r.get('si'), r.get('task_id'), r.get('phase'), r.get('fit'), r.get('hidden_ok'), r.get('prog'), r.get('units'))
            for r in rows if r.get('kind') == 'solve']


def ss(out, s, arm):
    p = out / f'ss_{s}_{arm}' / 'summary.json'
    if not p.exists():
        return None
    d = json.loads(p.read_text(encoding='utf-8'))
    if any('error' in w for w in d.get('workers', [])):
        raise SystemExit(f'worker error in {p}: the run is incomplete')
    v = next(iter(d['arms'].values()))
    return {'hv': v['hidden_valid'], 'wrong': v['wrong_fit']}


def main():
    out = Path(sys.argv[1]); unit_ok = '--unit-ok' not in sys.argv or sys.argv[sys.argv.index('--unit-ok') + 1] == '1'
    C = _cascade()
    B, L, R = streams(out, 'BASE'), streams(out, 'LB'), streams(out, 'LB_rep')
    if not B or not L or set(B) != set(L):
        print(f'INCOMPLETE lifelong: BASE {sorted(B)} LB {sorted(L)}'); return 2
    per = {}
    for s in sorted(B):
        mb, ml = C._metrics(B[s]), C._metrics(L[s])
        ex = lambda m: m['cold'] + m['l3'] + m['controls']
        off = lambda rows: [r.get('offered', 0) for r in rows if r.get('kind') == 'solve' and r.get('phase') == 'learn']
        per[s] = {'exams': (ex(mb), ex(ml)), 'controls': (mb['controls'], ml['controls']),
                  'learn': (mb['learn_hidden'], ml['learn_hidden']),
                  'wrong': (mb['learn_wrong'] + mb['exam_wrong'], ml['learn_wrong'] + ml['exam_wrong']),
                  'offered_median': (statistics.median(off(B[s]) or [0]), statistics.median(off(L[s]) or [0]))}
    tot = lambda k, i: sum(v[k][i] for v in per.values())
    print('| stream | exams BASE / LB | controls | learning hidden-valid | wrong fits | median offered |')
    print('|---|---|---|---|---|---|')
    for s, v in per.items():
        print(f"| {s} | {v['exams'][0]} / {v['exams'][1]} | {v['controls'][0]} / {v['controls'][1]} | "
              f"{v['learn'][0]} / {v['learn'][1]} | {v['wrong'][0]} / {v['wrong'][1]} | {v['offered_median'][0]} / {v['offered_median'][1]} |")
    print(f"| total | {tot('exams', 0)} / {tot('exams', 1)} | {tot('controls', 0)} / {tot('controls', 1)} | "
          f"{tot('learn', 0)} / {tot('learn', 1)} | {tot('wrong', 0)} / {tot('wrong', 1)} | |\n")
    rep_identical = bool(R) and set(R) == set(L) and all(signature(R[s]) == signature(L[s]) for s in L)
    sst = {s: {a: ss(out, s, a) for a in ('BASE', 'LB')} for s in SETS}
    print('| single shot | BASE | LB |'); print('|---|---|---|')
    for s, v in sst.items():
        print(f"| {s} | " + ' | '.join('-' if v[a] is None else f"{v[a]['hv']} / {v[a]['wrong']}" for a in ('BASE', 'LB')) + ' |')
    ss_missing = [s for s in SETS if sst[s]['BASE'] is None or sst[s]['LB'] is None]
    all_off_b = [o for s in B for r in B[s] if r.get('kind') == 'solve' and r.get('phase') == 'learn' for o in [r.get('offered', 0)]]
    all_off_l = [o for s in L for r in L[s] if r.get('kind') == 'solve' and r.get('phase') == 'learn' for o in [r.get('offered', 0)]]
    safe = {'exams >= BASE in total': tot('exams', 1) >= tot('exams', 0),
            'no stream more than 1 exam below': all(v['exams'][1] >= v['exams'][0] - 1 for v in per.values()),
            'controls not lower by more than 1 per stream': all(v['controls'][1] >= v['controls'][0] - 1 for v in per.values()),
            'determinism replicate identical': rep_identical}
    checks = dict(safe)
    checks['improvement: exams >= BASE + 3'] = tot('exams', 1) >= tot('exams', 0) + 3
    checks['median operators offered lower'] = statistics.median(all_off_l or [0]) < statistics.median(all_off_b or [0])
    checks['learning hidden-valid not lower by more than 2 per stream'] = all(v['learn'][1] >= v['learn'][0] - 2 for v in per.values())
    checks['lifelong wrong fits not higher'] = tot('wrong', 1) <= tot('wrong', 0)
    checks['single shot complete'] = not ss_missing
    if not ss_missing:
        checks['single shot not lower on any set'] = all(sst[s]['LB']['hv'] >= sst[s]['BASE']['hv'] for s in SETS)
        checks['single shot wrong fits not higher'] = sum(sst[s]['LB']['wrong'] for s in SETS) <= sum(sst[s]['BASE']['wrong'] for s in SETS)
    checks['unit gate'] = unit_ok
    print()
    for k, v in checks.items():
        print(f'- {k}: {"PASS" if v else "FAIL"}')
    print(f"- median offered per learning solve: BASE {statistics.median(all_off_b or [0])}, LB {statistics.median(all_off_l or [0])}")
    verdict = 'ADOPT (LIB-BOUND into the lifelong default)' if all(checks.values()) else 'KEEP OFF'
    print(f'\nVERDICT: {verdict}')
    (out / 'verdict.json').write_text(json.dumps({'per_stream': per, 'single_shot': sst, 'checks': checks, 'verdict': verdict},
                                                 indent=1, default=str), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
