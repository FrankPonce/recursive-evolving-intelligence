"""AB-1: turn an author's family (Python reference code) into input/output tasks. Run with `python -I` from a folder
outside the repo; the author's code is executed here and nowhere else. Writes the I/O file and prints counts only.

    python -I materialize.py FAMILY.json OUT-io.json [--seed 0]

Inputs are lists of 3-9 integers in 0..99 (as in CA2): 8 visible + 8 hidden distinct inputs per task, seeded by the
task id. A task whose reference raises, returns a non-int-list, or is constant on the visible inputs is dropped and
counted (the author validator should already have excluded these).
"""
import hashlib, json, random, sys


def main(src, dst, seed=0):
    raw = open(src, 'rb').read(); fam = json.loads(raw.decode('utf-8-sig')); env = {}
    for s in fam['concepts'].values():
        exec(s, env)
    out, dropped = [], []
    for t in fam['tasks']:
        loc = dict(env); exec(t['code'], loc); f = loc['f']
        rng = random.Random(f"{seed}:{t['id']}"); xs, seen = [], set()
        while len(xs) < 16:
            x = [rng.randrange(100) for _ in range(rng.randint(3, 9))]
            if tuple(x) not in seen:
                seen.add(tuple(x)); xs.append(x)
        try:
            ys = [f(list(x)) for x in xs]
            assert all(isinstance(y, list) and all(type(v) is int for v in y) for y in ys)
            assert len({tuple(y) for y in ys[:8]}) >= 2
        except Exception:
            dropped.append(t['id']); continue
        out.append({'id': t['id'], 'level': t['level'], 'uses': t.get('uses', []),
                    'cases': [{'input': x, 'output': y} for x, y in zip(xs[:8], ys[:8])],
                    'hidden': [{'input': x, 'output': y} for x, y in zip(xs[8:], ys[8:])]})
    json.dump({'family': fam['family'], 'source sha256': hashlib.sha256(raw).hexdigest(), 'tasks': out}, open(dst, 'w'))
    print(json.dumps({'family': fam['family'], 'source sha256': hashlib.sha256(raw).hexdigest(), 'tasks': len(out), 'dropped': dropped}))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[sys.argv.index('--seed') + 1]) if '--seed' in sys.argv else 0)
