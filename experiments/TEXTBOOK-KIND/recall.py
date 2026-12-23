"""Recall of the textbook picker's probe pass (rei/textbook.py shortlist) on made-up integer-list compositions, at 100, 200 and all 415
functions of volumes 1-4 (build phase; made-up tasks only, no task of ours). Volumes 2-4 are read from DIR (checked by SHA-256).
    py -3.12 recall.py DIR OUT.json [N_TASKS]
Per task and library size: do the needed functions survive into the probe pass's 50 (and 100), into the final 6 after it, into the
final 6 of the picker run on every matching function (no shortlist, the honest slow picker), and into the final 6 of the old cap
(the first 50 matching by book position)? With the visits of each."""
import hashlib, importlib.util, json, random, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from rei import engine  # noqa: F401
from rei import textbook as T
VOL = {'textbook2.py': '7f9d35863785b54fa4cbbb531c624fe50e6e3e7b534a3b4577de41a55ccd1d99',
       'textbook3.py': '93d40c7aa9d792456e9f65edd964f4537f5942c046e3ea5084a7841c3d1c5c9c',
       'textbook4.py': '43f9a79b60156ec16cc915b6ab7c53d2d088bea97e6ff923f88a082fc492439b'}
d = Path(sys.argv[1]); n_tasks = int(sys.argv[3]) if len(sys.argv) > 3 else 100
book = list(T.book())
for f, sha in VOL.items():
    assert hashlib.sha256((d / f).read_bytes()).hexdigest() == sha, f
    s = importlib.util.spec_from_file_location(f[:-3], d / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    for e in m.FUNCTIONS:
        a = e['args']
        if a[:1] == ['list[int]'] and a[1:] in ([], ['int']) and e['returns'] in ('list[int]', 'int'):
            book.append({'name': 'v_' + e['name'], 'fn': e['fn'], 'param': len(a) == 2, 'returns': 'list' if e['returns'] == 'list[int]' else 'int'})
        else:
            book.append({'name': 'v_' + e['name'], 'fn': e['fn'], 'args': a, 'returns': e['returns']})
allb = list(enumerate(book)); ints = [(i, e) for i, e in allb if 'args' not in e]
rng = random.Random('textbook-kind-recall')
def run(e, x, k): return T.apply(e, x, k, lambda v: None)
def task():
    while True:
        depth = rng.choice((1, 1, 2)); chain = []
        for j in range(depth):
            pool = [p for p in ints if p[1]['returns'] == 'list'] if j < depth - 1 else ints
            i, e = rng.choice(pool); chain.append((i, e, rng.randint(1, 5) if e['param'] else None))
        xs = [[rng.randint(-9, 20) for _ in range(rng.randint(3, 8))] for _ in range(8)]
        try:
            cur = xs
            for i, e, k in chain:
                nxt = [run(e, v, k) for v in cur]
                if repr(nxt) == repr(cur): raise ValueError
                cur = nxt
        except ValueError:
            continue
        if len({repr(y) for y in cur}) < 2 or any(isinstance(y, list) and not y for y in cur): continue
        return [{'input': x, 'output': y} for x, y in zip(xs, cur)], sorted({i for i, _, _ in chain}), depth
rows = []; t0 = time.time()
tasks = [task() for _ in range(n_tasks)]
for cases, need, depth in tasks:
    r = {'depth': depth}
    for size in (100, 200, len(book)):
        others = [i for i, _ in allb if i not in need]
        lib_ids = sorted(set(need) | set(rng.sample(others, max(0, size - len(need)))))
        lib = [(i, book[i]) for i in lib_ids]
        match = T.kind_filter(cases, lib)
        s50, v50 = T.shortlist(cases, match, 50, table_of=allb); s100, _ = T.shortlist(cases, match, 100, table_of=allb)
        o_s, vs = T.pick(cases, s50, 6); o_f, vf = T.pick(cases, match, 6); o_c, vc = T.pick(cases, match[:50], 6)
        got = lambda o: set(need) <= {i for i, _ in o}  # noqa: E731
        r[size] = {'matching': len(match), 'in_short50': got(s50), 'in_short100': got(s100), 'final6_short': got(o_s),
                   'final6_full': got(o_f), 'final6_oldcap': got(o_c), 'visits_short': vs + v50, 'visits_full': vf, 'visits_oldcap': vc}
    rows.append(r)
out = {'tasks': len(rows), 'functions': len(book), 'integer_list_capable': len(ints), 'seconds': round(time.time() - t0)}
for size in (100, 200, len(book)):
    rs = [r[size] for r in rows]
    out[str(size)] = {k: round(sum(x[k] for x in rs) / len(rs), 4) for k in rs[0]}
    for dd in (1, 2):
        sub = [r[size] for r in rows if r['depth'] == dd]
        out[f'{size}_depth{dd}'] = {k: round(sum(x[k] for x in sub) / max(1, len(sub)), 4) for k in ('in_short50', 'final6_short', 'final6_full', 'final6_oldcap')}
Path(sys.argv[2]).write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))
