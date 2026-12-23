"""NATIVE-CORE's follow-up gate (rule: FOLLOWUP.md).

    python followup.py ref REF                      exit 1 unless REF holds job ng1's rows of main and its unit suite of main
    python followup.py gate OUT REF [--smoke]       prints followup.md, writes followup.json; exit 1 if a gate fails
    python followup.py deadline OUT [--smoke]       prints deadline.md: solves past the limit with Rust pools under real time; exit 1 if there is one"""
import collections
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gate_verdict import G0, SETS, Gates, cfg, kind, raw, state  # noqa: E402

ROWS = 'f311d44aa425d349237250c987fd811302020d133863aec072ffc078f2846c85'                                            # ss_M_1: main 16724b6, 724 tasks, work 10 s
SUITE = '3c6ed1bce097e76db36cedbfc8ad6343c9c8c27061e568e27a8058c4426487cd'                                          # suite_M.json: main's modules and the failures known there
SINGLE = {'all': ('ss_w8_h0',), 'reversed order, second hash seed': ('ss_rev_h1',), 'one worker, second hash seed, first half': ('ss_w1_h1_first',), 'two workers, second half': ('ss_w2_h0_second',)}
LIFE = ('life_w4_h0', 'life_w1_h1', 'life_cut')
MUST = ('test_bench', 'test_stage_pools', 'test_native_text', 'test_native_meter', 'test_native_run', 'test_native_nc2', 'test_neuro_c2', 'test_lifelong_one')
LATE = 1.05


def digest(rows): return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def reference(ref):
    rows, suite = G0.bench_rows(ref / 'ss_M_1'), cfg(ref / 'suite_M.json')
    return rows, suite, (digest(rows), digest({m: r['bad'] for m, r in suite.items()}))


def ran(g, name, c, mode='native'):
    """built from this tree, native3 in every worker, the three steps in `mode`, no fallback without a known reason"""
    label = 'every run used this tree\'s native build and its switches'
    run = c.get('run', {}); w = c.get('applied') or []; w = w.get('workers') or [] if isinstance(w, dict) else w
    g.add(label, run.get('native', {}).get('matches_tree') is True, f'{name}: native build not from this tree')
    g.add(label, sorted(k for k in run.get('environment', {}) if k.startswith('REI_')) == ([] if mode == 'native' else ['REI_METER', 'REI_RUN', 'REI_TEXT']), f'{name}: {run.get("environment")}')
    if name.startswith('one'): return set()                # that runner does not record its workers
    g.add(label, w and all(x and x['backend'] == 'native3' and not x['native_missing'] for x in w), f'{name}: not native3 in every worker')
    for x in w:
        core = (x or {}).get('core') or {}
        g.add(label, all(core.get(k, {}).get('mode') == mode and core[k]['installed'] for k in ('native_text', 'native_meter', 'native_run')), f'{name}: {core}')
        for m, why in ((x or {}).get('fallbacks') or {}).items():
            for r, n in why.items(): g.add('no unexplained fallback to Python', not n or r in G0.EXPLAINED, f'{name}: {m}: {r} x{n}')
    return {x.get('str_hash') for x in w if x}


def gate(out, ref, smoke):
    p, g = print, Gates(); main, known, _ = reference(ref); hashes = {}
    ids = {n: {json.loads(l)['id'] for l in open(out / 'tasks' / f'{n}.jsonl', encoding='utf-8') if l.strip()} for n in ('all', 'first', 'second')}
    g.add('single shot: 724 tasks', len(ids['all']) == (len(ids['all'] & set(main)) if smoke else 724), f'{len(ids["all"])} tasks')
    for what, (d,) in SINGLE.items():
        want = {i: main[i] for i in ids[d.rsplit('_', 1)[1] if d.rsplit('_', 1)[1] in ids else 'all']}
        g.same('single shot and Gate 0: every row equals main\'s of job ng1, all fields but the clock', want, G0.bench_rows(out / d), what); hashes[d] = ran(g, d, cfg(out / d / 'config.json'))
    base = G0.life_rows(out / f'{LIFE[0]}.jsonl'); name = 'Gate 0, lifelong with contexts: rows equal over workers, hash seeds and a cut'
    for d in LIFE:
        c = cfg(out / f'{d}.config.json'); rows = G0.life_rows(out / f'{d}.jsonl'); hashes[d] = ran(g, d, c); g.same(name, base, rows, d)
        g.add(name, not c.get('errors') and len(rows) == c.get('expected_rows') and not any('error' in r for r in rows.values()), f'{d}: rows missing, a process failed or error rows')
    for a, b in (('ss_w8_h0', 'ss_rev_h1'), ('life_w4_h0', 'life_w1_h1')):
        g.add('the two hash seeds took effect', len(hashes[a]) == len(hashes[b]) == 1 and hashes[a] != hashes[b] and None not in hashes[a] | hashes[b], f'{a}, {b}')
    ran(g, 'one_python', cfg(out / 'one_python' / 'config.json'), 'python'); f = out / 'one_identity.json'; t = f.read_text(encoding='utf-8') if f.exists() else ''; one = json.loads(t[t.index('{'):]) if '{' in t else {}
    g.add('lifelong default (ONE REI): Rust by default equals the three switches on python', one.get('identical') is True and one.get('rows', 0) > 0, str(one))
    U = cfg(out / 'suite.json'); bad = {m: x for m, r in U.items() for x in [sorted(set(r['bad']) - set(known.get(m, {'bad': []})['bad']))] if x}
    g.add('unit suites: no test fails but those that failed on main in job ng1', U and not bad, str(bad))
    if not smoke:
        g.add('unit suites: every module of main ran', set(known) <= set(U), f'missing {sorted(set(known) - set(U))}')
        g.add('unit suites: the modules of the change pass completely', all(U.get(f'tests/{m}.py', {}).get('ran') and not U[f'tests/{m}.py']['bad'] for m in MUST), str({m: U.get(f'tests/{m}.py', {}).get('bad', 'did not run') for m in MUST}))
    good = all(g.ok.values()); c = collections.Counter(state(r) for r in raw(out / 'ss_w8_h0'))
    p(f'# NATIVE-CORE follow-up gate (rule: FOLLOWUP.md)\n\n**{"smoke: " if smoke else ""}{"PASS" if good else "FAIL"}**\n')
    for k, v in g.ok.items(): p(f'- {k}: {"PASS" if v else "FAIL"}')
    for n in g.notes[:40]: p(f'  - {n}')
    p(f'\nSingle shot: {c["right"]} right / {c["wrong"]} wrong of {len(ids["all"])}. Lifelong rows compared: {len(base)} per run; ONE REI: {one.get("rows")}. Unit tests: {sum(r["ran"] for r in U.values())} run in {len(U)} modules, failing: {sorted(m for m, r in U.items() if r["bad"]) or "none"}')
    (out / 'followup.json').write_text(json.dumps({'pass': good, 'smoke': smoke, 'gates': g.ok, 'notes': g.notes, 'single_shot': dict(c)}, indent=1), encoding='utf-8')
    return 0 if good else 1


def deadline(out, smoke):
    secs = 1 if smoke else 10; bad = 0; n = len(cfg(out / 'tasks_n.json') or [])
    print(f'# Rust pools under real time, {secs} s per task, after the deadline fix\n\n| run | tasks | right / wrong | past the limit by 5 % | longest |\n|---|---|---|---|---|')
    for d in sorted(out.glob('wall_*')):
        if not d.is_dir(): continue
        rows = raw(d); c = collections.Counter(state(r) for r in rows); w = [r.get('wall_s') or 0 for r in rows]; late = [r['id'] for r in rows if (r.get('wall_s') or 0) > secs * LATE]
        env = cfg(d / 'config.json').get('run', {}).get('environment', {}); ok = len(rows) == n and not c['error'] and env.get('REI_STAGE_POOLS_WALL') == 'native'; bad += bool(late) or not ok
        print(f'| {d.name} | {len(rows)}{"" if ok else ", NOT VALID"} | {c["right"]} / {c["wrong"]} ({", ".join(f"{s} {sum(state(r) == k for r in rows if kind(r["id"]) == s)} {k}" for s in SETS for k in ("right", "wrong"))}) | {len(late)} | {max(w, default=0):.1f} s |')
    print(f'\n**{"PASS: no solve ran past the limit by 5 % or more" if not bad else "FAIL"}**'); return bool(bad)


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    cmd, d, smoke = sys.argv[1], Path(sys.argv[2]), '--smoke' in sys.argv
    if cmd == 'ref':
        got = reference(d)[2]; print(*got); sys.exit(got != (ROWS, SUITE))
    sys.exit(gate(d, Path(sys.argv[3]), smoke) if cmd == 'gate' else deadline(d, smoke))
