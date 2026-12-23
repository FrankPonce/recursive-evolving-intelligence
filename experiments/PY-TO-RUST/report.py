"""PY-TO-RUST profile report:      python report.py OUT [--smoke]      prints profile.md, writes profile.json; exit 1 if a check fails

OUT: tasks/all.jsonl, ss_plain/, ss_prof/ (bench_mode), life_plain/, life_prof/ (cascade), one_plain/, one_prof/ (ONE-REI-2's runner,
arm ONE), prof_ss/, prof_life/, prof_one/ (the hook's files), crossing.json."""
import ast
import collections
import glob
import importlib.util
import io
import json
import sys
import tokenize
from pathlib import Path

HERE = Path(__file__).resolve().parent; STREAM = 'S0-S3_XYZW.jsonl'
LIVES = (('Lifelong', 'life', 'FIXED'), ('Lifelong, ONE REI', 'one', 'ONE'))      # section, folder, arm


def module(p):
    s = importlib.util.spec_from_file_location(p.stem + '_pyrust', p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


V = module(HERE.parent / 'PEER-METER' / 'verdict.py'); KEYS = module(HERE.parent / 'PEER-METER' / 'life_keys.py').KEYS + ('units_outside_solves', 'eligible', 'used_learned')


def load(d):
    T = {k: collections.Counter() for k in ('stat', 'line', 'inc', 'incrust', 'rust_s', 'rust_n', 'offer')}; S = collections.Counter()
    for f in glob.glob(str(d / 'p*.json')):
        o = json.load(open(f, encoding='utf-8'))
        for k in T: T[k].update(o.get(k, {}))
        for *k, v in o['self']: S[tuple(k)] += v
    T['self'] = S
    return T


def functions(path):
    """[(first line, last line, code lines)] of a file's top-level functions and methods; code lines leave out blanks, comments and docstrings"""
    text = path.read_text(encoding='utf-8'); tree = ast.parse(text); code = set()
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        if t.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER): code.update(range(t.start[0], t.end[0] + 1))
    out = []
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef)) and n.body and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], 'value', None), ast.Constant):
            code -= set(range(n.body[0].lineno, n.body[0].end_lineno + 1))
    def walk(body):
        for n in body:
            if isinstance(n, ast.ClassDef): walk(n.body)
            elif isinstance(n, ast.FunctionDef): out.append((n.lineno, n.end_lineno, len(code & set(range(n.lineno, n.end_lineno + 1)))))
    walk(tree.body)
    return len(code), out


def used(dirs, J):
    U = {}
    for name, d in dirs:
        for f in glob.glob(str(d / 'p*.json')):
            for m, ls in json.load(open(f, encoding='utf-8')).get('used', {}).items():
                for l, v in ls.items(): U.setdefault(m, {}).setdefault(int(l), set()).update({name} if v & 1 else (), {'learning'} if v & 2 and name != 'single' else ())
    rows = []
    for m, ls in U.items():
        total, fs = functions(HERE.parents[1] / m); got = {k: 0 for k in ('single', 'lifelong', 'one', 'learning', 'any')}
        for a, b, n in fs:
            hit = set().union(*(ls.get(x, set()) for x in range(a + 1, b + 1)), set())        # the def line itself runs at import
            if a == b: hit = ls.get(a, set())
            for k in got: got[k] += n if (hit if k == 'any' else k in hit) else 0
        rows.append((m, total, got['any'], got['single'], got['lifelong'], got['one'], got['learning'], len(ls)))
    rows.sort(key=lambda r: -r[2]); t = [sum(r[i] for r in rows) for i in range(1, 8)]
    print('\n## Code REI uses\n\nCode lines without blanks, comments and docstrings. "In functions entered" counts whole top-level functions and methods that ran at least once.\n')
    print('| file | code lines | in functions entered | single shot | lifelong solving | ONE REI, lifelong solving | between lifelong solves (learning, harness calls) | lines that ran |\n|---|---|---|---|---|---|---|---|')
    print('| **all files used** | ' + ' | '.join(map(str, t)) + ' |')
    for r in rows: print('| ' + ' | '.join(map(str, r)) + ' |')
    J['used'] = rows


def pc(x, tot): return f'{100 * x / tot:.1f} %' if tot else '-'


def section(name, T, J):
    p = print; st = T['stat']; sel = [(k, v) for k, v in T['self'].items() if not k[1].startswith('outside') and not k[2].startswith('sitecustomize')]; tot = sum(v for _, v in sel)
    out = sum(v for k, v in T['self'].items() if k[1].startswith('outside')); R = lambda k: k[2].startswith('rust:')
    rust = sum(v for k, v in sel if R(k)); js = sum(v for k, v in sel if k[2] == 'json')
    p(f'\n## {name}\n\n{st["solves"]} solves, {st["solve_s"]:.0f} s in them by the clock ({st["solve_cpu_s"]:.0f} s CPU), {tot:.0f} s by the sampler ({st["samples"]} samples); outside solves {out:.0f} s.\n')
    p('| | s | share |\n|---|---|---|')
    for a, v in (('**Rust**', rust), ('**Python**', tot - rust), ('of it JSON (`cosmos.dump`)', js), ('garbage collector (inside both)', st['gc_s'])): p(f'| {a} | {v:.1f} | {pc(v, tot)} |')
    for kind in ('numbers', 'text'):
        a = sum(v for k, v in sel if k[0] == kind); b = sum(v for k, v in sel if k[0] == kind and R(k))
        if a: p(f'| tasks with {kind}: Rust | {b:.1f} of {a:.1f} | {pc(b, a)} |')
    G = collections.defaultdict(lambda: [0.0, 0.0])
    for k, v in sel: G[k[1]][R(k)] += v
    if out:
        O = collections.defaultdict(lambda: [0.0, 0.0])
        for k, v in T['self'].items():
            if k[1].startswith('outside'): O[k[1][9:]][R(k)] += v
        p('\nOutside solves (`harness` includes start-up and reading files; search stages here are the warm-up solve): ' + ', '.join(f'{k} {a:.1f} s Python + {b:.1f} s Rust' for k, (a, b) in sorted(O.items(), key=lambda x: -sum(x[1])) if a + b >= .05) + '.')
    p('\n| stage (`mh:` = run again by the multi-hypothesis step) | Python | Rust | all |\n|---|---|---|---|')
    for k, (a, b) in sorted(G.items(), key=lambda x: -sum(x[1]))[:20]: p(f'| {k} | {pc(a, tot)} | {pc(b, tot)} | {pc(a + b, tot)} |')
    F = collections.Counter(); M = collections.Counter(); C = collections.Counter(); RC = collections.Counter(); B = collections.Counter()
    for k, v in sel:
        F[k[2]] += v
        if k[3].startswith('rust:'): B[f'{k[2]} from {k[3][5:].split(":")[0]}'] += v
        if k[2] == 'json': C[k[3]] += v
        if R(k): RC[k[2], k[3].split(':')[0]] += v
        else: M['JSON' if k[2] == 'json' else k[2].split('.')[0]] += v
    p('\n| Python by module, own time | share | ceiling |\n|---|---|---|')
    for k, v in M.most_common(24): p(f'| {k} | {pc(v, tot)} | {1 / (1 - v / tot):.3f} |')
    p('\n| function, own time | share | whole function without its Rust part | ceiling of the whole |\n|---|---|---|---|')
    for k, v in [x for x in F.most_common(60) if not x[0].startswith('rust:')][:35]:
        w = T['inc'][k] - T['incrust'][k]; p(f'| {k} | {pc(v, tot)} | {pc(w, tot) if k != "json" else ""} | {f"{1 / (1 - min(.99, w / tot)):.3f}" if k != "json" else ""} |')
    p('\nLargest whole functions, Rust part taken off: ' + ', '.join(f'{k} {pc(v, tot)}' for k, v in sorted(((k, v - T['incrust'][k]) for k, v in T['inc'].items() if not k.startswith('rust:')), key=lambda x: -x[1]) if v < .6 * tot)[:2600])
    p('\n| Rust entry point | sampler | calls | µs per call (clock, Python called back included) |\n|---|---|---|---|')
    for k, v in T['rust_s'].most_common(14): p(f'| {k[5:]} | {pc(F[k], tot)} | {T["rust_n"][k]} | {1e6 * v / max(1, T["rust_n"][k]):.1f} |')
    if 'in_rust_s' not in st: raise SystemExit(f'{name}: recorded by a hook that has no in_rust_s; read it with check_clock.py')
    clock = sum(T['rust_s'].values()); sam = st['in_rust_s']; back = st['called_back_s']       # nested Rust calls count once
    p(f'\nAll Rust calls with the Python they call back: {clock:.1f} s by the wrappers\' clock, {sam:.1f} s by the sampler. Python called back from Rust: {pc(back, tot)}, mostly '
      + ', '.join(f'{k} {pc(v, tot)}' for k, v in B.most_common(8)) + '.')
    p('\nRust by caller: ' + ', '.join(f'{a[5:]} from {b} {pc(v, tot)}' for (a, b), v in RC.most_common(14)))
    p('\nJSON by caller: ' + ', '.join(f'{k} {pc(v, tot)}' for k, v in C.most_common(14)))
    p('\nLines: ' + ', '.join(f'{k} {pc(v, tot)}' for k, v in T['line'].most_common(25)))
    J[name] = {'solves': st['solves'], 'solve_s': st['solve_s'], 'sampled_s': tot, 'outside_s': out, 'in_rust_s': sam, 'rust_clock_s': clock, 'rust': rust / tot if tot else None, 'json': js / tot if tot else None, 'gc_s': st['gc_s'], 'called_back': back / tot if tot else None,
               'module': {k: v / tot for k, v in M.most_common()}, 'function': {k: v / tot for k, v in F.most_common(120)}, 'stage': {k: [x / tot for x in v] for k, v in G.items()},
               'whole_without_rust': {k: (v - T['incrust'][k]) / tot for k, v in T['inc'].most_common(400)}, 'rust_n': dict(T['rust_n'])}
    return abs(tot - st['solve_s']) <= .05 * max(1.0, st['solve_s']) and abs(clock - sam) <= .25 * clock


PARTS = (('running entries', lambda n, base: n), ('ranking', lambda n, base: n * (n + base)))      # part of the offer, how it should grow: ranking builds the table of all names for each entry


def offer(rows, T, J):
    """ONE REI's work before each solve, by session, and what it comes to with a larger library"""
    q = [r for r in rows if r['kind'] == 'solve']; sec = {x: [T['offer'].get(f'{i} offer, {x}', 0.0) for i in range(len(q))] for x, _ in PARTS}; n = [r.get('eligible') or 0 for r in q]
    out = [(r.get('units_outside_solves') or 0) / 1e11 for r in q]; G = collections.defaultdict(list)
    base = max([r['library'] - r['learned_items'] for r in rows if r['kind'] == 'session'], default=0)       # entries in the table that she did not learn here
    for i, r in enumerate(q): G[r['si']].append(i)
    mean = lambda v, ix: sum(v[i] for i in ix) / len(ix)
    print('\n### Choosing what to offer, before each solve (not in the solve times above)\n\n| session | solves | learned entries that run | charged, reference s per solve | running entries, s per solve | ranking, s per solve | the solve itself, s |\n|---|---|---|---|---|---|---|')
    for s, ix in sorted(G.items()): print(f'| {s + 1} | {len(ix)} | {mean(n, ix):.0f} | {mean(out, ix):.3f} | ' + ' | '.join(f'{mean(sec[x], ix):.3f}' for x, _ in PARTS) + f' | {sum((q[i].get("wall_s") or 0) - sec[PARTS[0][0]][i] - sec[PARTS[1][0]][i] for i in ix) / len(ix):.2f} |')
    fit = lambda v, g: sum(v) / max(1, sum(g(x, base) for x in n)); c = {'charged': fit(out, PARTS[0][1]), **{x: fit(sec[x], g) for x, g in PARTS}}
    print('\nExtrapolated (charged work and running entries in proportion to the number of entries, ranking to entries times all names, ' + str(base) + ' of them not learned here; the sessions above show how well that holds):\n\n| learned entries | charged, reference s per solve | running entries, s | ranking, s |\n|---|---|---|---|')
    for m in (120, 250, 500, 1000): print(f'| {m} | {c["charged"] * m:.2f} | {c[PARTS[0][0]] * m:.2f} | {c[PARTS[1][0]] * m * (m + base):.2f} |')
    J['offer'] = {'per_entry': c, 'sessions': {s + 1: {'solves': len(ix), 'entries': mean(n, ix), 'charged': mean(out, ix), **{x: mean(sec[x], ix) for x, _ in PARTS}} for s, ix in G.items()}}


def main():
    out = Path(sys.argv[1]); smoke = '--smoke' in sys.argv; J = {}; G = {}
    ids = {json.loads(x)['id'] for x in open(out / 'tasks' / 'all.jsonl', encoding='utf-8') if x.strip()}
    a, b = V.rows(out / 'ss_plain'), V.rows(out / 'ss_prof')
    L = {(d, k): V.load(out / f'{d}_{k}' / f'{arm}__{STREAM}') for _, d, arm in LIVES for k in ('plain', 'prof')}; l = {k: [{x: r.get(x) for x in KEYS} for r in v] for k, v in L.items()}
    ss = load(out / 'prof_ss'); P = {d: load(out / f'prof_{d}') for _, d, _ in LIVES}
    print('# PY-TO-RUST profile\n'); W = [sum(x['wall_s'] for x in r.values()) for r in (a, b)]
    w = {d: [sum(x.get('wall_s') or 0 for x in L[d, k] if x['kind'] == 'solve') for k in ('plain', 'prof')] for _, d, _ in LIVES}
    print(f'Wall time plain and profiled: single shot {W[0]:.0f} and {W[1]:.0f} s ({100 * (W[1] / W[0] - 1):+.1f} %)' + ''.join(f', {n} {w[d][0]:.0f} and {w[d][1]:.0f} s ({100 * (w[d][1] / max(.001, w[d][0]) - 1):+.1f} %)' for n, d, _ in LIVES) + '.')
    agree = [section('Single shot', ss, J), *[section(n, P[d], J) for n, d, _ in LIVES]]; offer(L['one', 'prof'], P['one'], J)
    x = json.loads((out / 'crossing.json').read_text(encoding='utf-8')); J['crossing'] = x; s = x['share']
    e = J['Single shot']['function'].get('rust:Kernel.execute_one', 0)
    print(f'\n## The border\n\n`Kernel.execute_one`, {x["calls"]} sampled calls replayed ({x["errors"]} end in an error; {x["left_out"]} left out), {x["us_per_call"]:.1f} µs each: empty call {100 * s["call"]:.0f} %, reading the program {100 * s["parse"]:.0f} %, '
          f'values in and out {100 * s["values"]:.0f} %, exception objects {100 * s["error"]:.0f} %, evaluation {100 * s["evaluation"]:.0f} %. Of the single-shot wall time the border is about {100 * e * (1 - s["evaluation"]):.1f} %, '
          f'reading programs alone {100 * e * s["parse"]:.1f} %. {100 * ss["stat"]["exec_same"] / max(1, ss["rust_n"]["rust:Kernel.execute_one"]):.0f} % of the calls repeat the program of the call before.\n')
    used((('single', out / 'prof_ss'), ('lifelong', out / 'prof_life'), ('one', out / 'prof_one')), J); print()
    G['every task has a row in both runs, no error rows'] = set(a) == set(b) == ids and not any('error' in r for r in [*a.values(), *b.values()])
    G['profiled rows equal the plain rows (programs, routes, charged units)'] = not V.identical(a, b)
    for n, d, _ in LIVES: G[f'{n}: profiled rows equal the plain ones, no error rows'] = bool(l[d, 'plain']) and l[d, 'plain'] == l[d, 'prof'] and not any(str(r.get('via')).startswith('error') for r in L[d, 'plain'])
    G['every solve started in the full language'] = all(T['stat']['reduced'] == 0 < T['stat']['solves'] for T in (ss, *P.values()))
    G['every solve was seen by the profiler'] = ss['stat']['solves'] >= len(ids) and all(P[d]['stat']['solves'] >= sum(r['kind'] == 'solve' for r in L[d, 'prof']) for _, d, _ in LIVES)
    G['sampler and clock agree (solves within 5 %, Rust calls within 25 %)'] = all(agree) or smoke
    G['Rust ran'] = J['Single shot']['rust'] > 0
    for k, v in G.items(): print(f'- check, {k}: {"PASS" if v else "FAIL"}')
    J['wall'] = {'ss': W, **w}; J['checks'] = G; (out / 'profile.json').write_text(json.dumps(J, indent=1), encoding='utf-8')
    return 0 if all(G.values()) else 1


if __name__ == '__main__': sys.exit(main())
