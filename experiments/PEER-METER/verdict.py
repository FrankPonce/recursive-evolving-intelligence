"""PEER-METER verdict under PLAN.md (frozen).

    python verdict.py part1 OUT [--force]          writes OUT/part1.json, prints the arms whose lifelong part must run
    python verdict.py final OUT --unit-ok 0|1       prints verdict.md; exit 1 if a gate fails
"""
import collections
import glob
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEW = ('A', 'B', 'C')
ARMS, SETS = ('OFF', *NEW), ('dev592', 'dev83', 'sm55')
SAME = ('units', 'exhausted', 'found', 'via', 'fit', 'hidden_kernel', 'program', 'error')


def module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path); m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [str(path)]
    try: spec.loader.exec_module(m)
    finally: sys.argv = argv
    return m


def load(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]


def rows(d):
    out = {}
    for f in sorted(glob.glob(str(d / 'rows-w*.jsonl'))):
        for r in load(f):
            assert r['id'] not in out, f'{d}: {r["id"]} twice'
            out[r['id']] = r
    return out


def state(r):
    if r is None or 'error' in r: return 'error'
    if not r.get('fit'): return 'unsolved'
    return {True: 'valid', False: 'wrong'}.get(r.get('hidden_kernel'), 'fit, unjudged')


def single(out):
    ids = {json.loads(l)['id'] for l in open(out / 'tasks' / 'all.jsonl', encoding='utf-8') if l.strip()}
    R = {a: rows(out / f'ss_{a}') for a in ARMS}
    kind = lambda i: 'sm55' if i.startswith('SM0-') else 'dev592' if i[:1] == 'S' and i[2:4] in ('A:', 'B:') else 'dev83'
    count = {a: {s: collections.Counter(state(r) for i, r in R[a].items() if kind(i) == s) for s in SETS} for a in ARMS}
    tot = {a: (sum(count[a][s]['valid'] for s in SETS), sum(count[a][s]['wrong'] for s in SETS)) for a in ARMS}
    ok = {a: tot[a][0] >= tot['OFF'][0] + 3 and all(count[a][s]['valid'] >= count['OFF'][s]['valid'] - 2 for s in SETS)
          and tot[a][1] <= tot['OFF'][1] + 2 for a in NEW}
    return ids, R, count, tot, ok


def identical(a, b):
    bad = sorted(k for k in set(a) | set(b) if k not in a or k not in b or any(a[k].get(f) != b[k].get(f) for f in SAME))
    return bad if a else ['no rows']


def stages(d):
    """per task the finished stages [(source, spent s, allotted s, found, program)], from the DETAILED traces"""
    out = collections.defaultdict(list)
    for f in glob.glob(str(d / 'trace-w*.jsonl')):
        tag, open_ = {}, {}
        for e in load(f):
            k = e['episode']
            if e['kind'] == 'TASK_RECEIVED': tag.setdefault(k, (e.get('provenance') or {}).get('tag'))
            elif e['kind'] == 'STRATEGY_STARTED': open_[(k, e['event'])] = e
            elif e['kind'] == 'STRATEGY_FINISHED' and (k, (e.get('deps') or [None])[0]) in open_:
                s = open_.pop((k, e['deps'][0])); o = e.get('outputs') or {}
                out[tag.get(k)].append((e.get('source') or e['mechanism'], (e['work_units'] - s['work_units']) / 1e11,
                                        (s.get('inputs') or {}).get('seconds') or 0.0, bool(o.get('found')), o.get('program')))
    return out


def life(out):
    C = module(HERE.parent / 'MBX-A0-S0-diagnostics' / 'cascade.py'); res = {}
    for a in ARMS:
        streams = {p.name.split('__', 1)[1][:-6]: load(p) for p in sorted((out / f'life_{a}').glob('*__*.jsonl'))}
        if not streams: continue
        def score(rs):
            m = C._metrics(rs); return m['learn_hidden'] + m['cold'] + m['l3'] + m['controls'], m['learn_wrong'] + m['exam_wrong']
        res[a] = {'streams': {s: score(r) for s, r in streams.items()}, 'sessions': {s: sum(x['kind'] == 'session' for x in r) for s, r in streams.items()},
                  'total': score([x for r in streams.values() for x in r])}
    return res


def part1(out, force):
    _, _, _, tot, ok = single(out)
    run = [a for a in NEW if ok[a] or force]
    (out / 'part1.json').write_text(json.dumps({'totals': tot, 'pass': ok, 'forced': force, 'lifelong': run}, indent=1), encoding='utf-8')
    print(' '.join(run))


def final(out, unit_ok):
    ids, R, count, tot, ok = single(out); gates = {}; p = print
    need = json.loads((out / 'part1.json').read_text(encoding='utf-8'))['lifelong']
    p('| single shot (valid / wrong) | ' + ' | '.join(ARMS) + ' |\n|---|' + '---|' * len(ARMS))
    for s in SETS: p(f'| {s} | ' + ' | '.join(f'{count[a][s]["valid"]} / {count[a][s]["wrong"]}' for a in ARMS) + ' |')
    p('| total | ' + ' | '.join(f'{v} / {w}' for v, w in (tot[a] for a in ARMS)) + ' |\n')
    gates['unit tests'] = unit_ok
    gates['every task has a row, no error rows'] = all(set(R[a]) == ids and not any('error' in r for r in R[a].values()) for a in ARMS)
    gates['rows carry the right accounting label'] = all(str(r.get('accounting', '')).endswith('+graph0') == (a == 'B') for a in ARMS for r in R[a].values())
    for name, other in [('OFF = a1f43ba, single shot', ('OFF', 'ss_BASE'))] + [(f'{a}: 8 workers = 5 workers reversed', (a, f'ss_{a}_rev')) for a in ARMS]:
        bad = identical(R[other[0]], rows(out / other[1])); gates[name] = not bad
        if bad: p(f'DIFFERENT ROWS, {name}: {len(bad)}, first {bad[:3]}')
    L = life(out); life_ok = {}
    if need:
        names = sorted(L.get('OFF', {}).get('sessions', {}))
        gates['all lifelong streams complete'] = bool(names) and all(L.get(a, {}).get('sessions') == L['OFF']['sessions'] for a in need)
        ref = sorted((out / 'life_BASE').glob('*__*.jsonl'))
        KEYS = module(HERE / 'life_keys.py').KEYS; pick = lambda f: [{k: r.get(k) for k in KEYS} for r in load(f)] if f.exists() else None
        gates['OFF = a1f43ba, one lifelong stream'] = bool(ref) and pick(ref[0]) == pick(out / 'life_OFF' / ref[0].name)
        have = [a for a in ARMS if a in L]
        p('| lifelong (valid / wrong) | ' + ' | '.join(have) + ' |\n|---|' + '---|' * len(have))
        for s in names: p(f'| {s} | ' + ' | '.join('{} / {}'.format(*L[a]['streams'].get(s, ('?', '?'))) for a in have) + ' |')
        p('| total | ' + ' | '.join('{} / {}'.format(*L[a]['total']) for a in have) + ' |\n')
        for a in need:
            if a in L and 'OFF' in L:
                life_ok[a] = L[a]['total'][0] >= L['OFF']['total'][0] and L[a]['total'][1] <= L['OFF']['total'][1] + 3
    else: p('Lifelong not run: no arm passed the single-shot part.\n')
    for k, v in gates.items(): p(f'- gate, {k}: {"PASS" if v else "FAIL"}')
    for a in NEW:
        p(f'- {a}, single shot: valid {tot["OFF"][0]} -> {tot[a][0]}, wrong {tot["OFF"][1]} -> {tot[a][1]}: {"PASS" if ok[a] else "FAIL"}')
        if a in life_ok: p(f'- {a}, lifelong: {"PASS" if life_ok[a] else "FAIL"}')
    passing = [a for a in NEW if ok[a]]
    if not all(gates.values()): v = 'NO VERDICT (a gate failed)'
    elif not passing: v = 'EVERY ARM STAYS OFF; the item closes with the diagnosis'
    else:
        best = max(passing, key=lambda a: (tot[a][0], -'CAB'.index(a)))         # a tie: the simplest (PLAN.md)
        v = f'ADOPT {best} ' + ('in both defaults' if life_ok.get(best) else 'in the single-shot profile only')
    p(f'\n**VERDICT: {v}**\n')
    T = {a: stages(out / f'ss_{a}') for a in ARMS}
    p('## Stages, single shot (reference s; not part of the rule; a stage inside mh2-alternatives counts in both)\n')
    p('| stage | ' + ' | '.join(f'{a}: spent / allotted, finds, s per find' for a in ARMS) + ' |\n|---|' + '---|' * len(ARMS))
    agg = {a: collections.defaultdict(lambda: [0.0, 0.0, 0]) for a in ARMS}
    for a in ARMS:
        for es in T[a].values():
            for src, sp, cap, found, _ in es: x = agg[a][src]; x[0] += sp; x[1] += cap; x[2] += found
    for src in sorted({s for a in ARMS for s in agg[a]}, key=lambda s: -agg['OFF'][s][0]):
        p(f'| {src} | ' + ' | '.join('{:.0f} / {}, {}, {}'.format(x[0], f'{x[1]:.0f}' if x[1] else '-', x[2], f'{x[0] / x[2]:.1f}' if x[2] else '-') for x in (agg[a][src] for a in ARMS)) + ' |')
    mac = {a: {t: [e[4] for e in es if e[0] == 'macfac-v1' and e[3]] for t, es in T[a].items()} for a in ARMS}
    for a in NEW:
        diff = sorted(t for t in ids if mac['OFF'].get(t, []) != mac[a].get(t, []))
        p(f'\n## {a}: changed macfac-v1 finds ({len(diff)} tasks)\n\n| task | finds before -> after | same programs | final answer by, before -> after | outcome before -> after |\n|---|---|---|---|---|')
        for t in diff:
            x, y = R['OFF'].get(t, {}), R[a].get(t, {}); m, n = mac['OFF'].get(t, []), mac[a].get(t, [])
            p(f'| {t} | {len(m)} -> {len(n)} | {"yes" if set(m) == set(n) else "no"} | {x.get("via")} -> {y.get("via")} | {state(x)} -> {state(y)} |')
        moved = sorted(t for t in ids if any(R['OFF'].get(t, {}).get(f) != R[a].get(t, {}).get(f) for f in ('fit', 'hidden_kernel', 'program')))
        p(f'\n## {a}: every task with another answer ({len(moved)})\n\n| task | answered by, before -> after | outcome before -> after |\n|---|---|---|')
        for t in moved: x, y = R['OFF'].get(t, {}), R[a].get(t, {}); p(f'| {t} | {x.get("via")} -> {y.get("via")} | {state(x)} -> {state(y)} |')
    (out / 'verdict.json').write_text(json.dumps({'single': tot, 'pass1': ok, 'lifelong': L, 'pass2': life_ok, 'gates': gates, 'verdict': v}, indent=1), encoding='utf-8')
    return 0 if all(gates.values()) else 1


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    o = Path(sys.argv[2])
    sys.exit(part1(o, '--force' in sys.argv) if sys.argv[1] == 'part1' else final(o, sys.argv[sys.argv.index('--unit-ok') + 1] == '1'))
