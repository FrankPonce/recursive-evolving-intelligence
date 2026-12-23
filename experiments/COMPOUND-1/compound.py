"""COMPOUND-1 (PLAN.md): does what REI learned make the next learning and solving easier? CUSTODIAN RUN.

    python3 -I compound.py count  --material DIR|toys                     (structure only, no solving: the custodian's check)
    python3 -I compound.py check  --material DIR        (count, and refuse material that breaks the custodian brief)
    python3 -I compound.py screen --material DIR|toys --out DIR [--workers N]   (which batch A concepts REI already acquires without a lesson)
    python3 -I compound.py run    --material DIR|toys --out DIR [--workers N] [--procedure seeded-h] [--secs 10] [--relearn 5]
    python3 -I compound.py verdict --out DIR

Phases: A (each batch A concept, one fresh REI each; the domain's kept pieces are pooled), the placebo pairing, B (each batch B concept, one REI
holding the arm's batch A pieces), solving (each task, one REI holding the arm's A and B pieces). store/ holds her programs: never committed.
rows.jsonl holds ids, flags and counts.
"""
import argparse
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import material as M  # noqa: E402
KT = M.KT
# learning arm: (whose batch A pieces she holds, lesson cut)
LEARN = {'SAME': ('same', 'short'), 'NONE': (None, 'short'), 'OTHER': ('other', 'short'), 'HANDED': ('handed', 'short'), 'SAME-FULL': ('same', 'full'), 'NONE-FULL': (None, 'full')}
# solving arm: (batch A pieces, the learning arm whose batch B pieces she holds, offer)
SOLVE = {'SAME': ('same', 'SAME', 'pick'), 'NONE': (None, 'NONE', 'pick'), 'OTHER': ('other', 'OTHER', 'pick'), 'JOINED': ('same', 'NONE', 'pick'), 'PERFECT': ('same', 'SAME', 'perfect'),
         'HANDED': ('handed', 'HANDED', 'pick'), 'NOTHING': (None, None, 'pick')}

# the domain kept by the correction of version 5 (PLAN.md section 6): the rule is also given without it. Its opaque id comes from the custodian
CORRECTED = 'D29'


def _store(out, name): return json.loads((Path(out) / 'store' / f'{name}.json').read_text(encoding='utf-8'))


def _known(cs, ids):
    """does one of these concepts, or an A concept it uses, equal a function of an earlier set or the textbook (the custodian's mark)?"""
    return any(cs[x].get('earlier', False) for i in ids for x in {i, *M.expand_uses(cs[i]['witness'], {k: c['witness'] for k, c in cs.items()}, set())[2].values()})


def _held(out, who, dom, pair):
    return [] if who is None else [_store(out, f'{"H" if who == "handed" else "A"}-{pair[dom] if who == "other" else dom}')]


def _prepare(spec, c, cs, mod, cut):
    """the lesson and its cases, computed inside language() + ab_ctx()"""
    from exnihilo import cosmos
    ex = lambda p, x: cosmos.execute(KT.expand(p), x, {}); hr = lambda n: cosmos.HIGHER[n][4]; higher = set(cosmos.HIGHER)  # noqa: E731
    w, steps, uses = M.lesson(c['witness'], {i: x['witness'] for i, x in cs.items()}, higher, cut)
    KT._MAT['compound'] = ([], {'m': mod}); cases = KT.concept_cases('compound', {'id': c['id'], 'module': 'm'}); xs = [[x['input'] for x in s] for s in cases]
    if any(ex(w, x['input']) != x['output'] for s in cases for x in s): raise ValueError('witness not exact')
    return w, steps, uses, cases, [KT.step_cases(w, st, xs, ex, hr, higher, (c['id'], 0, st['path'])) for st in steps]


def job(a):
    """one concept lesson or one task, in its own process, with the run's switches; the row says what was in force"""
    KT._stones()
    import procedure as P
    from rei import backend
    with P.switched(a[3]['procedure']): row = _job(a)
    return {**row, 'backend': backend.APPLIED[0]}


def _job(a):
    kind, key, arm, o = a; row = {'kind': kind, 'id': key, 'arm': arm}
    try:
        S = KT._stones()
        import picker as PK
        import procedure as P
        from rei import solver
        cs, mod, tasks = M.load(o['material']); row['switches'] = P.in_force()       # a lesson replaces this by what held at its steps
        if kind in ('A', 'B', 'H'):
            c = cs[key]; row.update(domain=c['domain'], batch=c['batch'], earlier=_known(cs, [key])); who, cut = LEARN[arm] if kind == 'B' else (None, 'full')
            rei, before = P.fresh(_held(o['out'], who, c['domain'], o['pair']))
            with solver.language():
                with solver.ab_ctx(): w, steps, uses, cases, prepared = _prepare(o['material'], c, cs, mod, cut)
                if kind == 'H':                                            # handed: the author's program itself, a ceiling only
                    label, name = KT.keep_step(rei, KT.expand(w), cases[0]); row['acquired'] = name is not None; new = {name: {'label': label, 'final': True, 'exact': True}} if name else {}
                else:
                    r, new = P.teach(rei, before, w, steps, uses, cases, prepared, o['procedure'], o['secs'], o['relearn'], S, o['places']); row.update(r, held=len(before), uses=len(set(uses.values())))
            mine = P.called(rei, new)                                      # what the batch adds: its pieces and all they call
            st = P.save(rei, {n: {**r, 'of': {key: r['final'] and r['exact']}} for n, r in new.items()}); st['library'] = [e for e in st['library'] if solver.lib_name(e) in mine]; st['procedures'] = {n: r for n, r in st['procedures'].items() if n in mine}
            (Path(o['out']) / 'store' / f'{kind}-{arm}-{key}.json').write_text(json.dumps(st), encoding='utf-8')
        else:
            t = next(t for t in tasks if t['id'] == key); d = t['domain']; who, b, offer = SOLVE[arm]; row.update(domain=d, task=t['kind'], earlier=_known(cs, t['concepts']))
            rei, held = P.fresh(_held(o['out'], who, d, o['pair']) + ([_store(o['out'], f'B-{b}-{d}')] if b else []))
            final = {c: n for n, r in held.items() for c, f in r['of'].items() if f}; row.update(held=len(held), concepts=len(t['concepts']), concepts_held=sum(x in final for x in t['concepts']))
            with solver.language():
                picked, cost = PK.pick(rei, held, t['cases'], o['places']) if held else ([], 0.0)
                if offer == 'perfect': picked = list(dict.fromkeys([final[x] for x in t['concepts'] if x in final] + picked))[:o['places']]
                off = P.called(rei, picked)
                with P.only(rei, off, off):
                    r, spent = S.solve(rei, t['cases'], max(0.1, o['secs'] - cost)); fit = S.ok(r, t['cases']); hid = fit and S.ok(r, t['hidden'])
            row.update(right=fit and hid, wrong=fit and not hid, picked=len(picked), needed_picked=sum(final.get(x) in picked for x in t['concepts']), uses_piece=bool(r.get('program') and KT.ops_in(r['program']) & set(held)), work=round(cost + spent, 3))
    except Exception as e:  # noqa: BLE001  (type only)
        row['error'] = type(e).__name__
    return row


def direct(a):
    """one batch A concept without a lesson: a fresh REI, the concept's own cases, the lesson gate, one step's allowance"""
    key, o = a; row = {'id': key}
    try:
        S = KT._stones()
        import procedure as P
        from rei import solver
        cs, mod, _ = M.load(o['material']); rei, _ = P.fresh([])
        with solver.language():
            with solver.ab_ctx(): cases = _prepare(o['material'], cs[key], cs, mod, 'full')[3]
            with P.only(rei, set(), set()): _, rec, spent, _ = KT.learn(rei, S, *cases, o['secs'], o['relearn'])
        row.update(acquired=rec['gate_pass'] and rec['hidden_exact'], work=round(spent, 3))
    except Exception as e:  # noqa: BLE001  (type only)
        row['error'] = type(e).__name__
    return row


def screen(a):
    """screen.json names the concepts and goes to the custodian only; what is printed are counts"""
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'screen.json').exists(): sys.exit('refused: this folder already holds a screen')
    cs, _, _ = M.load(a.material); rows = KT._pool(direct, [(i, {'material': a.material, 'secs': a.secs, 'relearn': a.relearn}) for i in sorted(cs) if cs[i]['batch'] == 'A'], a.workers)
    (out / 'screen.json').write_text(json.dumps(sorted(rows, key=lambda r: r['id']), indent=1) + '\n', encoding='utf-8')
    rep = {'batch A concepts': len(rows), 'already acquired': sum(r.get('acquired', False) for r in rows), 'errors': dict(collections.Counter(r['error'] for r in rows if 'error' in r))}; print(json.dumps(rep)); return rep


def pool(out, prefix, dom, ids):
    """a domain's store: the union of its concepts' stores"""
    import procedure as P
    u = {'library': [], 'procedures': {}, 'pieces': {}}
    for i in ids:
        s = _store(out, f'{prefix}-{i}'); u['library'] += [e for e in s['library'] if e not in u['library']]; u['procedures'].update(s['procedures'])
        P.merge(u['pieces'], s['pieces'])
    (Path(out) / 'store' / f'{dom}.json').write_text(json.dumps(u), encoding='utf-8'); return len(u['pieces'])


def run(a):
    import procedure as P
    out = Path(a.out)
    if (out / 'rows.jsonl').exists(): sys.exit('refused: this folder already holds a run')
    (out / 'store').mkdir(parents=True, exist_ok=True); cs, _, tasks = M.load(a.material); by = collections.defaultdict(list)
    for i, c in sorted(cs.items()): by[c['domain'], c['batch']].append(i)
    doms = sorted({c['domain'] for c in cs.values()}); o = {'material': a.material, 'out': str(out), 'procedure': a.procedure, 'switches': P.switches(a.procedure), 'secs': a.secs, 'relearn': a.relearn, 'places': a.places, 'pair': {}}
    A = [i for d in doms for i in by[d, 'A']]; B = [i for d in doms for i in by[d, 'B']]
    rows = KT._pool(job, [(k, i, 'A', o) for k in ('A', 'H') for i in A], a.workers)
    if any('error' in r for r in rows): return finish(out, rows, o)
    sizes = {d: pool(out, 'A-A', f'A-{d}', by[d, 'A']) for d in doms}; [pool(out, 'H-A', f'H-{d}', by[d, 'A']) for d in doms]
    o['pair'] = M.others(sizes)                                           # fixed by phase A alone, before any batch B result
    more = KT._pool(job, [('B', i, arm, o) for i in B for arm in LEARN], a.workers); rows += more
    if any('error' in r for r in more): return finish(out, rows, o)
    for arm in LEARN: [pool(out, f'B-{arm}', f'B-{arm}-{d}', by[d, 'B']) for d in doms]
    return finish(out, rows + KT._pool(job, [('T', t['id'], arm, o) for t in tasks for arm in SOLVE], a.workers), {**o, 'sizes': sizes})


def finish(out, rows, o):
    rows.sort(key=lambda r: (r['kind'], r['id'], r['arm'])); (out / 'rows.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    (out / 'setup.json').write_text(json.dumps({k: v for k, v in o.items() if k not in ('material', 'out')}, indent=1), encoding='utf-8'); return verdict(out)


def verdict(out, chances_needed=12):
    rows = [json.loads(l) for l in (Path(out) / 'rows.jsonl').read_text(encoding='utf-8').splitlines()]; err = collections.Counter(r['error'] for r in rows if 'error' in r)
    g = collections.defaultdict(list); [g[r['kind'], r['arm']].append(r) for r in rows if 'error' not in r]
    A = g['A', 'A']; doms = sorted({r['domain'] for r in A}); rep = {'errors': dict(err), 'step_errors': sum(r.get('step_errors', 0) for r in rows), 'domains': len(doms)}

    def score(kind, arm, good, bad, f=lambda r: True):
        s = dict.fromkeys(doms, 0)
        for r in g[kind, arm]:
            if f(r): s[r['domain']] += r[good] - 2 * r[bad]
        return s
    asked = sum(r.get('asked', 0) for r in rows); off = {f'{k} {x}': n for (k, x), v in sorted(g.items()) if (n := sum(r.get('switches') != {'helpers': True, 'capture': True, 'lib_restore': True} for r in v))}
    rep['switches'] = {'jobs with all three on': sum(map(len, g.values())) - sum(off.values()), 'jobs without, by arm': off}; rep['backend'] = dict(collections.Counter(str(r.get('backend')) for v in g.values() for r in v))
    if err or off or 100 * rep['step_errors'] > asked or not all(g['B', x] for x in LEARN) or not all(g['T', x] for x in SOLVE): rep['verdict'] = 'INVALID'
    else:
        L = lambda x: score('B', x, 'acquired', 'kept_wrong_concept'); T = lambda x, f=lambda r: True: score('T', x, 'right', 'wrong', f)  # noqa: E731
        rep['batch_a'] = {'asked': len(A), 'acquired': sum(r['acquired'] for r in A), 'kept_wrong': sum(r['kept_wrong_concept'] for r in A)}
        rep['domains_with_a_chance'] = len({r['domain'] for r in A if r['acquired']})
        rep['learning'] = {'acquired': {x: sum(r['acquired'] for r in g['B', x]) for x in LEARN}, 'kept_wrong': {x: sum(r['kept_wrong_concept'] for r in g['B', x]) for x in LEARN}, 'work': {x: round(sum(r['work'] for r in g['B', x]), 1) for x in LEARN},
                           **{f'{x} vs {y}': M.paired(L(x), L(y)) for x, y in (('SAME', 'NONE'), ('SAME', 'OTHER'), ('OTHER', 'NONE'), ('HANDED', 'NONE'), ('SAME-FULL', 'NONE-FULL'), ('SAME', 'NONE-FULL'))}}
        rep['solving'] = {'right': {x: sum(r['right'] for r in g['T', x]) for x in SOLVE}, 'wrong': {x: sum(r['wrong'] for r in g['T', x]) for x in SOLVE},
                          **{f'{x} vs {y}': M.paired(T(x), T(y)) for x, y in (('SAME', 'NONE'), ('SAME', 'OTHER'), ('OTHER', 'NONE'), ('JOINED', 'NONE'), ('SAME', 'JOINED'), ('PERFECT', 'SAME'), ('HANDED', 'NONE'), ('SAME', 'NOTHING'))}}
        none = {r['id']: r for r in g['B', 'NONE']}; full = {r['id']: r for r in g['B', 'NONE-FULL']}; wins = [r for r in g['B', 'SAME'] if r['acquired'] and not none[r['id']]['acquired']]
        kind = lambda r: 'no earlier piece in the program' if not r.get('final_rests_on_earlier') else 'earlier piece elsewhere' if r.get('final_rests_on_earlier_elsewhere') else 'only where the lesson asked for an A concept'  # noqa: E731
        rep['wins_against_NONE'] = {'all': len(wins), **collections.Counter(map(kind, wins)), 'also acquired by NONE-FULL (the full lesson alone is enough)': sum(full[r['id']]['acquired'] for r in wins)}
        four = {r['domain'] for r in g['B', 'SAME'] if not r['uses']}                                                                # domains with a B concept that uses no A concept (version 4 of the brief)
        rep['batch_b_by_use'] = {'domains (only those with a comparison concept)': len(four), **{str(u): {'concepts': sum(bool(r['uses']) == u and r['domain'] in four for r in g['B', 'SAME']), **{x: sum(r['acquired'] for r in g['B', x] if bool(r['uses']) == u and r['domain'] in four) for x in LEARN}} for u in (True, False)}}
        rep['tasks_same_arm'] = {k: {'tasks': len(v), 'right': sum(r['right'] for r in v), 'wrong': sum(r['wrong'] for r in v), 'all needed offered': sum(r['needed_picked'] == r['concepts'] for r in v)} for k, f in (
            ('every concept acquired', lambda r: r['concepts'] and r['concepts_held'] == r['concepts']), ('some', lambda r: 0 < r['concepts_held'] < r['concepts']), ('none', lambda r: r['concepts'] and not r['concepts_held']), ('control', lambda r: not r['concepts'])) for v in [[r for r in g['T', 'SAME'] if f(r)]]}
        new = lambda r: not r.get('earlier')  # noqa: E731
        rep['without_concepts_known_from_earlier_sets'] = {'batch_b': sum(map(new, g['B', 'SAME'])), 'tasks': sum(map(new, g['T', 'SAME'])), **{f'{n}, SAME vs {y}': M.paired(score(k, 'SAME', *f, new), score(k, y, *f, new))
                                                           for n, k, f in (('learning', 'B', ('acquired', 'kept_wrong_concept')), ('solving', 'T', ('right', 'wrong'))) for y in ('NONE', 'OTHER')}}
        size = collections.Counter(r['domain'] for r in A); part = lambda s, n: {d: v for d, v in s.items() if size[d] == n}  # noqa: E731
        rep['by_number_of_a_concepts'] = {str(n): {'domains': sum(v == n for v in size.values()), 'batch_a_acquired': sum(r['acquired'] for r in A if size[r['domain']] == n), **{f'{name}, SAME vs {y}': M.paired(part(score(k, 'SAME', *f), n), part(score(k, y, *f), n))
                                                 for name, k, f in (('learning', 'B', ('acquired', 'kept_wrong_concept')), ('solving', 'T', ('right', 'wrong'))) for y in ('NONE', 'OTHER', 'NONE-FULL') if y in (LEARN if k == 'B' else SOLVE)}} for n in sorted(set(size.values()), reverse=True)}
        beyond = rep['learning']['SAME vs NONE-FULL']; w = rep['wins_against_NONE']
        rep['what_a_learning_win_means'] = {'against teaching A again (NONE-FULL)': 'BEYOND TEACHING' if beyond['net'] > 0 and beyond['p_one_sided'] < 0.05 else 'NOT SHOWN TO BE MORE THAN TEACHING' if beyond['net'] > 0 else 'REPLACES TEACHING AT MOST',
                                            'arranged by the lesson': w.get('only where the lesson asked for an A concept', 0), 'not arranged': w.get('earlier piece elsewhere', 0), 'not explained by A': w.get('no earlier piece in the program', 0)}

        def decide(ds):
            """the rule of PLAN.md section 7 on these domains"""
            if len({r['domain'] for r in A if r['acquired']} & ds) < chances_needed: return 'NOT MEASURED: too little of batch A was learned'
            cut = lambda s: {d: v for d, v in s.items() if d in ds}; q = {k: [M.paired(cut(f('SAME')), cut(f(y))) for y in ('NONE', 'OTHER')] for k, f in (('learning', L), ('solving', T))}  # noqa: E731
            ok = M.holm(*(max(c['p_one_sided'] for c in q[k]) for k in ('learning', 'solving')))
            return {k: 'YES' if min(c['net'] for c in q[k]) > 0 and ok[k] else 'PROMISING' if min(c['net'] for c in q[k]) > 0 else 'NO' for k in q}

        def line(ds):
            sub = lambda s: {d: v for d, v in s.items() if d in ds}  # noqa: E731
            return {'domains': len(ds), 'verdict': decide(ds), **{f'{k}, SAME vs {y}': M.paired(sub(f('SAME')), sub(f(y))) for k, f in (('learning', L), ('solving', T)) for y in ('NONE', 'OTHER')}}
        rep['verdict'] = decide(set(doms)); rep['next_to_the_verdict_only_domains_with_a_comparison_concept'] = line(four)
        rep['next_to_the_verdict_without_the_corrected_domain'] = line(set(doms) - {CORRECTED}) if CORRECTED in doms else 'no such domain in this material'
    (Path(out) / 'verdict.json').write_text(json.dumps(rep, indent=1) + '\n', encoding='utf-8'); print(json.dumps(rep, indent=1)); return rep


def count(spec):
    """per domain: steps asked at most, by cut; concepts of B that use A. No solving."""
    from rei import solver
    from exnihilo import cosmos
    cs, mod, tasks = M.load(spec); solver.Rei(mode='single-shot'); out = collections.defaultdict(lambda: collections.Counter()); used = collections.defaultdict(set)
    with solver.language(), solver.ab_ctx():
        for c in cs.values():
            try:
                n = {}
                for cut in M.CUTS: w, steps, uses, cases, _ = _prepare(spec, c, cs, mod, cut); n[cut] = sum(not KT.is_bare(KT.at(w, s['path'])) for s in steps)
                r = out[c['domain']]; r[c['batch']] += 1; r[c['batch'] + ' asked, full'] += n['full']; r[c['batch'] + ' asked, short'] += n['short']; r[c['batch'] + ' using a batch A concept'] += bool(uses); r[c['batch'] + ' returning a list'] += isinstance(cases[0][0]['output'], list); r[c['batch'] + ' equal to an earlier function'] += bool(c.get('earlier')); used[c['domain']] |= set(uses.values()); r['A with more than 4 asked'] += c['batch'] == 'A' and n['full'] > 4
            except Exception as e:  # noqa: BLE001
                out[c['domain']]['error ' + type(e).__name__] += 1
        for d, u in used.items(): out[d]['A concepts used by B'] = len(u)
        for t in tasks: out[t['domain']]['tasks ' + t['kind']] += 1
    print(json.dumps(out, indent=1)); return out


def problems(table, least=24):
    """what breaks the custodian brief (version 5), as counts of domains; empty: the material may be run"""
    bad = collections.Counter()
    for r in table.values():
        a, lists, b, use = (r.get(k, 0) for k in ('A', 'A returning a list', 'B', 'B using a batch A concept'))
        if any(k.startswith('error') for k in r): bad['a concept that cannot be prepared (witness not exact, or an error)'] += 1
        if not (a == 3 and lists >= 2 or a == 2 and lists >= 1): bad['batch A is not 3 with 2 lists, or 2 with 1 list'] += 1
        if r.get('A with more than 4 asked', 0): bad['a batch A concept asks more than 4 steps'] += 1
        if (b, use) not in ((4, 3), (3, 3), *(((4, 2),) if a != 3 else ())): bad['batch B is not 4 with 3 uses of A (or 2 if batch A has 2), nor 3 that all use A'] += 1
        if [r.get('tasks ' + k, 0) for k in ('AB', 'A', 'control')] != [6, 2, 2]: bad['tasks are not 6 AB, 2 A, 2 control'] += 1
    if len(table) < least: bad[f'fewer than {least} domains'] = len(table)
    return dict(bad)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=('count', 'check', 'screen', 'run', 'verdict')); ap.add_argument('--material'); ap.add_argument('--out'); ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--procedure', default='seeded-h'); ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--relearn', type=float, default=5.0); ap.add_argument('--places', type=int, default=6); a = ap.parse_args()
    if a.cmd == 'count': count(a.material)
    elif a.cmd == 'check':
        bad = problems(count(a.material)); print('MATERIAL OK' if not bad else 'MATERIAL REFUSED: ' + json.dumps(bad)); sys.exit(bool(bad))
    elif a.cmd == 'screen': screen(a)
    elif a.cmd == 'run': run(a)
    else: verdict(a.out)
