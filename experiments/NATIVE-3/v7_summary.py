"""Summarize verda_v7.sh results: A/B identity (rows, library, budget counters; recorded counters where the execution
path is the same) and wall times. Usage: python -I v7_summary.py results/v7"""
import json, sys
from pathlib import Path

O = Path(sys.argv[1])
REC = ('visits_actual', 'exec_native', 'exec_python', 'memo_hits', 'memo_saved_executions', 'cache_build_calls')


def load(n):
    p = O / n
    try: return json.loads(p.read_text().strip().splitlines()[-1])
    except Exception as e: return {'error': f'{n}: {e}'}


def budget(c): return {k: v for k, v in c.items() if k not in REC}


for mode in ('traj', 'solves'):
    py, n2, n3 = (load(f'{mode}-{b}.json') for b in ('python', 'native2', 'native3'))
    if any('error' in d for d in (py, n2, n3)):
        print(mode, 'ERROR', [d.get('error') for d in (py, n2, n3)]); continue
    if mode == 'traj':
        same = lambda a, b: a['rows'] == b['rows'] and a['library'] == b['library'] and budget(a['counters']) == budget(b['counters'])
        full = n2['counters'] == n3['counters']
    else:
        same = lambda a, b: [r[:3] + [budget(r[3])] for r in a['rows']] == [r[:3] + [budget(r[3])] for r in b['rows']]
        full = [r[3] for r in n2['rows']] == [r[3] for r in n3['rows']]
    print(f"{mode}: python=native2 {same(py, n2)}, python=native3 {same(py, n3)}, native2=native3 every counter {full}; "
          f"wall python {py['wall']} s, native2 {n2['wall']} s, native3 {n3['wall']} s; native searches {n3.get('native')}, fallbacks {n3.get('fallbacks')}")
