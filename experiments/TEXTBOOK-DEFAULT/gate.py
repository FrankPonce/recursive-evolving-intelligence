"""TEXTBOOK-DEFAULT: the runner's helpers and the verdict under PLAN.md (frozen). Prints counts only: no task, function or program.

    python gate.py flip TREE SINGLE LIFELONG        write the two defaults ('first', 'last' or 'off') into a copy of the tree
    python gate.py single OUT TASKS FTASKS          part 'single': compares the runs, strips the rows, writes OUT/summary.json
    python gate.py life OUT ARM [REPEAT:REFERENCE ...]   part 'life-*'
    python gate.py wall OUT TASKS                   part 'wall-*'
    python gate.py unit OUT ARM [REFERENCE_TREE]    part 'unit-*'
    python gate.py final RESULTS                    all parts together: prints verdict.md, writes verdict.json
Exit 1 if a check of the part fails, or, for final, if a part is missing or a check failed.
"""
import glob
import importlib.util
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location('tb3_check', HERE.parent / 'TEXTBOOK-3' / 'check.py'); C3 = importlib.util.module_from_spec(_s); _s.loader.exec_module(C3)
G0 = C3.G0
ALPHA = 0.05
PLACES = ('first', 'last')
ARMS = ('today', *PLACES)
PARTS = ('single', 'life-today', 'life-first', 'life-last', 'wall-1', 'wall-2', 'wall-3', 'unit-first', 'unit-last')
LINE = "TEXTBOOK_DEFAULT = {'single-shot': '', 'lifelong': ''}"
LIFE_KEYS = ('kind', 'si', 'phase', 'task_id', 'units', 'fit', 'via', 'prog', 'hidden_ok', 'library_new')           # as ONE-REI-2's determinism check
KNOWN = {'engine/tests/test_eh2a1.py', 'tests/test_paper_sources.py'}      # fails on main too; needs a git history


def flip(tree, single, lifelong):
    f = Path(tree) / 'rei' / 'defaults.py'; s = f.read_text(encoding='utf-8'); v = {'off': '', 'first': 'first', 'last': 'last'}
    if s.count(LINE) != 1: print('defaults.py: the line to change is not there once'); return 1
    f.write_bytes(s.replace(LINE, f"TEXTBOOK_DEFAULT = {{'single-shot': {v[single]!r}, 'lifelong': {v[lifelong]!r}}}").encode('utf-8')); return 0


def save(out, part, checks, **data):
    Path(out, 'summary.json').write_text(json.dumps({'part': part, 'checks': checks, **data}, indent=1) + '\n', encoding='utf-8')
    for k, v in checks.items(): print(f'{"PASS" if v else "FAIL"}  {k}')
    return 0 if all(checks.values()) else 1


def differing(a, b): return len({d[0] for d in G0.differences(a, b)})


def read(f): return [json.loads(l) for l in Path(f).read_text(encoding='utf-8').splitlines() if l.strip()]


# ---- parts -----------------------------------------------------------------------------------------------------------
def arm(rows):
    g, w = G0.score(rows); t = sorted(r.get('wall_s') or 0 for r in rows.values()); n = len(rows)
    return {'right': len(g), 'wrong': len(w), 'wall_s': round(sum(t), 1), 'median_wall_s': t[n // 2] if n else None, 'units_s': round(sum(r.get('units') or 0 for r in rows.values()) / 1e11, 1)}


def single(out, tasks, ftasks):
    out = Path(out); raw = lambda n: G0.bench_rows(out / 'raw' / n); fraw = Path(ftasks).parents[1] / 'raw'; checks, res = {}, {}  # noqa: E731
    n = len(read(tasks)); full = {a: raw(a) for a in ('today', 'off', 'legacy_today', 'legacy', *PLACES)}
    for a, rows in full.items(): checks[f'the 724, {a}: a row for every task, no error'] = len(rows) == n and not any('error' in r for r in rows.values())
    checks['REI_TEXTBOOK=0: every row equals main\'s'] = differing(full['today'], full['off']) == 0
    checks['REI_LEGACY_DEFAULTS=1: every row equals main\'s under the same switch'] = differing(full['legacy_today'], full['legacy']) == 0
    bad = lambda rows: sum('hidden_compiled' in r and r['hidden_compiled'] != r.get('hidden_kernel') for r in rows.values())  # noqa: E731
    for p in PLACES:
        rows = full[p]; again = {**raw(f'{p}_h1'), **raw(f'{p}_h2')}
        checks[f'{p}, Gate 0: reverse order, other worker count, other hash seed: every row equal'] = differing(rows, raw(f'{p}_rev')) == 0
        checks[f'{p}, Gate 0: in two halves, other hash seeds: every row equal'] = differing(rows, again) == 0
        own = [r for r in rows.values() if 'd_tb_' in (r.get('program') or '')]
        checks[f'{p}: compiled programs agree with REI (as today), and every answer with a textbook function compiles'] = bad(rows) <= bad(full['today']) and not any('compile_error' in r for r in own)
        checks[f'{p}: no answer of the textbook\'s turn refused by the check after it'] = not any((r.get('textbook') or {}).get('refused') for r in rows.values())
    sets = {'dev': (out / 'raw', tasks, ARMS), 'f': (fraw, ftasks, ARMS)}
    for s, (d, ts, arms) in sets.items():
        for a in arms:
            C3.strip(d, ts, a, out / s)
        rows = {a: {r['id']: r for r in read(out / s / f'{a}.jsonl')} for a in arms}; m = len(read(ts))
        if s == 'f': checks['F0-F7: a row for every task in every arm, no error'] = all(len(rows[a]) == m and not any('error' in r for r in rows[a].values()) for a in arms)
        res[s] = {'tasks': m, 'arms': {a: arm(rows[a]) for a in arms}, **{f'{p} against today': C3.compare(rows['today'], rows[p]) for p in PLACES}, 'last against first': C3.compare(rows['first'], rows['last']),
                  'by_property': {p: C3.wrong_table(rows[p], rows['today']) for p in PLACES}}
    return save(out, 'single', checks, sets=res)


def life(out, name, *repeats):
    """repeats: FOLDER:REFERENCE, where FOLDER's streams must equal the same streams of REFERENCE"""
    out = Path(out); load = lambda d: {Path(f).name: read(f) for f in sorted(glob.glob(str(out / 'raw' / d / 'ONE__*.jsonl')))}; key = lambda r: {k: r.get(k) for k in LIFE_KEYS}  # noqa: E731
    main = load(name); solves = [(s, r) for s, rs in main.items() for r in rs if r['kind'] == 'solve']; streams = json.loads((out / 'raw' / name / 'config.json').read_text(encoding='utf-8'))['streams']
    checks = {f'{name}: every stream finished, no error': len(main) == len(streams) and all(rs and rs[-1]['kind'] == 'session' for rs in main.values()) and not any(str(r.get('via')).startswith('error') for _, r in solves),
              f'{name}: no solve beyond its allowance': not any(r['spend_violation'] for _, r in solves)}
    for x in repeats:
        d, ref = x.split(':'); a, b = load(d), load(ref)
        checks[f'{d}: every row equals {ref}\'s'] = bool(a) and all(list(map(key, rs)) == list(map(key, b.get(s, []))) for s, rs in a.items())
    seen, lines = {}, []
    for s, r in solves:
        k = f"{s[5:-6]}|{r['si']}|{r['phase']}|{r['task_id']}"; seen[k] = seen.get(k, 0) + 1
        lines.append(json.dumps({'key': f'{k}|{seen[k]}', 'fit': r['fit'], 'hidden_ok': r['hidden_ok'], 'units': r['units'], 'wall_s': r['wall_s'], 'cpu_s': r['cpu_s'], 'level': r['level']}))
    (out / 'rows.jsonl').write_text(''.join(l + '\n' for l in lines), encoding='utf-8')
    return save(out, f'life-{name}', checks, solves=len(solves), learned=[rs[-1].get('learned_items') for rs in main.values()])


def wall(out, tasks):
    out = Path(out); n = len(read(tasks)); rows = {a: G0.bench_rows(out / 'raw' / a) for a in ARMS}; res = {}
    timed = {a: {r['id']: r.get('wall_s') or 0 for f in glob.glob(str(out / 'raw' / a / 'rows-w*.jsonl')) for r in read(f)} for a in ARMS}
    for a in ARMS:
        t = sorted(timed[a].values()); res[a] = {**arm(rows[a]), 'wall_s': round(sum(t), 1), 'median_wall_s': t[len(t) // 2] if t else None, 'longest_s': t[-1] if t else None}
    return save(out, out.name, {f'{a}: a row for every task, no error': len(rows[a]) == n and not any('error' in r for r in rows[a].values()) for a in ARMS}, arms=res)


def unit(out, name, reference=None):
    """a module counts as failed if it fails (or runs no test) in the tree with the default on, twice, and passes in today's main"""
    out = Path(out); r = json.loads((out / 'suite.json').read_text(encoding='utf-8')); fails = lambda v: bool(v.get('bad')) or not v.get('ran')  # noqa: E731
    failing = sorted(m for m, v in r.items() if fails(v) and m not in KNOWN); also = []
    for m in failing if reference else []:
        engine = m.startswith('engine/'); d = Path(reference) / 'engine' if engine else Path(reference)
        p = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', m.rsplit('/', 1)[1]], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        ran = re.search(r'^Ran (\d+) test', p.stdout.decode('utf-8', 'replace'), re.M)
        if p.returncode or not ran or ran.group(1) == '0': also.append(m)
    mine = [m for m in failing if m not in also]
    for m in mine: print(m, r[m].get('bad') or 'ran no test'); print((r[m].get('tail') or '')[-1200:])
    return save(out, f'unit-{name}', {f'{name}: every module passes, or fails in today\'s main as well': len(r) > 0 and not mine}, modules=len(r), tests=sum(v.get('ran', 0) for v in r.values()), failing=mine, failing_in_main_too=also)


# ---- verdict ---------------------------------------------------------------------------------------------------------
def life_compare(a, b):
    a, b = ({r['key']: {**r, 'hidden_kernel': r['hidden_ok']} for r in x} for x in (a, b)); (g0, w0), (g, w) = G0.score(a), G0.score(b)
    per = {s: sum(k.startswith(s) for k in g) - sum(k.startswith(s) for k in g0) - 2 * (sum(k.startswith(s) for k in w) - sum(k.startswith(s) for k in w0)) for s in sorted({k.split('|')[0] for k in a})}
    return {'same_tasks': set(a) == set(b), 'today': [len(g0), len(w0)], 'on': [len(g), len(w)], 'score': len(g) - len(g0) - 2 * (len(w) - len(w0)), 'gained': len(g - g0), 'lost': len(g0 - g),
            'streams': per, 'p_streams': C3.C.flip_p(list(per.values()))}


def decide(ok, dev, life, real, order):
    """the rule. ok[p]: every check that place needs; dev[p]: against today on the 724; life[p]: score; real[p]: median solves, today's under 'today'. -> (single-shot default, lifelong default, why)"""
    why = []
    for i, p in enumerate(order):
        lacks = [] if ok[p] else ['a check failed']
        if dev[p]['score'] <= 0 or dev[p]['p'] >= ALPHA: lacks.append('not above today on the 724 with p < 0.05')
        slow = real[p] < real['today']
        if not lacks and not slow: return p, p if life[p] > 0 else 'off', '; '.join(why + [f'{p} passes'])
        why.append(f'{p} fails: ' + '; '.join(lacks + [f'{real[p]:g} solves at 10 real seconds, today {real["today"]:g}'] * slow))
        if i == 0 and lacks: break                          # the fallback is for the clock alone
    return 'off', 'off', '; '.join(why)


def final(root):
    root = Path(root); got = {p: json.loads((root / p / 'summary.json').read_text(encoding='utf-8')) for p in PARTS if (root / p / 'summary.json').exists()}; missing = [p for p in PARTS if p not in got]
    md = ['# TEXTBOOK-DEFAULT: taught knowledge, development evidence', '']; out = {'missing': missing, 'checks': {p: g['checks'] for p, g in got.items()}}
    if 'single' in got:
        for s, title in (('dev', 'The 724, work budget'), ('f', 'F0-F7, reused, warning only')):
            x = got['single']['sets'][s]; out[s] = x
            md += [f'## {title}', '', '| arm | right / wrong | score | newly right | lost | p | wall s | median wall s |', '|---|---|---|---|---|---|---|---|']
            for a, v in x['arms'].items():
                c = x.get(f'{a} against today'); md.append(f'| {a} | {v["right"]} / {v["wrong"]} | ' + (f'{c["score"]:+d} | {c["gained"]} | {c["lost"]} | {c["p"]:.4f}' if c else '| | |') + f' | {v["wall_s"]:.0f} | {v["median_wall_s"]:.2f} |')
            c = x['last against first']; md += ['', f'last against first: {c["score"]:+d} ({c["gained"]} newly right, {c["lost"]} lost, {c["more_wrong"]:+d} wrong)', '']
    lf = {}
    if all(f'life-{a}' in got for a in ARMS):
        rows = {a: read(root / f'life-{a}' / 'rows.jsonl') for a in ARMS}; md += ['## Lifelong, 8 streams', '', '| arm | right / wrong | score | newly right | lost | streams above 0 | p, streams | wall h |', '|---|---|---|---|---|---|---|---|']
        h = lambda a: sum(r['wall_s'] for r in rows[a]) / 3600  # noqa: E731
        lf = {p: life_compare(rows['today'], rows[p]) for p in PLACES}; md.append(f'| today | {lf["first"]["today"][0]} / {lf["first"]["today"][1]} | | | | | | {h("today"):.2f} |')
        md += [f'| {p} | {v["on"][0]} / {v["on"][1]} | {v["score"]:+d} | {v["gained"]} | {v["lost"]} | {sum(x > 0 for x in v["streams"].values())} of {len(v["streams"])} | {v["p_streams"]:.3f} | {h(p):.2f} |' for p, v in lf.items()] + ['']
        out['life'] = lf; out['checks']['life'] = {f'{p}: the same solves as today': v['same_tasks'] for p, v in lf.items()}
    real = {}
    if all(f'wall-{k}' in got for k in (1, 2, 3)):
        W = {a: [got[f'wall-{k}']['arms'][a] for k in (1, 2, 3)] for a in ARMS}; real = {a: statistics.median(v['right'] for v in W[a]) for a in ARMS}
        md += ['## The 724 at 10 real seconds, three runs', '', '| arm | right / wrong, runs 1 to 3 | median right | wall s | longest task s |', '|---|---|---|---|---|']
        md += [f'| {a} | ' + ', '.join(f'{v["right"]} / {v["wrong"]}' for v in W[a]) + f' | {real[a]:g} | ' + ', '.join(f'{v["wall_s"]:.0f}' for v in W[a]) + f' | {max(v["longest_s"] for v in W[a]):.1f} |' for a in ARMS] + ['']
        out['wall'] = {a: {'runs': W[a], 'median_right': real[a]} for a in ARMS}
    flat = [(p, k, v) for p, c in out['checks'].items() for k, v in c.items()]
    md += ['| part | check | |', '|---|---|---|'] + [f'| {p} | {k} | {"PASS" if v else "FAIL"} |' for p, k, v in flat] + ['']
    if missing: text = f'incomplete, no verdict: {", ".join(missing)} missing'
    else:
        dev = got['single']['sets']['dev']; order = ['last', 'first'] if dev['last against first']['score'] > 0 else ['first', 'last']
        # a check that names only the other place does not count against this one
        ok = {p: all(v for q, k, v in flat if not (q.endswith(f'-{o}') or k.startswith((f'{o}:', f'{o},')) or f', {o}:' in k)) for p, o in zip(PLACES, PLACES[::-1])}
        s, l, why = decide(ok, {p: dev[f'{p} against today'] for p in PLACES}, {p: lf[p]['score'] for p in PLACES}, real, order); out.update(order=order, single_shot=s, lifelong=l, why=why)
        fw = [p for p in PLACES if got['single']['sets']['f'][f'{p} against today']['score'] <= 0]
        text = f'single shot: {s}; lifelong: {l}. Candidate first, then fallback: {", ".join(order)}. {why}.' + (f' WARNING from F: {", ".join(fw)} not above 0' if fw else ' No warning from F')
    out['verdict'] = text; md.append(f'**Verdict: {text}.**')
    (root / 'verdict.json').write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8'); (root / 'verdict.md').write_text('\n'.join(md) + '\n', encoding='utf-8'); print('\n'.join(md))
    return 0 if not missing and all(v for *_, v in flat) else 1


if __name__ == '__main__':
    cmd, *a = sys.argv[1:] or ['']
    if cmd not in ('flip', 'single', 'life', 'wall', 'unit', 'final'): sys.exit(__doc__)
    sys.exit(globals()[cmd](*a))
