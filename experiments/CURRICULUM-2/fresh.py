"""CURRICULUM-2: is a learned procedure right beyond the worked cases? Runs AFTER learning, in its own process, with the
authors' full lessons (the hidden rules); the learner never reads them. Prints and writes counts only.

    python -I fresh.py FULL_LESSON_FOLDER LEARNED.json [--n 300]          writes fresh-<ARM>.json next to LEARNED.json

Inputs: resampled from the worked cases' values, kept inside every simple condition that all worked cases share (bounds
between numbers and list lengths, sorted, distinct, equal lengths, non-empty, smallest item). A condition the lesson states
only in words can still be missed, so a low count is a reason to look, not a proof.
"""
import argparse
import importlib.util
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
_spec = importlib.util.spec_from_file_location('curriculum2_check_lessons', HERE / 'check_lessons.py')   # by path, under its own
C = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(C)      # name: other experiments also have files called run.py

FLAT = ('Seq', ('Int',))


def quantities(a, types):
    q = {'0': 0, '1': 1}
    for i, (x, t) in enumerate(zip(a, types)):
        if t == ('Int',): q[f'a{i}'] = x
        elif isinstance(x, list): q[f'len{i}'] = len(x)
    return q


def conditions(rows, types):
    """Predicates on an input that hold in every worked case."""
    qs = [quantities(r, types) for r in rows]; names = list(qs[0]); out = []
    for i in names:
        for j in names:
            if i != j and not (i in '01' and j in '01') and all(q[i] <= q[j] for q in qs):
                out.append(lambda a, i=i, j=j: (lambda q: q[i] <= q[j])(quantities(a, types)))
    for i, t in enumerate(types):
        if t != FLAT: continue
        col = [r[i] for r in rows]
        if all(c == sorted(c) for c in col): out.append(lambda a, i=i: a[i] == sorted(a[i]))
        if all(len(set(c)) == len(c) for c in col): out.append(lambda a, i=i: len(set(a[i])) == len(a[i]))
        low = min([v for c in col for v in c], default=0)
        if low >= 0: out.append(lambda a, i=i, low=min(low, 1): all(v >= low for v in a[i]))
    return out


def inputs(L, n):
    rng = random.Random('curriculum2-fresh-' + L.d['id']); rows = [L.unpack(c['input']) for c in L.d['cases']]
    types = L.argtypes; ok = conditions(rows, types); cols = list(zip(*rows)); out = []
    for _ in range(200 * n):
        if len(out) == n: break
        size = rng.randint(0, 12); a = []
        for t, col in zip(types, cols):
            if t == ('Int',): a.append(rng.choice(col) + rng.choice((-2, -1, 0, 0, 0, 1, 2)))
            elif t == FLAT:
                vals = [v for x in col for v in x] or [0]; x = [rng.choice(vals) + rng.choice((-1, 0, 0, 1)) for _ in range(rng.choice((size, rng.randint(0, 12))))]
                if all(len(set(c)) == len(c) for c in col): x = list(dict.fromkeys(x))
                a.append(sorted(x) if all(c == sorted(c) for c in col) else x)
            else: a.append(rng.choice(col))
        if all(f(a) for f in ok): out.append(a)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('full'); ap.add_argument('learned'); ap.add_argument('--n', type=int, default=300); a = ap.parse_args(argv)
    from rei import solver, taught
    s = json.loads(Path(a.learned).read_text(encoding='utf-8')); rei = solver.Rei(mode='single-shot', memory=False)
    taught.load_state(rei, s['procedures']); done, rep = {}, {}
    for i, d in C.load(a.full).items():
        done[i] = L = C.Lesson(d, done)
        if i not in s['names']: continue
        fn = taught.tables()[0][s['names'][i]][2]; seen = agree = 0
        for x in inputs(L, a.n):
            try:
                want = C.plain(L.ref(*json.loads(json.dumps(x))))
            except Exception:  # noqa: BLE001  (outside the lesson's stated inputs)
                continue
            seen += 1
            try:
                agree += C.same(fn(x if L.multi else x[0]), want)
            except taught.ERR:
                pass
        rep[i] = {'inputs': seen, 'agree': agree}
    Path(a.learned).with_name(f"fresh-{s['arm']}.json").write_text(json.dumps(rep, indent=1) + '\n', encoding='utf-8')
    print(s['arm'], json.dumps(rep))
    return 0


if __name__ == '__main__':
    sys.exit(main())
