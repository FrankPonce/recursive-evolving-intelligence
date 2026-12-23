"""STEPPING-STONES harness (PLAN.md, revised draft; not frozen). Teacher-supplied parts, each kept only after a gate of
20 broad typed inputs, then the target, then transfer tasks. Runs on the builder's toy concepts (toys.py) until the custodian's material
exists; the custodian's module must define CONCEPTS in the same format. Aggregates only are written: ids, flags, counts.

  python stones.py alone --material toys|PATH --out DIR [--workers N] [--budgets 10,60]
  python stones.py lessons --material toys|PATH --out DIR [--workers N] [--T 120] [--arms A,B,C,D]
  python stones.py exam --out DIR --sets 'dev592|io|data/dev|S[0-3][AB]-io.json;dev83|jsonl|FILE;sm55|io|DIR|SM0-*-io.json'
  python stones.py summary --out DIR

No REI code is changed: kept list -> list parts go into rei.library (named steps, Rei._named); parts of other types are
kept as learned procedures (rei/taught.py store), offered through CURRICULUM-2b's relevance stage (rei/relevant.py
installed() around every solve; off by default in REI, disclosed). A procedure is kept only if its stored form runs
like the found program on the visible cases. Every arm's target gets the same gate; teacher answers are counted.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import json
import random
import sys
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for _p in (ROOT, HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
from rei import engine as _engine  # noqa: E402,F401  (puts engine/ on sys.path for every subcommand and spawned worker)

N_VIS, N_HID, N_FINAL = 8, 32, 20
TRANSFER_SECS = 10.0
BROAD = {'len': (0, 15), 'lo': -30, 'hi': 60}


def _seed(*parts):
    return int(hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:12], 16)


# ---- material ---------------------------------------------------------------------------------------------------------
_MAT = {}


def load_material(spec):
    """Cached per process: jobs carry the material path and ids, never functions (they do not pickle)."""
    if spec not in _MAT:
        _MAT[spec] = _load_material(spec)
    return _MAT[spec]


def find(spec, cid, tid=None):
    c = next(x for x in load_material(spec) if x['id'] == cid)
    if tid is None or tid == cid:
        return c
    return next(t for k in ('parts', 'placebo_parts', 'transfer') for t in c[k] if t['id'] == tid)


TYPES = {'Seq[Int]': 'list', 'Int': 'number', 'Bool': 'bool'}


def _adapt(m, path):
    """The custodian's files as this runner reads them: records come from concepts.json; the module's draws take an id and
    return tuples (input, output) and (input, output, stratum)."""
    import types
    concepts = json.loads(Path(path).read_text(encoding='utf-8'))['concepts']
    for c in concepts:
        for t in [c] + c['parts'] + c['placebo_parts'] + c['transfer']:
            t['types'] = {'in': TYPES[t['types'][0]], 'out': TYPES[t['types'][1]]}; t['size'] = t['nodes']; t['form'] = c['group']
    return types.SimpleNamespace(
        CONCEPTS=concepts,
        draw=lambda t, rng: [{'input': x, 'output': y} for x, y in m.draw(t['id'], rng)],
        draw_hidden=lambda t, rng, n=32, exclude=(): [{'input': x, 'output': y, 'stratum': s}
                                                      for x, y, s in m.draw_hidden(t['id'], rng, n=n, exclude=exclude)])


def _expand(p):
    """Witness constants are written ['lit', n]; the kernel has no such operator."""
    from rei.deduce import K
    if not (isinstance(p, list) and p):
        return p
    if p[0] == 'lit':
        return K(int(p[1]))
    return [p[0]] + [_expand(q) for q in p[1:]]


def _load_material(spec):
    if spec == 'toys':
        import toys
        return toys.TOYS
    s = importlib.util.spec_from_file_location('stones_material', spec)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    if not hasattr(m, 'CONCEPTS'):
        m = _adapt(m, Path(spec).with_name('concepts.json'))
    for need in ('CONCEPTS', 'draw', 'draw_hidden'):
        if not hasattr(m, need):
            raise SystemExit(f'material module lacks {need} (interface: CONCEPTS, draw(item, rng), draw_hidden(item, rng, n, exclude))')
    _MAT[('module', spec)] = m
    return m.CONCEPTS


def answer(t, x):
    """The teacher: the reference implementation; None if it says 'not defined' (or fails)."""
    try:
        return {'output': t['reference'](x)}
    except Exception:  # noqa: BLE001  (Undefined, or the reference does not accept the input)
        return None


def draw(t, salt, n, inputs=None):
    """n cases with distinct inputs from the task's generator (or from `inputs`), seeded by (task id, salt)."""
    rng = random.Random(_seed(t['id'], salt)); out, seen = [], set()
    for _ in range(50 * n):
        if len(out) >= n:
            break
        x = inputs(rng) if inputs else t['gen'](rng)
        k = json.dumps(x)
        if k in seen:
            continue
        a = answer(t, x)
        if a is not None:
            seen.add(k); out.append({'input': x, 'output': a['output']})
    return out


def broad_input(t, rng):
    """Typed inputs over the whole natural domain, wider than the worked cases: for a list, empty, negatives, repeats,
    sorted, long, large values; for a single whole number, zero, negatives, small and large values."""
    if (t.get('types') or {}).get('in') == 'number':
        return rng.choice([0, rng.randint(-50, -1), rng.randint(1, 12), rng.randint(13, 1000), rng.randint(1000, 100_000)])
    kind = rng.choice(['empty', 'neg', 'repeat', 'sorted', 'long', 'big', 'mixed'])
    lo, hi = BROAD['lo'], BROAD['hi']
    if kind == 'empty':
        return []
    n = rng.randint(12, BROAD['len'][1]) if kind == 'long' else rng.randint(1, 8)
    if kind == 'neg':
        return [rng.randint(lo, -1) for _ in range(n)]
    if kind == 'repeat':
        v = rng.randint(lo, hi); return [v] * n
    xs = [rng.randint(lo, hi) for _ in range(n)]
    if kind == 'sorted':
        return sorted(xs)
    if kind == 'big':
        return [rng.randint(100, 10_000) for _ in range(n)]
    return xs


# ---- case provider: the custodian's draw / draw_hidden, or the same interface over the toys ------------------------------
# Custodian interface (agreed with mbx through the main session): module-level CONCEPTS; draw(item, rng) -> the visible
# cases; draw_hidden(item, rng, n=32, exclude=inputs) -> cases each with 'stratum' ('as shown' or wide). Gate inputs are
# draw_hidden cases from a separate seed (the whole domain), excluding visible, hidden and earlier gate inputs.
AS_SHOWN = 'as shown'


def _module(spec):
    return None if spec == 'toys' else _MAT.get(('module', spec))


def _key(c):
    return json.dumps(c['input'], sort_keys=True)


def visible(spec, t):
    m = _module(spec)
    if m is None:
        return draw(t, 'visible', N_VIS)
    return list(m.draw(t, random.Random(_seed(t['id'], 'visible'))))


def hidden(spec, t, vis):
    m = _module(spec)
    if m is None:                                     # toys: a quarter like the visible cases, the rest wide
        a = [dict(c, stratum=AS_SHOWN) for c in draw(t, 'hidden', N_HID // 4)]
        b = [dict(c, stratum='wide') for c in draw(t, 'hidden-wide', N_HID - len(a), inputs=lambda g: broad_input(t, g))]
        return a + b
    return list(m.draw_hidden(t, random.Random(_seed(t['id'], 'hidden')), n=N_HID, exclude=[c['input'] for c in vis]))


def gate(spec, t, rnd, exclude):
    m = _module(spec)
    if m is None:
        return draw(t, f'gate{rnd}', N_FINAL, inputs=lambda g: broad_input(t, g))
    return list(m.draw_hidden(t, random.Random(_seed(t['id'], 'gate', rnd)), n=N_FINAL, exclude=[x for x in exclude if x != []]))   # the one empty list may be asked again


def hidden_record(r, hid):
    """Exact on ALL hidden cases decides; 'as shown' and wide are descriptive."""
    a = [c for c in hid if c.get('stratum') == AS_SHOWN]; w = [c for c in hid if c.get('stratum') != AS_SHOWN]
    ne = [c for c in hid if c['input'] != []]
    return {'hidden_exact': ok(r, hid), 'as_shown_exact': ok(r, a) if a else None, 'wide_exact': ok(r, w) if w else None,
            'exact_except_empty': ok(r, ne) if ne else None}      # descriptive: the effect of the shared empty-list input


def is_chain(t):
    shape = t.get('shape') or t.get('kind')
    return shape == 'chain' if shape else ('.c' in t['id'])


# ---- REI ----------------------------------------------------------------------------------------------------------------
CAP_LOG = []          # (own entries offered, own entries held) per Rei.select call: does a cap bind in single shot?


def _install_cap_log():
    from rei import solver
    if getattr(solver.Rei.select, '_stones', False):
        return
    real = solver.Rei.select

    def select(self, task, pool=None):
        out = real(self, task, pool)
        try:                                      # REI's OWN entries only (TEACH's gated taught entries have their own cap)
            own = {solver.lib_name(e) for e in self.library} - set(getattr(self, '_teach_taught', set()) or set())   # TEACH's taught entries share rei.library
            if own:
                CAP_LOG.append((len(set(out) & own), len(own)))
        except Exception:  # noqa: BLE001
            pass
        return out
    select._stones = True
    solver.Rei.select = select


def language_active():
    """True inside rei.solver.language(): its positional operators and REI's extras are installed (scripts outside it
    silently lose index and window operators)."""
    from exnihilo import cosmos, positional
    from rei import solver
    return set(positional.OPS) <= set(cosmos.OPS) and set(solver.EXTRAS) <= set(cosmos.OPS)


def solve(rei, cases, secs):
    import contextlib
    from rei import relevant, work as W
    assert language_active(), 'every solve must run inside rei.solver.language()'
    m = W.Meter()
    stage = relevant.installed() if getattr(rei, 'learned_procedures', None) else contextlib.nullcontext()
    with W.work_mode(m), rei.exam(), stage:
        r = rei.solve({'cases': cases}, secs)
    s = m.solves[-1] if m.solves else {}
    return r, (s.get('units') or m.units()) / W.SCALE


def ok(r, cases):
    if not cases or r.get('program') is None:
        return False
    try:
        return bool(r['ok'](cases))
    except Exception:  # noqa: BLE001
        return False


def _run(rei, p, x):
    from exnihilo import cosmos
    from rei import solver
    try:
        with solver.ab_ctx(), rei._named():
            return cosmos.dump(cosmos.execute(p, x, {}))
    except Exception:  # noqa: BLE001
        return 'ERR'


def learn_part(rei, spec, t, secs, rng):
    """Solve from the visible cases, then the GATE: N_FINAL broad typed inputs on which the teacher defines an output
    (inputs outside the domain never count for or against). All right: kept. A mismatch: ONE relearn with the
    mismatching inputs added as worked cases, then N_FINAL NEW broad inputs; kept only if all are right. (The question
    stage with constants and edits was removed after RULE-CHECK: 74.5 % / 76.2 % against 80 % needed.) Returns (program
    kept or None, record, search work spent)."""
    cases = visible(spec, t); spent = 0.0
    rec = {'id': t['id'], 'relearned': False, 'answers': 0}
    r, s = solve(rei, cases, secs); spent += s
    rec['found'] = r.get('program') is not None
    hid = hidden(spec, t, cases); seen = [c['input'] for c in cases + hid]
    gate_ = gate(spec, t, 1, seen); rec['answers'] += len(gate_); seen += [c['input'] for c in gate_]
    passed = ok(r, gate_)
    if rec['found'] and not passed:
        bad = [c for c in gate_ if not ok(r, [c])]
        cases = cases + bad; rec['relearned'] = True; rec['mismatches'] = len(bad)
        r, s = solve(rei, cases, max(0.5, secs / 2)); spent += s
        gate_ = gate(spec, t, 2, seen); rec['answers'] += len(gate_)
        passed = ok(r, gate_)
    rec['gate_pass'] = bool(passed)
    rec.update(hidden_record(r, hid))
    keep = r.get('program') if passed else None
    rec['kept'] = keep is not None
    rec['kept_wrong'] = bool(keep is not None and not rec['hidden_exact'])
    rec['visible'] = cases
    return keep, rec, spent


def keep_step(rei, t, p, cases):
    """list -> list: a named library entry; any other type: a learned procedure, kept only if the stored form runs like
    the found program on the visible cases."""
    from rei import const1, seqtypes as ST, taught
    from exnihilo.cosmos import dump
    body = const1.expand(p) if const1.literals_in(p) else p
    if t['types']['in'] == 'list' and t['types']['out'] == 'list':
        if body not in rei.library:
            rei.library.append(body)
        return 'library'
    try:
        ti, to = ST.infer_types(cases)
        rec = {'program': body, 'helpers': {}, 'kind': ST.kernel_kind(to),
               'types': {'scheme': ST.SCHEME, 'in': ST.fmt_type(ti), 'out': ST.fmt_type(to)}, 'source': 'stepping-stones'}
        name = taught.store(rei, rec)
        if all(dump(taught.run(body, c['input'])) == dump(c['output']) for c in cases):
            return 'procedure'
        rei.learned_procedures.pop(name, None); rei.procedures.pop(name, None)
        return 'not kept (procedure runs differently)'
    except Exception as e:  # noqa: BLE001
        return f'not kept (procedure: {type(e).__name__})'


# ---- jobs ---------------------------------------------------------------------------------------------------------------
_REI = []


def _new_rei():
    from rei import solver
    return solver.Rei(mode='single-shot')


def job_alone(args):
    spec, cid, tid, secs = args
    t = find(spec, cid, tid)
    rei = _new_rei()
    from rei import solver
    with solver.language():
        vis = visible(spec, t); r, spent = solve(rei, vis, secs); hr = hidden_record(r, hidden(spec, t, vis))
        return {'kind': 'alone', 'id': t['id'], 'secs': secs, 'form': t.get('form'), 'size': t.get('size'),
                'input': (t.get('types') or {}).get('in'),
                'found': r.get('program') is not None, 'acquired': hr['hidden_exact'], 'as_shown_exact': hr['as_shown_exact'],
                'wide_exact': hr['wide_exact'], 'spent': round(spent, 4)}


def job_lesson(args):
    spec, cid, arm, T = args
    c = find(spec, cid)
    rei = _new_rei(); rng = random.Random(_seed(c['id'], arm, 'questions'))
    from rei import solver
    _install_cap_log(); CAP_LOG.clear()
    stones = {'A': [], 'B': list(c['parts']), 'D': list(c['placebo_parts'])}.get(arm)
    if arm == 'C':
        stones = list(c['parts']); random.Random(_seed(c['id'], 'shuffle')).shuffle(stones)
    out = {'kind': 'lesson', 'id': c['id'], 'arm': arm, 'stones': [], 'kept': [], 'transfer': []}
    left = float(T)
    with solver.language():
        for i, t in enumerate(stones):
            secs = left / (len(stones) - i + 1)
            p, rec, spent = learn_part(rei, spec, t, secs, rng); left -= spent
            if p is not None:
                rec['store'] = keep_step(rei, t, p, rec['visible'])
            rec.pop('visible', None); rec['types'] = t['types']
            out['stones'].append(rec)
        tp, trec, spent = learn_part(rei, spec, c, max(0.5, left), rng); left -= spent      # the same gate in every arm
        if tp is not None:
            trec['store'] = keep_step(rei, c, tp, trec['visible'])
        trec.pop('visible', None)
        out['target'] = trec; out['target_acquired'] = trec['hidden_exact']
        out['group'] = c.get('group')
        out['teacher_answers'] = sum(x['answers'] for x in out['stones']) + trec['answers']
        out['work_spent'] = round(T - left, 4)
        taught_names = set(getattr(rei, '_teach_taught', set()) or set())
        out['kept_bodies'] = [e for e in rei.library if solver.lib_name(e) not in taught_names]   # REI's own kept programs
        from rei import taught as _taught
        out['kept_procedures'] = _taught.dump_state(rei)
        for tt in c['transfer']:
            tv = visible(spec, tt); rt, _ = solve(rei, tv, TRANSFER_SECS)
            vis = rt.get('program') is not None
            hr = hidden_record(rt, hidden(spec, tt, tv)) if vis else {'hidden_exact': False, 'as_shown_exact': None, 'wide_exact': None, 'exact_except_empty': None}
            out['transfer'].append({'id': tt['id'], 'chain': is_chain(tt), 'right': bool(vis and hr['hidden_exact']),
                                    'wrong': bool(vis and not hr['hidden_exact']), 'as_shown_exact': hr['as_shown_exact'],
                                    'wide_exact': hr['wide_exact'], 'exact_except_empty': hr['exact_except_empty']})
    out['cap_binds'] = any(o < h for o, h in CAP_LOG); out['cap_max_held'] = max((h for _, h in CAP_LOG), default=0)
    out['procedures'] = len(getattr(rei, 'learned_procedures', None) or {})
    return out


def load_set(name, io_dir=None, io_glob=None, tests=None):
    """Development sets as bench_mode reads them (cases and hidden only)."""
    if io_dir:
        return [{'id': f"{name}:{f.name[:-8]}:{t['id']}", 'cases': t['cases'], 'hidden': t.get('hidden', [])}
                for f in sorted(Path(io_dir).glob(io_glob)) for t in json.loads(f.read_text(encoding='utf-8'))['tasks']]
    return [{'id': f"{name}:{t['id']}", 'cases': t['cases'], 'hidden': t['hidden']}
            for t in map(json.loads, filter(str.strip, Path(tests).read_text(encoding='utf-8').splitlines()))]


def job_exam(args):
    """One worker's share of a set for one arm: REI with the arm's kept pieces (union over concepts), each task at work
    10 s, the same solve path (relevance stage when procedures exist). Rows hold ids and flags only."""
    arm, bodies, procs, tasks = args
    rei = _new_rei()
    from rei import solver, taught
    rei.library = list(bodies)
    if procs:
        taught.load_state(rei, procs)
    out = []
    with solver.language():
        for t in tasks:
            try:
                r, _ = solve(rei, t['cases'], TRANSFER_SECS)
                vis = r.get('program') is not None
                out.append({'arm': arm, 'id': t['id'], 'right': bool(vis and ok(r, t['hidden'])), 'wrong': bool(vis and not ok(r, t['hidden']))})
            except Exception as e:  # noqa: BLE001
                out.append({'arm': arm, 'id': t['id'], 'error': type(e).__name__})
    return out


def cmd_exam(a):
    """The 724 no-harm check: BASE (no kept pieces) and each arm's union of kept pieces from lessons.jsonl."""
    out = Path(a.out)
    res = [json.loads(l) for l in (out / 'lessons.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    kept = {'BASE': ([], {})}
    for r in res:
        b, pr = kept.setdefault(r['arm'], ([], {}))
        for e in r.get('kept_bodies', []):
            if e not in b:
                b.append(e)
        pr.update(r.get('kept_procedures') or {})
    tasks = []
    for spec in a.sets.split(';'):
        name, kind, path = spec.split('|')[:3]
        glob_ = spec.split('|')[3] if len(spec.split('|')) > 3 else '*-io.json'
        tasks += load_set(name, io_dir=path, io_glob=glob_) if kind == 'io' else load_set(name, tests=path)
    if a.limit:
        tasks = tasks[::max(1, len(tasks) // a.limit)][:a.limit]
    jobs = [(arm, b, pr, tasks[k::a.workers]) for arm, (b, pr) in kept.items() for k in range(a.workers)]
    rows = [x for part in _pool(job_exam, jobs, a.workers) for x in part]
    (out / 'exam.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    base = {r['id']: r for r in rows if r['arm'] == 'BASE'}
    summ = {}
    for arm in sorted({r['arm'] for r in rows}):
        rs = [r for r in rows if r['arm'] == arm]; per = {}
        for st in sorted({r['id'].split(':')[0] for r in rs}):
            x = [r for r in rs if r['id'].split(':')[0] == st]
            right = sum(r.get('right', False) for r in x); wrong = sum(r.get('wrong', False) for r in x)
            b_right = sum(base[r['id']].get('right', False) for r in x); b_wrong = sum(base[r['id']].get('wrong', False) for r in x)
            per[st] = {'right': right, 'wrong': wrong, 'adoption_score': (right - b_right) - 2 * (wrong - b_wrong),
                       'opened': sum(r.get('right', False) and not base[r['id']].get('right', False) for r in x),
                       'lost': sum(base[r['id']].get('right', False) and not r.get('right', False) for r in x)}
        summ[arm] = {'sets': per, 'errors': sum('error' in r for r in rs)}
    (out / 'exam.json').write_text(json.dumps(summ, indent=1), encoding='utf-8'); print(json.dumps(summ))


def cmd_witness(a):
    """Every witness exact on its visible and hidden cases (8 + 32). Transfer witnesses call their concept as ["@<id>", arg]: the concept's
    witness is installed under that name first. Counts only."""
    from rei import solver
    from exnihilo import cosmos
    mat = load_material(a.material); wit = json.loads(Path(a.witnesses).read_text(encoding='utf-8'))
    rei = _new_rei(); bad = []; n = 0; wit = {k: _expand(p) for k, p in wit.get('witnesses', wit).items()}
    with solver.language(), solver.ab_ctx():
        for c in mat:
            kind = 'list' if c['types']['out'] == 'list' else ('bool' if c['types']['out'] == 'bool' else 'number')
            w = wit[c['id']]
            cosmos.OPS['@' + c['id']] = (('list',), kind, lambda x, w=w: cosmos.execute(w, x, {}))
        try:
            for c in mat:
                for t in [c] + c['parts'] + c['placebo_parts'] + c['transfer']:
                    n += 1; v = visible(a.material, t); cases = v + hidden(a.material, t, v)
                    try:
                        good = all(cosmos.dump(cosmos.execute(wit[t['id']], x['input'], {})) == cosmos.dump(x['output']) for x in cases)
                    except Exception:  # noqa: BLE001
                        good = False
                    if not good or len(cases) < N_VIS + N_HID:
                        bad.append(t['id'])
        finally:
            for c in mat:
                cosmos.OPS.pop('@' + c['id'], None)
    print(json.dumps({'witnesses': n, 'cases_each': N_VIS + N_HID, 'not_exact': len(bad), 'ids': bad}))
    if bad:
        sys.exit('witness check failed: stop')


def _pool(fn, jobs, workers):
    if workers <= 1:
        return [fn(j) for j in jobs]
    with get_context('spawn').Pool(workers) as pool:
        return pool.map(fn, jobs, chunksize=1)


def cmd_alone(a):
    mat = load_material(a.material)[:a.concepts or None]
    jobs = [(a.material, c['id'], t['id'], float(b)) for c in mat for t in c['parts'] for b in a.budgets.split(',')]
    res = _pool(job_alone, jobs, a.workers)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / 'alone.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in res), encoding='utf-8')
    by = collections.defaultdict(lambda: [0, 0])
    for r in res:
        for k in (f"{r['secs']}s all", f"{r['secs']}s form={r['form']}", f"{r['secs']}s input={r['input']}"):
            by[k][0] += r['acquired']; by[k][1] += 1
    print(json.dumps({'alone': {k: f'{v[0]} of {v[1]}' for k, v in sorted(by.items())}}))


def check_material(mat):
    """Stop before any solve if a split the summary reports would be empty or unlabeled: every concept needs a group,
    parts and placebo parts of equal number, and transfer tasks with at least one chain and one non-chain."""
    bad = []
    for c in mat:
        if not c.get('group'):
            bad.append(f"{c.get('id')}: no group")
        if not c.get('parts') or len(c.get('parts') or []) != len(c.get('placebo_parts') or []):
            bad.append(f"{c.get('id')}: parts and placebo parts missing or unequal")
        ch = [is_chain(t) for t in c.get('transfer') or []]
        if not any(ch) or all(ch):
            bad.append(f"{c.get('id')}: transfer needs chains and non-chains (found {sum(ch)} chains of {len(ch)})")
    if bad:
        raise SystemExit('material check failed (field names?): ' + '; '.join(bad))


def check_splits(res):
    """Stop if a reported split came out empty: chains, non-chains, or a concept without a group."""
    tr = [x for r in res for x in r['transfer']]
    bad = []
    if not any(x['chain'] for x in tr):
        bad.append('no chain transfer task')
    if all(x['chain'] for x in tr):
        bad.append('no non-chain transfer task')
    if any(not r.get('group') for r in res):
        bad.append('a concept without a group')
    if bad:
        raise SystemExit('summary split check failed (field names?): ' + '; '.join(bad))


def cmd_lessons(a):
    mat = load_material(a.material)[:a.concepts or None]
    check_material(mat)
    jobs = [(a.material, c['id'], arm, a.T) for c in mat for arm in a.arms.split(',')]
    res = _pool(job_lesson, jobs, a.workers)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / 'lessons.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in res), encoding='utf-8')
    check_splits(res)
    print(json.dumps(both(res)))


ALT_EXCLUDE = ('S05', 'S07')   # three of their parts reappear in another form inside their witness (custodian note)


def summarize(res):
    s = {}
    for arm in sorted({r['arm'] for r in res}):
        rs = [r for r in res if r['arm'] == arm]
        tr = [x for r in rs for x in r['transfer']]
        st = [x for r in rs for x in r['stones']]
        s[arm] = {'acquired': sum(r['target_acquired'] for r in rs), 'concepts': len(rs),
                  'transfer_right': sum(x['right'] for x in tr), 'transfer_wrong': sum(x['wrong'] for x in tr),
                  'transfer_score': sum(x['right'] for x in tr) - 2 * sum(x['wrong'] for x in tr),
                  'transfer_as_shown_exact': sum(bool(x.get('as_shown_exact')) for x in tr),
                  'transfer_wide_exact': sum(bool(x.get('wide_exact')) for x in tr),
                  'transfer_exact_except_empty': sum(bool(x.get('exact_except_empty')) for x in tr),
                  'targets_exact_except_empty': sum(bool((r.get('target') or {}).get('exact_except_empty')) for r in rs),
                  'acquired_as_shown_only': sum(bool((r.get('target') or {}).get('as_shown_exact')) and not r['target_acquired'] for r in rs),
                  'chain_score': sum(x['right'] - 2 * x['wrong'] for x in tr if x['chain']),
                  'nonchain_score': sum(x['right'] - 2 * x['wrong'] for x in tr if not x['chain']),
                  'stones_found': sum(x['found'] for x in st), 'stones_kept': sum(x['kept'] for x in st),
                  'stones_kept_wrong': sum(x['kept_wrong'] for x in st), 'stones': len(st),
                  'stones_right_rejected': sum(bool(x.get('found') and x.get('hidden_exact') and not x['kept']) for x in st),
                  'targets_kept_wrong': sum(bool((r.get('target') or {}).get('kept_wrong')) for r in rs),
                  'targets_right_rejected': sum(bool((r.get('target') or {}).get('hidden_exact') and not (r.get('target') or {}).get('kept')) for r in rs),
                  'relearned': sum(bool(x.get('relearned')) for x in st),
                  'teacher_answers': sum(r.get('teacher_answers', 0) for r in rs),
                  'stores': dict(collections.Counter(x.get('store', 'none') for x in st)),
                  'cap_binds_in': sum(bool(r.get('cap_binds')) for r in rs),
                  'by_group': {g: {'acquired': sum(r['target_acquired'] for r in rs if r.get('group') == g),
                                   'transfer_score': sum(x['right'] - 2 * x['wrong'] for r in rs if r.get('group') == g for x in r['transfer'])}
                               for g in sorted({str(r.get('group')) for r in rs})}}
    return s


def both(res):
    return {'all': summarize(res), 'without_' + '_'.join(ALT_EXCLUDE): summarize([r for r in res if r['id'] not in ALT_EXCLUDE])}


def cmd_summary(a):
    res = [json.loads(l) for l in (Path(a.out) / 'lessons.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    check_splits(res)
    print(json.dumps(both(res), indent=1))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('alone', 'lessons', 'summary', 'exam', 'witness'))
    ap.add_argument('--material', default='toys'); ap.add_argument('--out', required=True)
    ap.add_argument('--workers', type=int, default=1); ap.add_argument('--T', type=float, default=120.0)
    ap.add_argument('--arms', default='A,B,C,D'); ap.add_argument('--budgets', default='10,60')
    ap.add_argument('--sets', default=''); ap.add_argument('--limit', type=int, default=0); ap.add_argument('--witnesses')
    ap.add_argument('--concepts', type=int, default=0, help='smoke only: the first N concepts')
    a = ap.parse_args(argv)
    {'alone': cmd_alone, 'lessons': cmd_lessons, 'summary': cmd_summary, 'exam': cmd_exam, 'witness': cmd_witness}[a.cmd](a)


if __name__ == '__main__':
    import stones
    stones.main(sys.argv[1:])
