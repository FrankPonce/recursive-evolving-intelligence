"""Nested-evidence materializer for CTX-2 (Astra, 2026-12-20): one family JSON (brief-v3 format) -> per session
  <FAM><S>-io.json        exactly the v3 materialization (8 visible + 8 hidden; AB-1 materializer semantics, same seed)
  <FAM><S>-io-v16.json    the same 8 hidden; visible = the v3 visible 8 + the next 8 inputs of the same seeded sequence
  <FAM><S>-io-v32.json    the same 8 hidden; visible = the v3 visible 8 + the next 24 inputs
The first 8 visible cases and all hidden cases are byte-identical across the three conditions; only extra evidence is
added. Inputs follow the v3 distribution (lists of 3-9 integers in 0..99), drawn from one random.Random(f"{seed}:{id}")
stream: positions 0-7 visible, 8-15 hidden (exactly v3), 16-39 the extra visible inputs. A task is dropped exactly as in
v3; a task whose reference fails on an EXTRA input is kept in v3 and recorded as v4-ineligible (dropped from v16/v32 in
every session, so those conditions share one task set). Run with `python -I` OUTSIDE the repository: the author's code
is executed here. Prints counts only.

    python -I materialize_nested.py FAMILY.json OUTDIR [--seed 0]
"""
import hashlib, json, random, sys
from pathlib import Path


def inputs(seed, tid, n):
    rng = random.Random(f"{seed}:{tid}"); xs, seen = [], set()
    while len(xs) < n:
        x = [rng.randrange(100) for _ in range(rng.randint(3, 9))]
        if tuple(x) not in seen:
            seen.add(tuple(x)); xs.append(x)
    return xs


def ok_list(y):
    return isinstance(y, list) and all(type(v) is int for v in y)


def main(src, out, seed=0):
    raw = open(src, 'rb').read(); fam = json.loads(raw.decode('utf-8-sig')); env = {}
    for s in fam['concepts'].values():
        exec(s, env)
    out = Path(out); out.mkdir(parents=True, exist_ok=True); report = {'family': fam['family'], 'source sha256': hashlib.sha256(raw).hexdigest()}
    for S in ('A', 'B'):
        v3, v16, v32, dropped, inelig = [], [], [], [], []
        for t in fam['sessions'][S]:
            loc = dict(env); exec(t['code'], loc); f = loc['f']
            xs = inputs(seed, t['id'], 40)                 # the first 16 equal the v3 materializer's 16 inputs
            try:
                ys = [f(list(x)) for x in xs[:16]]
                assert all(ok_list(y) for y in ys) and len({tuple(y) for y in ys[:8]}) >= 2
            except Exception:
                dropped.append(t['id']); continue
            base = {'id': t['id'], 'level': t['level'], 'uses': t.get('uses', [])}
            vis = [{'input': x, 'output': y} for x, y in zip(xs[:8], ys[:8])]
            hid = [{'input': x, 'output': y} for x, y in zip(xs[8:16], ys[8:16])]
            v3.append({**base, 'cases': vis, 'hidden': hid})
            try:
                extra = [f(list(x)) for x in xs[16:40]]
                assert all(ok_list(y) for y in extra)
            except Exception:
                inelig.append(t['id']); continue
            ex = [{'input': x, 'output': y} for x, y in zip(xs[16:40], extra)]
            v16.append({**base, 'cases': vis + ex[:8], 'hidden': hid})
            v32.append({**base, 'cases': vis + ex, 'hidden': hid})
        name = fam['family'] + S
        one = {'family': name, 'concepts': fam['concepts'], 'tasks': fam['sessions'][S]}   # as materialize_sessions.py
        meta = {'family': name, 'source sha256': hashlib.sha256(json.dumps(one).encode('utf-8')).hexdigest()}
        json.dump({**meta, 'tasks': v3}, open(out / f'{name}-io.json', 'w'))
        json.dump({**meta, 'evidence': 16, 'tasks': v16}, open(out / f'{name}-io-v16.json', 'w'))
        json.dump({**meta, 'evidence': 32, 'tasks': v32}, open(out / f'{name}-io-v32.json', 'w'))
        report[S] = {'tasks v3': len(v3), 'tasks v16/v32': len(v16), 'dropped': len(dropped), 'v4-ineligible': len(inelig)}
    print(json.dumps(report))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[sys.argv.index('--seed') + 1]) if '--seed' in sys.argv else 0)
