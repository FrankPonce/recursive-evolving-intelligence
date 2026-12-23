"""NATIVE-2 material: synthetic CTX-format sessions built only from in-repo sources (no sealed or development material).

    python -I material.py OUTDIR

Each session file ({'tasks': [{'id', 'level', 'cases', 'hidden'}]}, CARRY-1's format) mixes:
  level 0-1  curriculum lessons (engine/curriculum/*.json; 5 visible examples, 3 hidden)
  level 2-3  compositions of two curriculum programs on fresh random inputs (learnable through the library)
  control    random outputs (unsolvable)
Sessions X1 and X2 share an identity (X), so X2 is a returning context; Y1 is a different identity.
"""
import json, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

ERRS = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)


def lessons():
    out = []
    for f in ('cs_v0', 'math_v1', 'positional_v0'):
        for l in json.load(open(ROOT / 'engine' / 'curriculum' / f'{f}.json'))['lessons']:
            if len(l['examples']) >= 6 and all(isinstance(e['input'], list) for e in l['examples']):
                out.append(l)
    return out


def build(seed, name, n_compose=10, n_control=3):
    from rei import engine  # noqa: F401
    from rei.solver import Rei, language, ab_ctx
    from exnihilo import cosmos
    from exnihilo.cosmos import dump
    rng = random.Random(seed)
    Rei()                                       # memory corpus before language v2 (required order)
    ls = lessons(); rng.shuffle(ls)
    tasks = []
    for i, l in enumerate(ls[:12]):
        ex = l['examples']
        tasks.append({'id': f'{name}-L{i}', 'level': i % 2, 'cases': ex[:5], 'hidden': ex[5:8]})
    with language(), ab_ctx():
        progs = [l['program'] for l in ls]
        k = 0
        while k < n_compose:
            a, b = rng.choice(progs), rng.choice(progs)
            p = cosmos.substitute(a, b)
            xs = [[rng.randint(0, 9) for _ in range(rng.randint(2, 7))] for _ in range(8)]
            try:
                cosmos.size(p); ys = [cosmos.execute(p, x, {}) for x in xs]
            except ERRS:
                continue
            if len({dump(y) for y in ys}) < 3:
                continue
            cases = [{'input': x, 'output': y} for x, y in zip(xs, ys)]
            tasks.append({'id': f'{name}-C{k}', 'level': 2 + k % 2, 'cases': cases[:5], 'hidden': cases[5:]}); k += 1
        for j in range(n_control):
            xs = [[rng.randint(0, 9) for _ in range(rng.randint(2, 7))] for _ in range(8)]
            cases = [{'input': x, 'output': [rng.randint(0, 50) for _ in range(len(x) + 1)]} for x in xs]
            tasks.append({'id': f'{name}-K{j}', 'level': 'control', 'cases': cases[:5], 'hidden': cases[5:]})
    return {'name': name, 'note': 'synthetic NATIVE-2 material from the in-repo curriculum', 'tasks': tasks}


if __name__ == '__main__':
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for seed, name in ((11, 'X1'), (12, 'X2'), (13, 'Y1')):
        (out / f'{name}-io.json').write_text(json.dumps(build(seed, name)))
        print('wrote', out / f'{name}-io.json')
