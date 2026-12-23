"""NATIVE-CORE gate for 2a + 2b + 2c together, under GATE.md (frozen).

    python gate_verdict.py tree DIR [SHA256]          hash of a tree's code; with SHA256: exit 1 if it is another tree
    python gate_verdict.py early OUT                  after the first round of single shot: exit 1 if a row differs from main
    python gate_verdict.py final OUT [--smoke]        prints verdict.md, writes verdict.json; exit 1 if an identity gate fails
    python gate_verdict.py wall OUT [--smoke]         prints wall.md: right and wrong at real seconds (no verdict)
"""
import collections
import hashlib
import importlib.util
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location('audit_gate', HERE.parent / 'AUDIT-FIXES' / 'gate.py'); G0 = importlib.util.module_from_spec(_s); _s.loader.exec_module(G0)
ARMS, RUNS = ('M', 'A', 'B', 'N'), (1, 2, 3)
NAME = {'M': 'main', 'A': '2a JSON text', 'B': '2a + 2b meter', 'N': '2a + 2b + 2c, all three'}
PROFILES = {'def': "lifelong, today's default", 'one': 'lifelong, ONE REI'}
NEED = {'ss': 0.10, 'def': 0.05}                          # smallest saving of N against main for turning the three steps on
SLOWER = 0.01                                             # no profile more than this slower
SETS = ('dev592', 'dev83', 'sm55')


def tree(d):
    h = hashlib.sha256(); d = Path(d)
    for f in sorted((f for g in ('rei/**/*.py', 'engine/exnihilo/**/*.py', 'native/rei_native/src/**/*.rs') for f in d.glob(g)), key=lambda f: f.relative_to(d).as_posix()):
        h.update(f.relative_to(d).as_posix().encode() + b'\0' + f.read_bytes() + b'\0')
    return h.hexdigest()


def load(f): return [json.loads(x) for x in open(f, encoding='utf-8') if x.strip()] if Path(f).exists() else []


def cfg(p): return json.loads(Path(p).read_text(encoding='utf-8')) if Path(p).exists() else {}


def raw(d): return [r for f in sorted(Path(d).glob('rows-w*.jsonl')) for r in load(f)]


def kind(i): return 'sm55' if i.startswith('SM0-') else 'dev592' if i[:1] == 'S' and i[2:4] in ('A:', 'B:') else 'dev83'


def state(r): return 'error' if 'error' in r else 'unsolved' if not r.get('fit') else {True: 'right', False: 'wrong'}.get(r.get('hidden_kernel'), 'not judged')


def life_file(out, arm, run, prof, order):
    d = out / f'life_{arm}_{run}' / f'{prof}_{order}'; f = sorted(d.glob('*__*.jsonl'))
    return f[0] if f else d / 'missing.jsonl'


def plain(r):
    """a lifelong row without the clock's readings"""
    r = {k: v for k, v in r.items() if k not in ('wall_s', 'cpu_s')}
    if 'consolidation' in r: r['consolidation'] = {k: v for k, v in r['consolidation'].items() if k not in ('wall_s', 'cpu_s')}
    return r


def life_wall(rows): return sum(r['wall_s'] if r['kind'] == 'solve' else r['consolidation']['wall_s'] for r in rows)


class Gates:
    def __init__(self): self.ok, self.notes = collections.OrderedDict(), []

    def add(self, name, good, note=''):
        self.ok[name] = self.ok.get(name, True) and bool(good)
        if not good and note: self.notes.append(f'{name}: {note}')

    def same(self, name, ref, rows, what):
        d = G0.differences(ref, rows); ids = sorted({x[0] for x in d})
        self.add(name, ref and not d, f'{what}: {len(ids)} of {len(ref)} rows differ, fields {sorted({str(x[1]) for x in d})[:8]}, first {str(d[0])[:300] if d else "no rows"}')


def ss_rows(g, out, names, ids):
    ref = G0.bench_rows(out / 'ss_M_1'); name = 'single shot: every row of every run equals main, all fields but the clock'
    g.add('single shot: a row for every task, no error', set(ref) == ids and not any('error' in r for r in ref.values()), f'main: {len(ref)} rows for {len(ids)} tasks')
    for n in names:
        if n != 'M_1': g.same(name, ref, G0.bench_rows(out / f'ss_{n}'), f'ss_{n}')
    return ref


def ran(g, name, c, arm):
    """the run was what its name says: native build of its own tree, native3 in every worker, the steps in their modes"""
    w = c.get('applied'); w = w.get('workers') if isinstance(w, dict) else w
    label = 'every run used its own native build and its arm\'s switches'
    g.add(label, c.get('run', {}).get('native', {}).get('matches_tree') is True, f'{name}: native build not from its tree')
    want = {'M': None, 'P': 'python python python', 'A': 'native python python', 'B': 'native native python', 'N': 'native native native',
            'C1': 'check check python', 'C2': 'native native check'}[arm]
    env = c.get('run', {}).get('environment', {}); got = ' '.join(env[k] for k in ('REI_TEXT', 'REI_METER', 'REI_RUN') if k in env) or None
    g.add(label, got == want, f'{name}: switches {got}')
    if w is None and ' one ' in name: return               # ONE REI's runner does not record its workers: build and switches are all there is
    g.add(label, w and all(x and x['backend'] == 'native3' and not x['native_missing'] for x in w), f'{name}: not native3 in every worker')
    for x in (w or []) if want else []:
        core = (x or {}).get('core') or {}; got = ' '.join(core.get(k, {}).get('mode', '-') for k in ('native_text', 'native_meter', 'native_run'))
        g.add(label, got == want and all(v['installed'] == (v['mode'] != 'python') for v in core.values()), f'{name}: {core}')


def compared(cs):
    n = collections.Counter()
    for c in cs:
        w = c.get('applied'); w = w.get('workers') if isinstance(w, dict) else w
        for x in w or []:
            for v in ((x or {}).get('core') or {}).values(): n.update(v.get('checked') or {})
    return n


def early(out):
    g = Gates(); ids = {json.loads(l)['id'] for l in open(out / 'tasks' / 'all.jsonl', encoding='utf-8') if l.strip()}
    ss_rows(g, out, [f'{a}_1' for a in ARMS], ids)
    for a in ARMS: ran(g, f'ss_{a}_1', cfg(out / f'ss_{a}_1' / 'config.json'), a)
    for k, v in g.ok.items(): print(f'- {k}: {"PASS" if v else "FAIL"}')
    for n in g.notes: print(f'  - {n}')
    return 0 if all(g.ok.values()) else 1


def gate0(g, out, ref):
    """experiments/GATE-0-determinism, as experiments/AUDIT-FIXES/gate.py does it on both default profiles, with all three steps in Rust"""
    name = 'Gate 0: rows equal over 1 and 8 workers, two hash seeds, reversed order, a cut in the middle, and main'
    parts = {'cut': ('g0_ss_cut_first', 'g0_ss_cut_second')}
    for n in ('w8_h0', 'w1_h0', 'w8_h1', 'w1_h1', 'rev', 'cut'):
        ds = parts.get(n, (f'g0_ss_{n}',)); g.same(name, ref, G0.bench_rows(*(out / d for d in ds)), f'g0_ss_{n} against main')
    base = G0.life_rows(out / 'g0_life_M_w8_h0.jsonl')
    g.add(name, not any('error' in r for r in base.values()), 'error rows in g0_life_M_w8_h0')
    for n in ('w8_h0', 'w1_h0', 'w8_h1', 'w1_h1', 'cut'): g.same(name, base, G0.life_rows(out / f'g0_life_{n}.jsonl'), f'g0_life_{n} against main')
    g.add('no unexplained fallback to Python', True); hashes = collections.defaultdict(set)
    for n in ('w8_h0', 'w1_h0', 'w8_h1', 'w1_h1', 'rev', 'cut_first', 'cut_second', 'cut', 'M_w8_h0'):
        for k in ('ss', 'life'):
            p = out / f'g0_ss_{n}' / 'config.json' if k == 'ss' else out / f'g0_life_{n}.config.json'
            if not p.exists(): continue                    # not every name exists in both; missing rows are found above
            c = cfg(p); ran(g, p.parent.name if k == 'ss' else p.stem, c, 'M' if n == 'M_w8_h0' else 'N')
            w = c.get('applied') or []; w = w.get('workers') or [] if isinstance(w, dict) else w
            if k == 'life': g.add(name, not c.get('errors') and len(G0.life_rows(out / f'g0_life_{n}.jsonl')) == c.get('expected_rows'), f'g0_life_{n}: rows missing or a process failed')
            if n[-3:] in ('_h0', '_h1'): hashes[k, n[-1]] |= {x.get('str_hash') for x in w if x}
            for x in w:
                for m, why in ((x or {}).get('fallbacks') or {}).items():
                    for r, count in why.items(): g.add('no unexplained fallback to Python', not count or r in G0.EXPLAINED, f'{p.parent.name if k == "ss" else p.stem}: {m}: {r} x{count}')
    for k in ('ss', 'life'):
        x, y = hashes[k, '0'], hashes[k, '1']
        g.add(name, len(x) == len(y) == 1 and x != y and None not in x | y, f'{k}: the two hash seeds did not take effect')


def timing(walls):
    """walls: {(profile, arm): [run 1, 2, 3]} -> per profile: saving of N against main, spread, the bound for 'slower'"""
    med = {k: statistics.median(v) for k, v in walls.items()}; out = {}
    for p in sorted({p for p, _ in walls}):
        spread = max((max(walls[p, a]) - min(walls[p, a])) / med[p, a] for a in 'MN')
        less = 1 - med[p, 'N'] / med[p, 'M']
        out[p] = {'main': med[p, 'M'], 'new': med[p, 'N'], 'less': less, 'spread': spread, 'bound': max(SLOWER, spread), 'not_slower': -less <= max(SLOWER, spread),
                  'enough': None if p not in NEED else less >= NEED[p] and less > spread}
    return out


def final(out, smoke):
    p, g = print, Gates(); orders = (out / 'orders.txt').read_text(encoding='utf-8').split(); sessions = 1 if smoke else 4
    ids = {json.loads(l)['id'] for l in open(out / 'tasks' / 'all.jsonl', encoding='utf-8') if l.strip()}
    g.add('single shot: a row for every task, no error', smoke or len(ids) == 724, f'{len(ids)} tasks')
    ref = ss_rows(g, out, [f'{a}_{i}' for i in RUNS for a in ARMS] + ['P', 'C1', 'C2'], ids)
    for a in ARMS:
        for i in RUNS: ran(g, f'ss_{a}_{i}', cfg(out / f'ss_{a}_{i}' / 'config.json'), a)
    for a in ('P', 'C1', 'C2'): ran(g, f'ss_{a}', cfg(out / f'ss_{a}' / 'config.json'), a)
    L, name = {}, 'lifelong: every row of every run equals main, all fields but the clock'; checks = collections.defaultdict(list)
    for a in ('C1', 'C2'): checks[a].append(cfg(out / f'ss_{a}' / 'config.json'))
    for prof in PROFILES:
        for o in orders:
            base = L[prof, o, 'M', 1] = load(life_file(out, 'M', 1, prof, o))
            g.add(name, sum(r['kind'] == 'session' for r in base) == sessions, f'main, {prof} {o}: not {sessions} complete sessions')
            runs = [(a, i) for a in 'MN' for i in RUNS if (a, i) != ('M', 1)] + ([(a, 1) for a in ('P', 'C1', 'C2')] if o == orders[0] else [])
            for a, i in runs:
                rows = L[prof, o, a, i] = load(life_file(out, a, i, prof, o))
                g.same(name, dict(enumerate(map(plain, base))), dict(enumerate(map(plain, rows))), f'{prof} {o}, {a} run {i}')
            for a, i in [('M', 1), *runs]:
                c = next(iter(sorted(life_file(out, a, i, prof, o).parent.glob('*config*.json'))), None); c = cfg(c) if c else {}
                ran(g, f'life {prof} {o} {a} {i}', c, a)
                if a in checks: checks[a].append(c)
    bad = [x for f in sorted(out.glob('check_*.log')) for x in f.read_text(encoding='utf-8').splitlines() if not x.startswith('counts ')]
    n = compared(checks['C1']); n.update(compared(checks['C2']))
    g.add('check runs: every compared call gives the same value or error and the same charges', not bad and n['different'] == 0, f'{len(bad)} lines, first {bad[0][:400] if bad else "-"}')
    least = {'dump': 1e5, 'props': 1e3, 'calls': 1e6, 'execute': 1e5, 'fits': 1e3, 'first_fit': 100}
    g.add('check runs: enough calls of every kind compared', all(n[k] >= (1 if smoke else v) for k, v in least.items() if not (smoke and k in ('props', 'first_fit'))), str(dict(n)))
    gate0(g, out, ref)
    U = {a: cfg(out / f'suite_{a}.json') for a in 'MN'}
    fresh = {m: x for m, r in U['N'].items() for x in [sorted(set(r['bad']) - set(U['M'].get(m, {'bad': []})['bad']))] if x}
    g.add('no unit test fails that passes on main', U['M'] and set(U['M']) <= set(U['N']) and not fresh, f'{fresh}, modules missing {sorted(set(U["M"]) - set(U["N"]))}')
    good = all(g.ok.values())

    tot = lambda rows: collections.Counter(state(r) for r in rows)
    p('# NATIVE-CORE gate: 2a + 2b + 2c together (rule: GATE.md)\n')
    walls = {('ss', a): [sum(r['wall_s'] for r in raw(out / f'ss_{a}_{i}')) for i in RUNS] for a in ARMS}
    walls.update({(prof, a): [sum(life_wall(L[prof, o, a, i]) for o in orders) for i in RUNS] for prof in PROFILES for a in 'MN'})
    T = timing(walls) if all(x > 0 for v in walls.values() for x in v) else {}
    if not good: v = 'NO VERDICT (an identity gate failed)'
    elif smoke: v = 'smoke: gates pass, no verdict'
    elif T['ss']['enough'] and T['def']['enough'] and all(t['not_slower'] for t in T.values()): v = 'TURN ON (2a, 2b and 2c together)'
    else: v = 'KEEP OFF (identical, but too little wall time saved): the three switches go to python before the merge'
    p(f'**VERDICT: {v}**\n')
    for k, x in g.ok.items(): p(f'- {k}: {"PASS" if x else "FAIL"}')
    for x in g.notes[:40]: p(f'  - {x}')
    p('\n## Wall time (sum over solves, for lifelong also consolidation; medians of three runs)\n')
    p('| profile | main | all three in Rust | less | needed | spread | not slower |\n|---|---|---|---|---|---|---|')
    title = {'ss': 'single shot', **PROFILES}
    for k in ('ss', *PROFILES):
        if k in T: t = T[k]; p(f'| {title[k]} | {t["main"]:.1f} s | {t["new"]:.1f} s | **{100 * t["less"]:.1f} %** | {f"{100 * NEED[k]:.0f} %" if k in NEED else "-"} | {100 * t["spread"]:.1f} % | {"yes" if t["not_slower"] else "NO"} |')
    p('\n| all runs | ' + ' | '.join(f'run {i}' for i in RUNS) + ' |\n|---|---|---|---|')
    for (k, a), w in walls.items(): p(f'| {title[k]}, {NAME[a]} | ' + ' | '.join(f'{x:.1f}' for x in w) + ' |')
    if T:
        m = [statistics.median(walls['ss', a]) for a in ARMS]
        p('\nEach step in single shot (information only): ' + '; '.join(f'{NAME[b]}: {100 * (1 - y / x):.1f} % less than {NAME[a]}' for a, b, x, y in zip(ARMS, ARMS[1:], m, m[1:])) + '.')
    p('\n## Score, for the record (equal in every arm if the gates pass)\n')
    c = {s: tot(r for i, r in ref.items() if kind(i) == s) for s in SETS}
    p('- 724 tasks, work 10 s, main: ' + ', '.join(f'{s} {c[s]["right"]} right / {c[s]["wrong"]} wrong' for s in SETS) + f'; total {sum(x["right"] for x in c.values())} / {sum(x["wrong"] for x in c.values())}')
    p(f'- calls compared by the check runs (ONE REI\'s runner keeps no counts, only differences): {dict(n)}')
    p(f'- unit tests: main {sum(r["ran"] for r in U["M"].values())} run, {sum(bool(r["bad"]) for r in U["M"].values())} modules with failures; new {sum(r["ran"] for r in U["N"].values())} run, {sorted(m for m, r in U["N"].items() if r["bad"])} with failures')
    (out / 'verdict.json').write_text(json.dumps({'verdict': v, 'gates': g.ok, 'notes': g.notes, 'timing': T, 'walls': {f'{k}/{a}': w for (k, a), w in walls.items()}, 'compared': n,
                                                  'score': {s: dict(x) for s, x in c.items()}}, indent=1), encoding='utf-8')
    return 0 if good else 1


def wall(out, smoke):
    """right and wrong at real seconds; results depend on the clock, so runs of one arm differ too"""
    p, runs = print, {'M': (1, 2), 'N': (1,), 'W': (1, 2)}; secs = 1 if smoke else 10
    title = {'M': 'main', 'N': 'new, Python pools under real time', 'W': 'new, Rust pools under real time'}
    R = {(a, i): {r['id']: r for r in raw(out / f'wall_{a}_{i}')} for a, n in runs.items() for i in n}
    p(f'# {secs} real seconds per task, one worker per physical core (descriptive, no verdict)\n')
    p('| arm, run | ' + ' | '.join(SETS) + ' | total right / wrong | wall s | solves over the time by 5 % | longest |\n|---|---|---|---|---|---|---|---|')
    for (a, i), rows in R.items():
        c = {s: collections.Counter(state(r) for k, r in rows.items() if kind(k) == s) for s in SETS}; w = [r.get('wall_s') or 0 for r in rows.values()]
        p(f'| {title[a]}, {i} | ' + ' | '.join(f'{c[s]["right"]} / {c[s]["wrong"]}' for s in SETS) + f' | **{sum(x["right"] for x in c.values())} / {sum(x["wrong"] for x in c.values())}** | {sum(w):.0f} | {sum(x > secs * 1.05 for x in w)} | {max(w, default=0):.1f} s |')
    p('\nRows with an error: ' + ', '.join(f'{a}{i}: {sum("error" in r for r in x.values())}' for (a, i), x in R.items()))
    p('\n| answered by | ' + ' | '.join(f'{title[a]}, {i}' for a, i in R) + ' |\n|---|' + '---|' * len(R))
    via = {k: collections.Counter(r.get('via') for r in x.values() if r.get('fit')) for k, x in R.items()}
    for v in sorted({v for c in via.values() for v in c}, key=str): p(f'| {v} | ' + ' | '.join(str(c[v]) for c in via.values()) + ' |')
    ok = {k: {i for i, r in x.items() if state(r) == 'right'} for k, x in R.items()}; bad = {k: {i for i, r in x.items() if state(r) == 'wrong'} for k, x in R.items()}
    for what, s in (('right', ok), ('wrong', bad)):
        m, n = (s['M', 1], s['M', 2]), (s['W', 1], s['W', 2])
        p(f'\n- {what} in both runs of new with Rust pools, in neither of main: {sorted((n[0] & n[1]) - (m[0] | m[1]))}\n- {what} in both runs of main, in neither of new with Rust pools: {sorted((m[0] & m[1]) - (n[0] | n[1]))}\n- two runs of main differ in {len(m[0] ^ m[1])} tasks, two of new in {len(n[0] ^ n[1])}')
    t = 'S0B:S0-B-C-06'
    p(f'\nThe case of job nc21, {t}: ' + ', '.join(f'{title[a]} {i}: {state(x[t])}, {x[t].get("wall_s")} s' if t in x else f'{title[a]} {i}: no row' for (a, i), x in R.items()))
    p('\nCOMPOSE-1 and NEURO-C2 alone, made-up tasks (`stage_times.py`):\n')
    for f in sorted(out.glob('stage_times_*.jsonl')):
        for r in load(f): p(f'- {r["stage"]} {r["task"]}, {"Rust" if r["pools"].startswith("Native") else "Python"} pools: {r["total"]} of {r["budget"]:.0f} s, {"solved" if r["solved"] else "not solved"}, {r["programs"]} programs{", LATE" if r["late"] else ""}')
    return 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    cmd, d, smoke = sys.argv[1], Path(sys.argv[2]), '--smoke' in sys.argv
    if cmd == 'tree':
        h = tree(d); print(h); sys.exit(len(sys.argv) > 3 and sys.argv[3] != h)
    sys.exit({'early': lambda: early(d), 'final': lambda: final(d, smoke), 'wall': lambda: wall(d, smoke)}[cmd]())
