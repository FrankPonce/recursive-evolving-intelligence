"""LANG-STR local smoke: a handful of synthetic string / packed tasks, Python reference path, work-budgeted."""
import json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from rei import engine  # noqa
from rei import solver, lang_str
from rei.solver import Rei, language, warm_process
from rei.work import Meter, work_mode

def T(pairs, packing=None):
    t = {'cases': [{'input': a, 'output': b} for a, b in pairs]}
    if packing: t['packing'] = packing
    return t

TASKS = {
 'upper': T([('abc', 'ABC'), ('Hi there', 'HI THERE'), ('x1y', 'X1Y')]),
 'palin': T([('racecar', True), ('abc', False), ('aa', True), ('ab', False)]),
 'revwords': T([('a b c', 'c b a'), ('hello world', 'world hello'), ('x', 'x')]),
 'countup': T([('aBcD', 2), ('ABC', 3), ('abc', 0), ('Hello World', 2)]),
 'digitsum': T([('123', 6), ('9', 9), ('4401', 9)]),
 'rmchar': T([(['hello', 'l'], 'heo'), (['banana', 'a'], 'bnn'), (['abc', 'x'], 'abc')], {'arity': 2, 'kinds': ['str', 'str']}),
 'nth': T([([[5, 6, 7], 2], 7), ([[1, 2], 1], 2), ([[9, 8, 7, 6], 0], 9)], {'arity': 2, 'kinds': ['list[int]', 'int']}),
 'lastword_len': T([('fly me to the moon', 4), ('hello', 5), ('a bc', 2)]),
}
if __name__ == '__main__':
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
    solver.LANG_STR = True
    warm_process(1.0)
    rei = Rei(); meter = Meter()
    with language():
        for name, t in TASKS.items():
            w = time.perf_counter()
            with work_mode(meter), rei.exam():
                r = rei.solve(t, budget)
            print(name, r['via'], json.dumps(r['program']), r['ok'](t['cases']) if r['program'] else None, round(time.perf_counter() - w, 2), flush=True)
    print(lang_str.STATS)
