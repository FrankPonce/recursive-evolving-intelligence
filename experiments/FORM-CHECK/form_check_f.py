"""FORM-CHECK, the 9 short F misses. Counts-only runner over protected files: it reads them by path, nobody else opens them.

    py -3.12 experiments/FORM-CHECK/form_check_f.py OUT.json --programs programs_F.jsonl --key classify_input_F.jsonl
                                                    --a0 A0_OUT_F [--full CPSFULL_F.jsonl]
    py -3.12 experiments/FORM-CHECK/form_check_f.py --check          (made-up programs only)

Committed before it reads anything. It prints and stores totals only: no names, ids, programs, operators, cases, sources or
per-concept rows. Errors are reported by exception type alone; a format it does not expect gives field names alone.

Programs: rows {id, program} (MBX-A0-S0-diagnostics/verify_programs.py). Key: rows {id, source} (classify_aggregate.py
prepare). Selection, as in ACQUIRE-1-EVIDENCE 5e: never held, reached by nothing (groups_of, reached), verified again here on
the same task (concept_screen.make_task, seed id[:8]), size 6 to 11 with a constant as one node. Expected: 9.

Rules fixed here before any count:
- a body is recorded on 64 inputs (the task's 20, then fresh ones) and judged exactly as in form_check.py;
- narrow reading: a concept counts if a body is in neither enumerator's pools. Wide reading: that body is also built by no
  component. The frozen number (6 of 9) confirms form if the WIDE count is 6 or more; if only the narrow count is, the
  result is "depends on the reading"; else not confirmed;
- a body of an operator REI does not have counts as outside, and is also counted apart; a program without bodies counts as
  not outside;
- fewer or more than 9 selected: the counts are reported, the number is not read.
"""
import collections
import contextlib
import io
import json
import random
import re
import statistics
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(HERE), str(ROOT / 'experiments' / 'ASK1-PRETEST'), str(ROOT / 'experiments' / 'MBX-A0-S0-diagnostics')]
X = ['input']
SECONDS = 10.0


class Format(Exception):
    pass


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def rows_of(path, need, what):
    rows = [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
    if not rows or not all(isinstance(r, dict) and need <= set(r) for r in rows):
        names = sorted({k for r in rows if isinstance(r, dict) for k in r if re.fullmatch(r'[a-z_]{1,24}', k)})[:20]
        raise Format(f'{what}: expected {sorted(need)}, field names {names}')
    return rows


def analyse(programs, key, a0, full, seconds=SECONDS, levels=True):
    import classify_aggregate as CA
    import concept_screen as CS
    import form_check as FC
    import verify_programs as VP
    from rei import const1, solver
    from rei.solver import Rei, language
    import rei.work as W
    from exnihilo import cosmos, decompose, folds, numeric, reasoning, search, strict, typed
    from exnihilo.cosmos import dump
    progs = rows_of(programs, {'id', 'program'}, 'programs')
    src = {r['id']: r['source'] for r in rows_of(key, {'id', 'source'}, 'key')}
    grp, rch = CA.groups_of(a0), CA.reached(a0, full)
    const_lvl = FC.constant_levels()
    N = collections.Counter(); B = collections.Counter(); lv, blv = [], []
    rei = Rei(); rei.mode = 'single-shot'

    def ex(p, x):
        try:
            return dump(cosmos.execute(p, x, {}))
        except Exception:  # noqa: BLE001
            return None

    def level(p, H, best):
        if p == X:
            return 0
        v = const1.constant_value(p)
        if v is not None:
            return const_lvl[v]
        if p[0] in H:
            return 1 + best.get(dump(p[1]), level(p[1], H, best)) + level(p[2], H, best)
        return 1 + sum(level(c, H, best) for c in p[1:] if isinstance(c, list))

    def reference(source):
        env = {}
        exec(source, env)  # noqa: S102  (spent author code, run here only)
        return env[re.search(r'^def\s+(\w+)', source, re.M).group(1)]

    @contextlib.contextmanager
    def deco():
        with contextlib.ExitStack() as st:
            if 'e_scan0' not in cosmos.HIGHER: st.enter_context(folds.installed())
            if 'd_div' not in cosmos.OPS: st.enter_context(numeric.installed())
            st.enter_context(reasoning._ctx(rei.g.state['substrate'])); st.enter_context(typed.installed())
            st.enter_context(strict.installed('strict-v1')); typed.S2_VERSION[0] = 'v2'
            yield

    def done_levels(e, cases):
        m = W.Meter(); m.limit = int(seconds * W.SCALE); done = 0
        try:
            with W.work_mode(m):
                for L in range(1, 9):
                    if e.run(1e9, max_level=L, start=L) < L:
                        break
                    done = L
        except W.WorkExhausted:
            pass
        return done

    with language():
        for r in progs:
            N['programs submitted'] += 1
            if grp.get(r['id']) != 'never held' or rch.get(r['id']):
                continue
            N['never held and reached by nothing'] += 1
            try:
                fn = reference(src[r['id']]); task = CS.make_task(fn, int(r['id'][:8], 16))
                if task is None:
                    N['no task'] += 1; continue
                with solver.ab_ctx(), VP.rei_best_ops(), VP.a2_installed():
                    res, sz = VP.verify(r['program'], task)
                    if res != 'hidden':
                        N['not verified'] += 1; continue
                    N['verified'] += 1
                    if not 6 <= sz <= 11:
                        N['verified, other size'] += 1; continue
                    p = VP.expand(r['program'])
                    cases = task['cases'] + task['hidden']; rng = random.Random(f"form:{r['id']}"); tries = 0
                    seen = {repr(c['input']) for c in cases}; off = 0
                    while len(cases) < 64 and tries < 5000:
                        tries += 1
                        x = [rng.randint(0, 50) for _ in range(rng.randint(3, 10))]
                        if repr(x) in seen:
                            continue
                        seen.add(repr(x))
                        try:
                            y, z = fn(list(x)), cosmos.execute(p, x, {})
                        except Exception:  # noqa: BLE001
                            continue
                        off += y != z; cases.append({'input': x, 'output': z})
                    H = dict(cosmos.HIGHER); info = []
                    for op, F, arg in FC.hof_nodes(p, H):
                        rows, mids, outs = [], [], []; spec = H[op]
                        for c in cases:
                            v = cosmos.execute(arg, c['input'], {})

                            def rec(f, x, _fn=spec[4]):
                                def g(a):
                                    rows.append(json.loads(dump(a))); return f(a)
                                return _fn(g, x)
                            cosmos.HIGHER[op] = (*spec[:4], rec)
                            try:
                                outs.append(cosmos.execute([op, F, X], v, {}))
                            finally:
                                cosmos.HIGHER[op] = spec
                            mids.append(v)
                        uniq = list({dump(a): a for a in rows}.values())
                        info.append((op, F, spec[:2], uniq, [ex(F, a) for a in uniq], mids, outs))
                with FC.specgap_profile(rei, task):
                    with solver.ab_ctx():
                        have = set(cosmos.HIGHER)
                        e = search.Enumerator({'t': {'train': [c['input'] for c in task['cases']], 'probe': []}}); e.run(0.0)
                        a = [FC.found(e.pools.get(i[2], []), i[3], i[4], ex) for i in info]
                        built = [FC.components(rei, i, len(cases), ex, W, None, decompose, cosmos) for i in info]
                        d1 = done_levels(search.Enumerator({'t': {'train': [c['input'] for c in task['cases']], 'probe': []}}),
                                         task['cases']) if levels else 0
                    with deco():
                        have |= set(cosmos.HIGHER)
                        xs = [c['input'] for c in task['cases']]
                        e = typed.TypedEnumerator({'t': {'train': xs, 'probe': []}}); e.run(0.0)
                        e.pools = {**e.pools, **typed.row_pools()}; e.run(0.0); e.arm({'cases': task['cases']})
                        b = [FC.found(e.pools.get(i[2], []), i[3], i[4], ex) for i in info]
                        d2 = done_levels(e, task['cases']) if levels else 0
            except (Format, KeyboardInterrupt):
                raise
            except Exception as err:  # noqa: BLE001
                N[f'could not be classified ({type(err).__name__})'] += 1; continue
            N['SELECTED'] += 1; N['program differs from the reference on a fresh input'] += off > 0
            inp = [(u is not None or v is not None) and i[0] in have for u, v, i in zip(a, b, info)]
            blt = [i[0] in have and any(v is True for v in c.values()) for c, i in zip(built, info)]
            wide = [u or v for u, v in zip(inp, blt)]
            for name, fl in (('1a in the pools', inp), ('1b in the pools or built', wide)):
                N[f'{name}: ' + ('no body in the program' if not fl else 'yes' if all(fl) else 'partly' if any(fl) else 'no')] += 1
            N['narrow: a body outside the pools'] += not all(inp)
            N['wide: a body outside the pools and built by nothing'] += not all(wide)
            best = {dump(i[1]): min(v for v in (u, w) if v is not None) for i, u, w in zip(info, a, b) if (u, w) != (None, None)}
            L = level(p, H, best); lv.append(L); reach = max(d1, d2)
            supplied = level(p, H, {dump(i[1]): 1 for i in info}); blv.append(supplied)
            N['level 3 or below'] += L <= 3; N['level completed at 10 s'] += L <= reach; N[f'highest level completed: {reach}'] += 1
            N['level 2 or below if every body cost one level'] += supplied <= 2
            N['every body present and level completed (cause elsewhere)'] += all(inp) and L <= reach
            N['every body present and level 3 or below (cause elsewhere, by the frozen wording)'] += all(inp) and L <= 3
            for i, u, w in zip(info, inp, blt):
                kind = 'row' if i[2][0] == 'list' else 'element'; bl = level(i[1], H, {})
                B[f'{kind} body, ' + ('in a pool' if u else ('built only' if w else 'absent') + (', 3 levels or fewer' if bl <= 3 else ', over 3 levels'))] += 1
                B['of an operator REI does not have'] += i[0] not in have
    n = N['SELECTED']; w, na = N['wide: a body outside the pools and built by nothing'], N['narrow: a body outside the pools']
    verdict = (f'not read: {n} selected, 9 expected' if n != 9 else 'form confirmed as a main cause' if w >= 6
               else 'depends on the reading (narrow yes, wide no)' if na >= 6 else 'form not confirmed')
    q = (lambda v: {'lowest': min(v), 'median': statistics.median(v), 'highest': max(v)} if v else None)
    return {'verdict': verdict, 'counts': dict(sorted(N.items())), 'bodies': dict(sorted(B.items())), 'program level': q(lv),
            'program level if every body cost one level': q(blv)}


def run(*a, **k):
    """analyse() with everything it or the author code writes swallowed; failures leave by type (or field names) only."""
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return analyse(*a, **k)
    except Format as e:
        return {'format': str(e)}
    except BaseException as e:  # noqa: BLE001
        return {'failed': type(e).__name__}


def check():
    """Made-up programs with known answers, and hostile rows whose text must not leave."""
    K = (lambda n: ['lit', n]); two = ['d_nth', ['flatten', X], K(1)]
    made = [  # (source, program, held, reached)
        ('def f(xs): return [v + 1 for v in xs]', ['reverse', ['reverse', ['h_map', ['add', X, K(1)], X]]], 0, 0),                      # pool
        ('def f(xs): return [v for v in xs if v > 17]', ['reverse', ['reverse', ['h_filter', ['d_gt', X, K(17)], X]]], 0, 0),            # built only
        ('def f(xs): return [(v * v + 441) % 104 for v in xs]',
         ['h_map', ['d_mod', ['add', ['d_mul', X, X], K(441)], K(104)], X], 0, 0),                                                       # absent
        ('def f(xs): return [b for a, b in zip(xs, xs[1:]) if b > a]',
         ['e_mapi', two, ['e_filteri', ['d_gt', ['d_last', ['flatten', X]], two], ['zip', X, ['d_tail', X]]]], 0, 0),                    # wrong: not verified
        ('def f(xs): return sorted(xs)[::-1][:3]', ['d_take', ['reverse', ['d_nsort', ['reverse', X]]], K(3)], 0, 0),                    # no body
        ('def f(xs): return [v + 2 for v in xs]', ['h_map', ['add', X, K(2)], X], 1, 0),                                                 # held: skipped
        ('def f(xs): return [v + 3 for v in xs]', ['h_map', ['add', X, K(3)], X], 0, 1),                                                 # reached: skipped
        ('def f(xs): raise KeyError("SECRETWORD")', ['SECRETWORD', X], 0, 0),                                                            # no task
        ('print("SECRETWORD")', ['h_map', X, X], 0, 0)]                                                                                  # unclassifiable
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); ids = [f'{i + 1:016x}' for i in range(len(made))]
        dumpl = (lambda name, rs: (t / name).write_text('\n'.join(json.dumps(r) for r in rs), encoding='utf-8'))
        dumpl('p.jsonl', [{'id': i, 'program': m[1]} for i, m in zip(ids, made)])
        dumpl('k.jsonl', [{'id': i, 'source': m[0]} for i, m in zip(ids, made)])
        dumpl('acquirability.jsonl', [{'concept_audit': [{'id': i, 'class': 'held' if m[2] else 'x'} for i, m in zip(ids, made)]}])
        dumpl('concept_screen.jsonl', [{'id': i, 'methods': {'E1': 'hidden' if m[3] else 'none'}} for i, m in zip(ids, made)])
        got = run(t / 'p.jsonl', t / 'k.jsonl', t, None, seconds=0.5)
        dumpl('bad.jsonl', [{'id': 'SECRETWORD', 'prog': 1, 'SECRETWORD9': 2}])
        bad = run(t / 'bad.jsonl', t / 'k.jsonl', t, None)
        gone = run(t / 'SECRETWORD', t / 'k.jsonl', t, None)
    print(json.dumps([got, bad, gone], indent=1))
    c = got['counts']
    assert 'SECRET' not in json.dumps([got, bad, gone])
    assert (c['programs submitted'], c['never held and reached by nothing'], c['verified'], c['SELECTED']) == (9, 7, 4, 4)
    assert c['not verified'] == c['no task'] == c['could not be classified (AttributeError)'] == 1
    assert [c.get('1a in the pools: ' + k, 0) for k in ('yes', 'no', 'no body in the program')] == [1, 2, 1]
    assert [c.get('1b in the pools or built: ' + k, 0) for k in ('yes', 'no')] == [2, 1]
    assert got['verdict'].startswith('not read: 4') and 'format' in bad and gone == {'failed': 'FileNotFoundError'}
    print('form_check_f check PASSED')


if __name__ == '__main__':
    if '--check' in sys.argv:
        check()
    else:
        result = run(opt('--programs'), opt('--key'), opt('--a0'), opt('--full'))
        Path(sys.argv[1]).write_bytes((json.dumps(result, indent=1) + '\n').encode())
        print(json.dumps(result, indent=1))
