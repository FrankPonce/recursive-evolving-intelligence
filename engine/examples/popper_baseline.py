"""Popper as a standalone external baseline on Rule et al.'s development tasks (docs/INVENTION_ENGINE.md 38, fixed first).
Runs INSIDE WSL with the isolated Popper environment (tools/popper_wsl_setup.sh), not the core .venv.

Our own element-wise encoding: background in(E,I,V), inlen(E,N); positives out(E,I,V); negatives out(E,I,W) for every
other W in the task's value range. One fixed bias for all tasks. Scored on the 24 hidden examples two ways:
positions given (their protocol) and whole output (Genesis's standard).

Usage (in WSL): ~/gravital/popper-env/bin/python examples/popper_baseline.py OUT [--secs 10] [--workers 8] [--only c001,c002]
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; DEV = ROOT / 'data' / 'rule-sanitized' / 'development'

BIAS = """head_pred(out,3).
body_pred(in,3).
body_pred(inlen,2).
body_pred(succ,2).
body_pred(add,3).
body_pred(lt,2).
type(out,(ex,int,int)).
type(in,(ex,int,int)).
type(inlen,(ex,int)).
type(succ,(int,int)).
type(add,(int,int,int)).
type(lt,(int,int)).
"""
ARITH = """succ(A,B) :- integer(A), A >= 0, A < 100, B is A+1.
add(A,B,C) :- integer(A), integer(B), C is A+B, C =< 199.
lt(A,B) :- integer(A), integer(B), A < B.
"""


def facts(eid, x):
    return [f'in({eid},{i},{v}).' for i, v in enumerate(x)] + [f'inlen({eid},{len(x)}).']


def write_task(d, vis):
    digits = all(v <= 9 for c in vis for v in c['input'] + c['output']); rng = range(10) if digits else range(100)
    bk = [ARITH]; ex = []
    for k, c in enumerate(vis):
        e = f'e{k}'; bk += facts(e, c['input'])
        for i, v in enumerate(c['output']):
            ex.append(f'pos(out({e},{i},{v})).'); ex += [f'neg(out({e},{i},{w})).' for w in rng if w != v]
    (d / 'bk.pl').write_text('\n'.join(bk) + '\n'); (d / 'exs.pl').write_text('\n'.join(ex) + '\n'); (d / 'bias.pl').write_text(BIAS)
    return 'digits' if digits else '0-99'


def predict(rules, x, maxpos):
    """Positions and values the learned program derives for input x (a fresh SWI-Prolog process)."""
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / 'p.pl'
        f.write_text(ARITH + '\n'.join(facts('t', x)) + '\n' + rules + '\n')
        goal = f"findall(I-V,(between(0,{maxpos},I),out(t,I,V)),L),write(L),nl"
        r = subprocess.run(['swipl', '-q', '-g', goal, '-t', 'halt', str(f)], capture_output=True, text=True, timeout=30)
    return [(int(a), int(b)) for a, b in re.findall(r'(\d+)-(\d+)', r.stdout)]


def job(a):
    cid, secs = a
    from popper.util import Settings, format_prog, order_prog
    from popper.loop import learn_solution
    t = json.loads((DEV / f'{cid}.json').read_text())
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); rng = write_task(d, t['visible']); t0 = time.time()
        try:
            s = Settings(kbpath=str(d), timeout=secs, quiet=True); prog, score, stats = learn_solution(s)
        except Exception as ex:
            return {'task': cid, 'error': type(ex).__name__, 'learn_wall': round(time.time() - t0, 1)}
        wall = round(time.time() - t0, 1)
    if not prog: return {'task': cid, 'program': None, 'learn_wall': wall, 'range': rng, 'positions_given': False, 'whole_output': False}
    rules = format_prog(order_prog(prog)); pg = wo = True
    for c in t['hidden']:
        got = predict(rules, c['input'], max(len(c['output']), 40) + 5); want = list(enumerate(c['output']))
        at = {}
        for i, v in got: at.setdefault(i, set()).add(v)
        pg = pg and all(at.get(i) == {v} for i, v in want)
        wo = wo and sorted(at) == list(range(len(c['output']))) and all(at[i] == {v} for i, v in want)
    return {'task': cid, 'program': rules, 'learn_wall': wall, 'range': rng, 'positions_given': pg, 'whole_output': wo}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--secs', type=int, default=10); ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--only', default=''); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    ids = a.only.split(',') if a.only else sorted(p.stem for p in DEV.glob('c*.json'))
    with Pool(a.workers) as p: rows = p.map(job, [(c, a.secs) for c in ids], chunksize=1)
    summ = {'status': 'Popper v4.4.0 standalone baseline, Rule et al. development tasks (38)', 'secs': a.secs, 'tasks': len(rows),
            'learned_a_program': sum(1 for r in rows if r.get('program')), 'positions_given': sum(1 for r in rows if r.get('positions_given')),
            'whole_output': sum(1 for r in rows if r.get('whole_output')), 'errors': sum(1 for r in rows if 'error' in r)}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
