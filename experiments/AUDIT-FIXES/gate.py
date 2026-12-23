"""Gate 0 on the defaults of record (audit O9) and the exam-independence scoreboard (audit D6). RULE.md has the rule.

    python gate.py tasks OUT_DIR --io IO --dev83 FILE --sm DIR [--limit N]     the single-shot task files (all, reversed, first, second)
    python gate.py life OUT.jsonl --io IO --streams N --sessions N --secs S --workers W [--cut] [--limit N]
    python gate.py verdict DIR                                                verdict.md; exit 1 on any defect

Never run these with python -I: it ignores PYTHONHASHSEED (each run then has a random seed, which is not the test).

life: REI's lifelong default (Rei(mode='lifelong') with contexts, as deployed), persistent, seq-8192. One stream = sessions of
development tasks: exams on returning contexts, learning L0-L2 with a consolidation after each level, exams on L3 and controls;
one exam() per task, work budget. Streams are dealt to W processes, each running its streams one after another, so W changes
what ran earlier in a process. --cut commits in the middle of every stream and continues it in a NEW process.
"""
import argparse
import glob
import hashlib
import json
import multiprocessing as mp
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
MACHINE = ('arm', 'src', 'level', 'worker', 'wall_s', 'cpu_s', 'rss_peak_mb')    # labels of the input or run, and the machine's readings
OUTCOME = ('found', 'fit', 'hidden_kernel', 'via', 'program')
BOARD = ('dev592', 'dev83', 'sm55')
# Fallbacks that follow from a task's data and are by design; any other reason means that native code did not run where it should.
EXPLAINED = ('witness without DSL programs', 'more than 63 distinct inputs', 'output not serializable')
ORDERS = ('XYZW', 'ZWXY', 'YZWX', 'WXYZ', 'WZYX', 'YXWZ', 'ZYXW', 'XWZY')   # as LIB-1's lifelong confirmation
PATTERN = ('XA', 'YA', 'ZA', 'XB', 'WA', 'YB', 'ZB', 'WB')                    # CTX-1b's session pattern
ARM = 'NEW+ALL+M2r+W2'                                                        # = Rei(mode='single-shot')


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


# ---- single-shot task files ------------------------------------------------------------------------------------------
def cmd_tasks(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); tasks = []
    def io(pattern):                                                          # task ids as bench_mode --io-dir makes them
        return [dict(t, id=f"{Path(f).name[:-len('-io.json')]}:{t['id']}", hidden=t.get('hidden', []))
                for f in sorted(glob.glob(pattern)) for t in json.load(open(f, encoding='utf-8'))['tasks']]
    tasks += io(str(Path(a.io) / 'S[0-3][AB]-io.json'))
    tasks += [json.loads(l) for l in open(a.dev83, encoding='utf-8') if l.strip()]
    tasks += io(str(Path(a.sm) / 'SM0-*-io.json'))
    if a.limit: tasks = tasks[::max(1, len(tasks) // a.limit)][:a.limit]
    assert tasks and len({t['id'] for t in tasks}) == len(tasks), 'no tasks, or task ids repeat'
    mid = len(tasks) // 2
    for name, ts in (('all', tasks), ('reversed', tasks[::-1]), ('first', tasks[:mid]), ('second', tasks[mid:])):
        (out / f'{name}.jsonl').write_text(''.join(json.dumps(t) + '\n' for t in ts), encoding='utf-8')
    print(f'gate tasks: {len(tasks)}')


# ---- lifelong --------------------------------------------------------------------------------------------------------
def steps(io, order, sessions, limit):
    """the stream as a flat list, so that a cut can fall anywhere"""
    out, seen = [], set()
    for p in PATTERN[:sessions]:
        ident = f"S{'XYZW'.index(order['XYZW'.index(p[0])])}"
        name = ident + p[1]
        ts = json.load(open(Path(io) / f'{name}-io.json', encoding='utf-8'))['tasks']
        pick = lambda *levels: [t for t in ts if t['level'] in levels][:limit or None]
        out.append(('session', name, ident))
        if ident in seen: out += [('cold', name, t) for t in pick(1, 2, 3)]
        for level in (0, 1, 2):
            out += [('learn', name, t) for t in pick(level)] + [('consolidate', name, level)]
        out += [('eval', name, t) for t in pick(3, 'control')]
        seen.add(ident)
    return out


def segment(path, order, todo, first, secs, resumed):
    """steps first.. of a stream in this process, from a new or a saved REI; commits at the end"""
    from rei import context as CX, work as W
    from rei.solver import Rei, language
    if resumed:
        rei = Rei(persistent=True, lineage=path, mode='lifelong')
    else:
        from rei.life import start
        start(path)
        rei = CX.configure(Rei(persistent=True, lineage=path, mode='lifelong'), vocab='local', scope='all')
    rows = []
    for i, (kind, name, x) in enumerate(todo, first):
        m = W.Meter(); row = {'stream': order, 'step': i, 'kind': kind, 'session': name}
        try:
            with language(), W.work_mode(m):
                if kind == 'session':
                    CX.set_session(rei, name, x); continue
                if kind == 'consolidate':
                    row['learned'] = h(rei.consolidate())
                else:
                    row['task'] = x['id']
                    if kind == 'learn':
                        r = rei.solve(x, secs)
                    else:
                        with rei.exam(): r = rei.solve(x, secs)
                    p = r.get('program'); s = m.solves[-1] if m.solves else {}
                    row.update({k: s.get(k) for k in ('units', 'allowance_units', 'exhausted')}, via=r.get('via'), program=p, fit=p is not None,
                               hidden=bool(p is not None and r['ok'](x['hidden'])))
                    if kind == 'learn' and p is not None: rei.learn(x, p, r['via'], f"{name}:{x['id']}")
        except Exception:  # noqa: BLE001
            row['error'] = traceback.format_exc()[-1500:]
        row['total_units'] = m.units(); row['counters'] = {k: m.c[k] for k in W.COUNTERS}
        row['library'] = h(rei.library); row['libbound'] = h((rei.ctx or {}).get('libbound'))
        rows.append(row)
    rei.commit('gate', {'steps': first + len(todo)})
    return rows


def life_job(a):
    """one process: its (stream, part) items one after another"""
    items, io, sessions, limit, secs, base = a
    try:
        from rei.solver import warm_process
        warm_process(1.0); rows = []
        for order, part in items:
            todo = steps(io, order, sessions, limit); mid = len(todo) // 2
            first, last = {'whole': (0, None), 'first': (0, mid), 'second': (mid, None)}[part]
            rows += segment(Path(base) / order, order, todo[first:last], first, secs, part == 'second')
        from rei import runinfo
        return {'rows': rows, 'applied': runinfo.applied(), 'pid': os.getpid()}
    except BaseException:  # noqa: BLE001
        return {'rows': [], 'error': traceback.format_exc()}


def cmd_life(a):
    from rei import runinfo
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists(): sys.exit(f'{out} exists: a run never overwrites one')
    orders, t0 = ORDERS[:a.streams], time.time(); res = []
    with tempfile.TemporaryDirectory() as base:
        for part in (('first', 'second') if a.cut else ('whole',)):           # 'second' starts when every 'first' has exited
            deal = [[(o, part) for o in orders[w::a.workers]] for w in range(a.workers)]
            jobs = [(d, a.io, a.sessions, a.limit, a.secs, base) for d in deal if d]
            with mp.get_context('spawn').Pool(len(jobs), maxtasksperchild=1) as pool:
                res += pool.map(life_job, jobs, chunksize=1)
    rows = sorted((r for x in res for r in x['rows']), key=lambda r: (r['stream'], r['step']))
    out.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    expected = sum(k != 'session' for o in orders for k, *_ in steps(a.io, o, a.sessions, a.limit))
    meta = {'run': runinfo.static(), 'args': vars(a), 'expected_rows': expected, 'applied': [x.get('applied') for x in res],
            'processes': len({x.get('pid') for x in res}), 'errors': [x['error'] for x in res if 'error' in x], 'wall_s': round(time.time() - t0)}
    out.with_suffix('.config.json').write_text(json.dumps(meta, indent=1, default=str), encoding='utf-8')
    print(f'{out.name}: {len(rows)}/{expected} rows, {len(meta["errors"])} process errors, {meta["wall_s"]} s')


# ---- verdict ---------------------------------------------------------------------------------------------------------
def bench_rows(*dirs):
    out = {}
    for d in dirs:
        for f in sorted(glob.glob(str(Path(d) / 'rows-w*.jsonl'))):
            for l in open(f, encoding='utf-8'):
                if l.strip():
                    r = json.loads(l); assert r['id'] not in out, f'{d}: {r["id"]} twice'
                    out[r['id']] = {k: v for k, v in r.items() if k not in MACHINE}
    return out


def life_rows(f):
    return {f'{r["stream"]}#{r["step"]}': r for r in map(json.loads, open(f, encoding='utf-8'))} if Path(f).exists() else {}


def differences(a, b):
    out = [(k, 'missing', k in a, k in b) for k in sorted(set(a) ^ set(b))]
    for k in sorted(set(a) & set(b)):
        out += [(k, f, a[k].get(f), b[k].get(f)) for f in sorted(set(a[k]) | set(b[k])) if a[k].get(f) != b[k].get(f)]
    return out


def score(rows):
    good = {k for k, r in rows.items() if r.get('fit') and r.get('hidden_kernel')}
    wrong = {k for k, r in rows.items() if r.get('fit') and r.get('hidden_kernel') is False}
    return good, wrong


def cmd_verdict(a):
    falls, commits = {}, set()
    d = Path(a.out); bad, md = [], ['# Audit fixes: Gate 0 on the defaults, and the scoreboard before and after\n']
    cfg = lambda p: json.loads(Path(p).read_text(encoding='utf-8')) if Path(p).exists() else {}

    def build(name, c, seed, need=1):
        """the run really was what its name says: native3, built from this tree, no worker without the seed"""
        w = [x for x in (c.get('applied', {}).get('workers') if isinstance(c.get('applied'), dict) else c.get('applied')) or []]
        if len(w) < need or not all(x and x['backend'] == 'native3' for x in w): bad.append(f'{name}: backend not native3 in every worker ({len(w)} recorded)')
        if not c.get('run', {}).get('native', {}).get('matches_tree'): bad.append(f'{name}: native build not from this tree')
        if any(x and x['native_missing'] for x in w): bad.append(f'{name}: native missing')
        for x in w:
            for module, reasons in ((x or {}).get('fallbacks') or {}).items():
                for reason, n in reasons.items():
                    falls[(module, reason)] = falls.get((module, reason), 0) + n
                    if n and reason not in EXPLAINED: bad.append(f'{name}: {n} unexplained fallbacks in {module}: {reason}')
        commits.add(json.dumps(c.get('run', {}).get('code', {}).get('commit')))
        return {x['str_hash'] for x in w if x and 'str_hash' in x} if seed is not None else None

    def table(title, ref, others, load):
        md.extend([f'\n## {title}\n', '| run | rows | differing rows | of them dev592 | fields |', '|---|---|---|---|---|'])
        base = load(ref); md.append(f'| {ref} (reference) | {len(base)} | | | |')
        if not base: bad.append(f'{title}: {ref} has no rows')
        err = [k for k, r in base.items() if 'error' in r]
        if err: bad.append(f'{title}: {len(err)} error rows in {ref}, first {err[0]}: {str(base[err[0]]["error"])[-200:]}')
        for o in others:
            rows = load(o); diff = differences(base, rows); ids = sorted({x[0] for x in diff})
            md.append(f'| {o} | {len(rows)} | {len(ids)} | {sum(x[:1] == "S" and x[2:4] in ("A:", "B:") for x in ids)} | {", ".join(sorted({x[1] for x in diff}))} |')
            if diff:
                bad.append(f'{title}: {o} differs from {ref} in {len(ids)} rows')
                (d / f'differ_{o}.json').write_text(json.dumps(diff, indent=1, default=str), encoding='utf-8')
                md.extend(f'  - `{x[0]}` {x[1]}: {str(x[2])[:90]} | {str(x[3])[:90]}' for x in diff[:6])

    # single shot: independence (audit D6) and Gate 0
    parts = {'ss_cut': ('ss_cut_first', 'ss_cut_second'), 'board_after': [f'board_after_{x}' for x in BOARD]}
    def ss(n):
        out = bench_rows(*(d / x for x in parts.get(n, (n,))))
        return {k: v for k, v in out.items() if k in ids} if n == 'board_after' else out          # the smoke gate has fewer tasks
    ids = {json.loads(l)['id'] for l in open(d / 'tasks' / 'all.jsonl', encoding='utf-8') if l.strip()}
    table("Independence and Gate 0: single-shot default (Rei(mode='single-shot'), seq-8192), dev592 + dev83 + SM55", 'ss_w8_h0',
          ['ss_w4_h0', 'ss_rev_h0', 'ss_w1_h0', 'ss_w8_h1', 'ss_w1_h1', 'ss_cut'] + ([] if a.smoke else ['board_after']), ss)
    if len(ss('ss_w8_h0')) != len(ids): bad.append(f'single shot: {len(ss("ss_w8_h0"))} rows for {len(ids)} tasks')
    # Gate 0, lifelong
    table('Gate 0: lifelong default (contexts, LIB-BOUND, TEACH, learning; seq-8192)', 'life_w8_h0', ['life_w1_h0', 'life_w8_h1', 'life_w1_h1', 'life_cut'],
          lambda n: life_rows(d / f'{n}.jsonl'))
    hashes = {}
    for n, s in (('w8_h0', 0), ('w1_h0', 0), ('w8_h1', 1), ('w1_h1', 1)):
        for kind in ('ss', 'life'):
            p = d / f'ss_{n}' / 'config.json' if kind == 'ss' else d / f'life_{n}.config.json'
            hashes.setdefault((kind, s), set()).update(build(f'{kind}_{n}', cfg(p), s) or {None})
    for n in ('ss_w4_h0', 'ss_rev_h0', 'ss_cut_first', 'ss_cut_second'): build(n, cfg(d / n / 'config.json'), None)
    build('life_cut', cfg(d / 'life_cut.config.json'), None)
    for kind in ('ss', 'life'):
        x, y = hashes[(kind, 0)], hashes[(kind, 1)]
        if len(x) != 1 or len(y) != 1 or x == y or None in x | y: bad.append(f'{kind}: the two hash seeds did not take effect ({x}, {y})')
    for n in ('w8_h0', 'w1_h0', 'w8_h1', 'w1_h1', 'cut'):
        c = cfg(d / f'life_{n}.config.json')
        if c.get('errors'): bad.append(f'life_{n}: process error: {c["errors"][0][-300:]}')
        if len(life_rows(d / f'life_{n}.jsonl')) != c.get('expected_rows'): bad.append(f'life_{n}: rows missing')
    # control: the same comparison on the code before the fix must fail, else this gate cannot see the defect
    diff = differences(bench_rows(d / 'before_w8'), bench_rows(d / 'before_w1')); moved = {x[0] for x in diff}
    units = {x[0] for x in diff if x[1] in ('units', 'found', 'program', 'fit', 'hidden_kernel', 'via')}
    md.append(f'\n**Control, before the fix (af68c25), 8 workers against 1:** {len(moved)} rows differ, {len(units)} of them in units or outcome.')
    if not moved: (md if a.smoke else bad).append('control: the code before the fix shows no difference: the gate would not have caught D6')
    # scoreboard
    md.extend(['\n## Scoreboard, work 10 s, 8 workers: main af68c25 and this commit (information, not a gate)\n',
               '| set | tasks | before: valid / wrong | after: valid / wrong | gained | lost | other outcome changes | rows with other units |',
               '|---|---|---|---|---|---|---|---|'])
    tot, changed = [0] * 4, []
    for s in BOARD:
        b, n = bench_rows(d / f'board_before_{s}'), bench_rows(d / f'board_after_{s}')
        if not b or set(b) != set(n): bad.append(f'scoreboard {s}: {len(b)} rows before, {len(n)} after')
        (bg, bw), (ng, nw) = score(b), score(n); build(f'board_after_{s}', cfg(d / f'board_after_{s}' / 'config.json'), None)
        diff = [k for k in sorted(set(b) & set(n)) if any(b[k].get(f) != n[k].get(f) for f in OUTCOME)]
        rest = [k for k in diff if k not in (ng ^ bg)]
        units = sum(b[k].get('units') != n[k].get('units') for k in set(b) & set(n))
        md.append(f'| {s} | {len(n)} | {len(bg)} / {len(bw)} | {len(ng)} / {len(nw)} | {len(ng - bg)} | {len(bg - ng)} | {len(rest)} | {units} |')
        state = lambda k, good, wrong: 'valid' if k in good else 'wrong' if k in wrong else 'fit, hidden unjudged' if k in fits else 'unsolved'
        for k in diff:
            fits = {x for x, v in b.items() if v.get('fit')}; was = state(k, bg, bw)
            fits = {x for x, v in n.items() if v.get('fit')}; now = state(k, ng, nw)
            changed.append({'set': s, 'task': k, 'before': was, 'after': now, 'fields': [f for f in OUTCOME if b[k].get(f) != n[k].get(f)],
                            'via': [b[k].get('via'), n[k].get('via')], 'bonus before': (b[k].get('meta1_bank') or {}).get('bonus')})
        e = [k for k, v in list(b.items()) + list(n.items()) if 'error' in v]
        if e: bad.append(f'scoreboard {s}: {len(e)} error rows, first {e[0]}')
        for i, v in enumerate((bg, bw, ng, nw)): tot[i] += len(v)
    md.append(f'| all | | {tot[0]} / {tot[1]} | {tot[2]} / {tot[3]} | | | | |')
    (d / 'changed_tasks.json').write_text(json.dumps(changed, indent=1), encoding='utf-8')
    md.extend([f'\n### Tasks with another outcome ({len(changed)}; also changed_tasks.json)\n', '| set | task | before | after | fields | bonus before |', '|---|---|---|---|---|---|'])
    md.extend(f'| {x["set"]} | {x["task"]} | {x["before"]} | {x["after"]} | {", ".join(x["fields"])} | {x["bonus before"]} |' for x in changed)
    md.append('\n## Provenance (new commit)\n')
    md.append(f'- commit recorded: {", ".join(sorted(commits))}; native build from this tree and native3 in every worker: '
              + ('NO' if any('native' in x for x in bad) else 'yes'))
    md.append('- fallbacks: ' + ('; '.join(f'{m}: {why} x{n}' + ('' if why in EXPLAINED else ' **UNEXPLAINED**') for (m, why), n in sorted(falls.items())) or 'none'))
    if len(commits) != 1 or 'null' in commits: bad.append(f'commit missing or not the same in every run: {sorted(commits)}')
    md[1:1] = ['**GATE 0: ' + ('PASSED**' if not bad else 'FAILED**') + '\n', *(f'- DEFECT {x}' for x in bad)]
    (d / 'verdict.md').write_text('\n'.join(md) + '\n', encoding='utf-8'); print('\n'.join(md))
    return 1 if bad else 0


def main():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('tasks'); p.add_argument('out'); p.add_argument('--io', required=True); p.add_argument('--dev83', required=True)
    p.add_argument('--sm', required=True); p.add_argument('--limit', type=int, default=0)
    p = sub.add_parser('life'); p.add_argument('out'); p.add_argument('--io', required=True); p.add_argument('--streams', type=int, default=8)
    p.add_argument('--sessions', type=int, default=2); p.add_argument('--secs', type=float, default=10.0); p.add_argument('--workers', type=int, default=8)
    p.add_argument('--cut', action='store_true'); p.add_argument('--limit', type=int, default=0)
    p = sub.add_parser('verdict'); p.add_argument('out'); p.add_argument('--smoke', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'life' and sys.flags.ignore_environment: sys.exit('run without -I / -E: they ignore PYTHONHASHSEED')
    return {'tasks': cmd_tasks, 'life': cmd_life, 'verdict': cmd_verdict}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
