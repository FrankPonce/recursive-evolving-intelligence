"""SMALLER-LESSONS kill test (KILL-TEST.md; draft, not frozen). For each hard concept, the custodian's witness program is
cut mechanically into steps (every subtree of 2 nodes or more, post-order): OUTER steps on the concept's inputs, ELEMENT
steps inside a higher-order function body on the values that body receives. Each step is solved by today's single-shot
REI holding every piece kept so far, gated as in STEPPING-STONES, and kept only if the gate passes. The chain completes if
the last step (the concept) is kept and exact on its hidden cases. Control: a fresh REI solves the concept directly at the
work the chain spent. Rows and output hold ids, flags and counts only: never programs, inputs or outputs.

  python killtest.py count --material toys|DIR            (custodian: witness sizes and step counts, no solving)
  python killtest.py run   --material toys|DIR --out DIR [--workers N] [--secs 10] [--relearn 5] [--direct-cap 300]
  python killtest.py witness --material toys|DIR --out DIR   (every witness exact on its concept's cases)
  python killtest.py summary --out DIR

Material DIR (custodian, outside the repository): kill.json = {"concepts": [{"id", "set", "module", "source_id",
"witnesses": [program, ...]}]}; "module" is a path (relative to DIR) to a Python file with draw(source_id, rng) -> [(x, y)]
(visible cases) and draw_hidden(source_id, rng, n=32, exclude=()) -> [(x, y, stratum)] (STEPPING-STONES' interface).
Witness constants may be written ['lit', n].
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import json
import os
import random
import sys
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for _p in (ROOT, HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
from rei import engine as _engine  # noqa: E402,F401  (puts engine/ on sys.path before any exnihilo import)

N_VIS, N_HID, N_FINAL = 8, 32, 20
MIN_VIS = 4                      # a step with fewer distinct visible inputs is skipped (counted)
SECS, RELEARN, DIRECT_CAP = 10.0, 5.0, 300.0
if os.environ.get('SMOKE') == '1':
    SECS, RELEARN, DIRECT_CAP = 1.0, 0.5, 5.0


def _seed(*parts):
    return int(hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:12], 16)


def _dump(v):
    return json.dumps(v, sort_keys=True)


# ---- the cut (pure: no REI needed) ---------------------------------------------------------------------------------------
def is_const(p):
    """A constant: ['lit', n], a digit constant d_k*, or a node all of whose children are constants. ['input'] is not."""
    if p[0] == 'input':
        return False
    if p[0] == 'lit' or p[0].startswith('d_k'):
        return True
    return len(p) > 1 and all(is_const(c) for c in p[1:])


def is_bare(p):
    """One operator applied straight to the input (its children are ['input'] or constants): she already has it."""
    return len(p) > 1 and all(isinstance(c, list) and c and (c[0] == 'input' or is_const(c)) for c in p[1:])


def nodes(p):
    """Size with a constant counted as 1 node (STEPPING-STONES' convention)."""
    if is_const(p):
        return 1
    return 1 + sum(nodes(c) for c in p[1:])


def cut(w, higher):
    """Steps of witness w in post-order (children left to right, then the node). Each step: {'path', 'scope', 'kind',
    'size'}. 'path' is the tuple of child indices from the root; 'scope' is the path of the function slot the node lies in
    (() for the concept's own input). A node is a step if it has 2 nodes or more and is not a constant; the root is always
    the last step. `higher` is the set of higher-order operator names (their child 1 is a function body)."""
    out = []

    def walk(p, path, scope):
        if not isinstance(p, list) or not p or p[0] == 'input' or is_const(p):
            return
        for i, c in enumerate(p[1:], start=1):
            walk(c, path + (i,), path + (i,) if (p[0] in higher and i == 1) else scope)
        if nodes(p) >= 2:
            out.append({'path': path, 'scope': scope, 'kind': 'outer' if scope == () else 'element', 'size': nodes(p)})
    walk(w, (), ())
    return out


def at(p, path):
    for i in path:
        p = p[i]
    return p


def expand(p):
    """['lit', n] -> the kernel's constant (rei.deduce.K)."""
    from rei.deduce import K
    if not (isinstance(p, list) and p):
        return p
    if p[0] == 'lit':
        return K(int(p[1]))
    return [p[0]] + [expand(q) for q in p[1:]]


def scope_inputs(w, scope, xs, execute, higher_run, higher):
    """The values the function slot at `scope` receives when w runs on each x in xs (for scope () the xs themselves), in
    order of first appearance, without repeats. The slot's operator is the node at scope[:-1]; its body is child 1."""
    if scope == ():
        return list(xs)
    owner = at(w, scope[:-1]); outer = owner_scope(w, scope[:-1], higher)
    vals, seen = [], set()
    for v in scope_inputs(w, outer, xs, execute, higher_run, higher):
        try:
            args = [execute(a, v) for a in owner[2:]]
            got = []
            higher_run(owner[0])(lambda e: (got.append(e), execute(owner[1], e))[1], *args)
        except Exception:  # noqa: BLE001  (the witness is undefined here: no values recorded from this input)
            continue
        for e in got:
            k = _dump(e)
            if k not in seen:
                seen.add(k); vals.append(e)
    return vals


def owner_scope(w, path, higher):
    """The scope of the node at `path`: the path of the innermost function slot strictly above it, else ()."""
    best = ()
    for j in range(1, len(path) + 1):
        if path[j - 1] == 1 and at(w, path[:j - 1])[0] in higher:
            best = path[:j]
    return best


# ---- material -------------------------------------------------------------------------------------------------------------
_MAT = {}


def load(spec):
    if spec in _MAT:
        return _MAT[spec]
    if spec == 'toys':
        import toys_kill
        concepts = toys_kill.CONCEPTS; mods = {'toys': toys_kill}
    else:
        d = Path(spec); mods = {}
        if (d / 'kill.json').exists():
            concepts = json.loads((d / 'kill.json').read_text(encoding='utf-8'))['concepts']
        else:                                     # STEPPING-STONES layout: concepts.json, concepts.py, witnesses.json
            wit = json.loads((d / 'witnesses.json').read_text(encoding='utf-8')); wit = wit.get('witnesses', wit)
            concepts = [{'id': c['id'], 'set': c.get('group', c.get('set')), 'module': 'concepts.py', 'source_id': c['id'],
                         'witnesses': [wit[c['id']]]}
                        for c in json.loads((d / 'concepts.json').read_text(encoding='utf-8'))['concepts']]
        for c in concepts:
            if c['module'] not in mods:
                s = importlib.util.spec_from_file_location(f"kill_mod_{len(mods)}", d / c['module'])
                m = importlib.util.module_from_spec(s); s.loader.exec_module(m); mods[c['module']] = m
    _MAT[spec] = (concepts, mods)
    return _MAT[spec]


def concept_cases(spec, c):
    """Visible, hidden, gate round 1 and gate round 2 cases of the concept (custodian draws, own seeds)."""
    concepts, mods = load(spec); m = mods[c['module']]; sid = c.get('source_id', c['id'])
    vis = [{'input': x, 'output': y} for x, y in m.draw(sid, random.Random(_seed(c['id'], 'visible')))]
    seen = [x['input'] for x in vis]
    hid = [{'input': x, 'output': y, 'stratum': s} for x, y, s in m.draw_hidden(sid, random.Random(_seed(c['id'], 'hidden')), n=N_HID, exclude=seen)]
    seen += [x['input'] for x in hid]
    g = []
    for rnd in (1, 2):
        gi = [{'input': x, 'output': y} for x, y, _ in m.draw_hidden(sid, random.Random(_seed(c['id'], 'gate', rnd)), n=N_FINAL,
                                                                     exclude=[x for x in seen if x != []])]
        seen += [x['input'] for x in gi]; g.append(gi)
    empty = [x for x in hid if x['input'] == []]          # the empty list, where defined, is asked in both gate rounds too
    for gi in g:
        if empty and not any(x['input'] == [] for x in gi):
            gi.append({'input': [], 'output': empty[0]['output']})
    return vis, hid, g[0], g[1]


def step_cases(w, step, xs_sets, execute, higher_run, higher, salt):
    """Cases of one step from the concept's input sets (visible, hidden, gate1, gate2): the step's inputs are the scope's
    values, its outputs the subtree's. Inputs repeat in no two sets; at most 8 visible, 32 hidden, 20 per gate round."""
    sub = at(w, step['path']); caps = (N_VIS, N_HID, N_FINAL, N_FINAL); out = []; used = set()
    for k, (xs, cap) in enumerate(zip(xs_sets, caps)):
        vals = scope_inputs(w, step['scope'], xs, execute, higher_run, higher)
        if step['scope'] != ():
            random.Random(_seed(salt, k)).shuffle(vals)
        cs = []
        for v in vals:
            kv = _dump(v)
            if kv in used and not (k >= 2 and v == []):     # the empty list may be asked again in a gate round
                continue
            try:
                y = execute(sub, v)
            except Exception:  # noqa: BLE001
                continue
            used.add(kv); cs.append({'input': v, 'output': y})
            if len(cs) >= cap:
                break
        out.append(cs)
    return out


# ---- REI ------------------------------------------------------------------------------------------------------------------
def _stones():
    p = ROOT / 'experiments' / 'STEPPING-STONES'
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
    import stones
    return stones


def library_helpers(rei, body):
    """The library entries a program calls, directly or through other entries, as procedure helpers: a procedure body runs
    in rei/taught.py's own vocabulary, where named library entries (d_l...) do not exist (sls3: a list -> number step
    calling a kept list -> list piece could not be stored)."""
    from rei import solver
    lib = {solver.lib_name(e): e for e in (getattr(rei, 'library', None) or [])}
    out, todo = {}, [body]
    while todo:
        for n in ops_in(todo.pop()) & set(lib) - set(out):
            out[n] = {'program': lib[n], 'kind': 'list', 'in': 'list'}; todo.append(lib[n])
    return out


def keep_step(rei, p, cases):
    """list -> list: a named library entry; any other type: a learned procedure, kept only if its stored form runs like the
    found program on the visible cases. Unlike STEPPING-STONES' keep_step, a procedure whose check RAISES is removed too.
    Returns (label, name or None)."""
    from rei import const1, seqtypes as ST, solver, taught
    from exnihilo.cosmos import dump
    body = const1.expand(p) if const1.literals_in(p) else p
    if all(isinstance(c['input'], list) and isinstance(c['output'], list) for c in cases):
        if body not in rei.library:
            rei.library.append(body)
        return 'library', solver.lib_name(body)
    name = None
    try:
        ti, to = ST.infer_types(cases)
        rec = {'program': body, 'helpers': library_helpers(rei, body), 'kind': ST.kernel_kind(to),
               'types': {'scheme': ST.SCHEME, 'in': ST.fmt_type(ti), 'out': ST.fmt_type(to)}, 'source': 'smaller-lessons'}
        name = taught.store(rei, rec)
        st = rei.learned_procedures[name]
        if all(dump(taught.run(st['program'], c['input'], st['helpers'])) == dump(c['output']) for c in cases):
            return 'procedure', name
        label = 'not kept (procedure runs differently)'
    except Exception as e:  # noqa: BLE001
        label = f'not kept (procedure: {type(e).__name__})'
    if name is not None:
        (getattr(rei, 'learned_procedures', None) or {}).pop(name, None); (getattr(rei, 'procedures', None) or {}).pop(name, None)
    return label, None


def ops_in(p):
    if not isinstance(p, list) or not p or not isinstance(p[0], str):
        return set()
    return {p[0]}.union(*(ops_in(c) for c in p[1:]))


def learn(rei, S, vis, hid, g1, g2, secs, relearn):
    """STEPPING-STONES' gate over explicit cases: solve, gate 1; on a mismatch one relearn with the mismatches added, then
    gate 2. Returns (program kept or None, record, work spent, cases the program was learned from)."""
    r, spent = S.solve(rei, vis, secs); cases = vis
    rec = {'found': r.get('program') is not None, 'relearned': False}
    passed = S.ok(r, g1)
    if rec['found'] and not passed:
        bad = [c for c in g1 if not S.ok(r, [c])]
        cases = vis + bad; rec['relearned'] = True
        r, s2 = S.solve(rei, cases, relearn); spent += s2
        passed = S.ok(r, g2)
    found = r.get('program') is not None
    rec['gate_pass'] = bool(found and passed)
    rec['hidden_exact'] = bool(found and S.ok(r, hid))
    rec['fits_visible'] = bool(found and S.ok(r, cases))
    rec['wrong_bench'] = bool(found and rec['fits_visible'] and hid and not rec['hidden_exact'])   # bench_mode's wrong
    return (r.get('program') if rec['gate_pass'] else None), rec, spent, cases


def job(args):
    spec, cid, wi, secs, relearn, direct_cap = args
    S = _stones()
    from rei import solver
    from exnihilo import cosmos
    concepts, _ = load(spec); c = next(x for x in concepts if x['id'] == cid)
    row = {'id': cid, 'set': c.get('set'), 'witness': wi + 1}
    try:
        rei = solver.Rei(mode='single-shot')
        S._install_cap_log(); S.CAP_LOG.clear()
        with solver.language():
            w = c['witnesses'][wi]
            with solver.ab_ctx():
                ex = lambda p, x: cosmos.execute(expand(p), x, {})          # noqa: E731
                hr = lambda name: cosmos.HIGHER[name][4]                     # noqa: E731
                higher = set(cosmos.HIGHER); steps = cut(w, higher)
                cvis, chid, cg1, cg2 = concept_cases(spec, c)
                xs = [[x['input'] for x in s] for s in (cvis, chid, cg1, cg2)]
                prepared = [(st, step_cases(w, st, xs, ex, hr, higher, (cid, wi, st['path']))) for st in steps]
            row.update(steps_outer=sum(st['kind'] == 'outer' for st in steps), steps_element=sum(st['kind'] == 'element' for st in steps))
            cnt = collections.Counter(); errs = collections.Counter(); store_labels = collections.Counter(); kept_names = set(); kept_out = {}; work = 0.0; taught_subtrees = set()
            root = None
            for i, (st, (vis, hid, g1, g2)) in enumerate(prepared):
                last = i == len(prepared) - 1
                key = _dump(at(w, st['path']))
                if last:
                    vis, hid, g1, g2 = cvis, chid, cg1, cg2                    # the concept itself, on its own cases
                elif key in taught_subtrees:                                  # asked once, kept or not
                    cnt['skip_repeat'] += 1; continue
                elif is_bare(at(w, st['path'])):
                    cnt['skip_bare'] += 1; continue
                elif len(vis) < MIN_VIS:
                    cnt['skip_few_cases'] += 1; continue
                elif all(_dump(x['input']) == _dump(x['output']) for x in vis):
                    cnt['skip_identity'] += 1; continue
                elif kept_out.get((st['scope'] == (), _dump([x['output'] for x in vis]))):
                    cnt['skip_same_as_kept'] += 1; continue
                taught_subtrees.add(key)
                cnt[f"taught_{st['kind']}"] += 1
                try:
                    p, rec, spent, cases = learn(rei, S, vis, hid, g1, g2, secs, relearn); work += spent
                except Exception as e:  # noqa: BLE001  (an error inside one step fails that step; type name only)
                    errs[type(e).__name__] += 1; cnt['step_errors'] += 1
                    p, rec = None, {'found': False, 'gate_pass': False, 'hidden_exact': False, 'wrong_bench': False}
                calls = bool(p is not None and ops_in(p) & kept_names)
                if p is not None:
                    label, name = keep_step(rei, p, cases)
                    if name is not None:
                        kept_names.add(name); kept_out[(st['scope'] == (), _dump([x['output'] for x in vis]))] = True
                        cnt[f"kept_{st['kind']}"] += 1; cnt['kept_wrong'] += int(not rec['hidden_exact'])
                        cnt['kept_calling_piece'] += int(calls)
                    else:
                        cnt['store_failed'] += 1; store_labels[label] += 1    # e.g. types REI cannot store: counted, not kept
                if last:
                    root = rec; root['uses_piece'] = calls
            row.update({k: cnt.get(k, 0) for k in ('taught_outer', 'taught_element', 'kept_outer', 'kept_element', 'kept_wrong',
                                                    'kept_calling_piece', 'store_failed', 'skip_repeat', 'skip_bare',
                                                    'skip_few_cases', 'skip_identity', 'skip_same_as_kept', 'step_errors')})
            row['step_error_types'] = dict(errs); row['store_failed_labels'] = dict(store_labels)
            row['final_found'] = bool(root and root['found']); row['final_gate'] = bool(root and root['gate_pass'])
            row['chain'] = bool(root and root['gate_pass'] and root['hidden_exact'])
            row['uses_piece'] = bool(root and root['gate_pass'] and root['uses_piece'])
            row['root_wrong_bench'] = row['final_wrong'] = bool(root and root['wrong_bench'])
            row['work_chain'] = round(work, 3)
            row['cap_binds'] = any(o < h for o, h in S.CAP_LOG)
            row['direct_secs'] = round(max(secs, min(direct_cap, work)), 3)
    except Exception as e:  # noqa: BLE001  (type name only: no traceback through the custodian's code)
        row['error'] = type(e).__name__
    return row


def kept_state(rei):
    """Pieces a Rei holds: its own library entries and its learned procedures."""
    return len(getattr(rei, 'library', None) or []), len(getattr(rei, 'learned_procedures', None) or {})


def job_control(args):
    """The direct control, in its OWN process (a fresh spawn worker, maxtasksperchild=1), after the chain jobs: nothing
    the chain kept (library entries, learned procedures, module registries) can reach it. A fresh REI, the concept's own
    cases, the SAME gate rounds and relearn as the chain's last step, at the chain's total work (capped); acquired on the
    same definition as the chain (kept by the gate, exact on hidden). Refuses to run if the REI holds any piece."""
    spec, cid, wi, d_secs, relearn = args
    S = _stones()
    from rei import solver
    concepts, _ = load(spec); c = next(x for x in concepts if x['id'] == cid)
    out = {'id': cid, 'witness': wi + 1}
    try:
        fresh = solver.Rei(mode='single-shot')                     # constructed BEFORE language(), as the solver requires
        start = kept_state(fresh); out['control_pieces_at_start'] = sum(start)
        if sum(start):
            raise RuntimeError('control holds pieces')
        with solver.language():
            cvis, chid, cg1, cg2 = concept_cases(spec, c)
            _, drec, d_spent, _ = learn(fresh, S, cvis, chid, cg1, cg2, d_secs, relearn)
        out['direct'] = bool(drec['gate_pass'] and drec['hidden_exact'])
        out['direct_found'] = drec['found']; out['direct_gate'] = drec['gate_pass']
        out['direct_wrong_bench'] = drec['wrong_bench']; out['work_direct'] = round(d_spent, 3)
    except Exception as e:  # noqa: BLE001
        out['error'] = type(e).__name__
    return out


def control_jobs(spec, rows, relearn):
    """One control job per chain row that ran; the job carries ids and a budget only, never pieces."""
    return [(spec, r['id'], r['witness'] - 1, r['direct_secs'], relearn) for r in rows if 'error' not in r]


def merge_control(rows, ctrl):
    by = {(c['id'], c['witness']): c for c in ctrl}
    for r in rows:
        c = by.get((r['id'], r['witness']))
        if c is None:
            continue
        if 'error' in c:
            r['error'] = 'control:' + c['error']
        r.update({k: v for k, v in c.items() if k not in ('id', 'witness', 'error')})
    return rows


def _pool(fn, jobs, workers):
    """Always spawn workers, one job per process (so every job, the control included, starts from a fresh process)."""
    with get_context('spawn').Pool(max(1, workers), maxtasksperchild=1) as pool:
        return list(pool.imap_unordered(fn, jobs))


# ---- commands -------------------------------------------------------------------------------------------------------------
def cmd_count(a):
    """Custodian check: witness sizes and step counts per concept (structure only; skip rules need execution and are
    not applied, so these are upper bounds). Higher-order names are those REI's language installs."""
    from rei import solver
    from exnihilo import cosmos
    concepts, _ = load(a.material)
    solver.Rei(mode='single-shot')
    with solver.language(), solver.ab_ctx():
        higher = set(cosmos.HIGHER)
    rows = []
    for c in concepts:
        for wi, w in enumerate(c['witnesses']):
            st = cut(w, higher)
            rows.append({'id': c['id'], 'set': c.get('set'), 'witness': wi + 1, 'nodes': nodes(w),
                         'outer': sum(s['kind'] == 'outer' for s in st), 'element': sum(s['kind'] == 'element' for s in st)})
    for r in rows:
        print(json.dumps(r))
    print(json.dumps({'concepts': len(concepts), 'witnesses': len(rows), 'steps_max': max((r['outer'] + r['element'] for r in rows), default=0)}))


def cmd_witness(a):
    """Every witness exact on its concept's visible and hidden cases (8 + 32) and both gate rounds. Counts only; writes
    witness.json, which the summary's verdict reads."""
    from rei import solver
    from exnihilo import cosmos
    from exnihilo.cosmos import dump
    concepts, _ = load(a.material); n = exact = 0
    solver.Rei(mode='single-shot')
    with solver.language(), solver.ab_ctx():
        for c in concepts:
            cs = [x for part in concept_cases(a.material, c) for x in part]
            for w in c['witnesses']:
                n += 1
                try:
                    exact += all(dump(cosmos.execute(expand(w), x['input'], {})) == dump(x['output']) for x in cs)
                except Exception:  # noqa: BLE001
                    pass
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    s = {'witnesses': n, 'exact': exact}
    (out / 'witness.json').write_text(json.dumps(s), encoding='utf-8'); print(json.dumps(s))
    if exact != n:
        print('witness check failed'); sys.exit(1)


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    concepts, _ = load(a.material)
    jobs = [(a.material, c['id'], wi, a.secs, a.relearn, a.direct_cap) for c in concepts for wi in range(len(c['witnesses']))]
    rows = _pool(job, jobs, a.workers)
    rows = merge_control(rows, _pool(job_control, control_jobs(a.material, rows, a.relearn), a.workers))
    rows.sort(key=lambda r: (r['id'], r['witness']))
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    cmd_summary(a)


def summarize(rows):
    by = collections.defaultdict(list)
    for r in rows:
        by[r['id']].append(r)
    per = {}
    for cid, rs in by.items():
        ok_rows = [r for r in rs if 'error' not in r]
        per[cid] = {'set': rs[0].get('set'), 'chain': any(r.get('chain') for r in ok_rows),
                    'direct': any(r.get('direct') for r in ok_rows),
                    'lesson': any(r.get('chain') and r.get('uses_piece') for r in ok_rows),
                    'outer_only': any(r.get('chain') and r.get('uses_piece') and r.get('taught_element', 0) == 0 for r in ok_rows)}
    # K (the rule): the chain completes, the kept concept program calls a kept piece, and the control fails
    K = lambda sel: sum(v['lesson'] and not v['direct'] for v in per.values() if sel(v))   # noqa: E731
    kept = sum(r.get('kept_outer', 0) + r.get('kept_element', 0) for r in rows)
    kw = sum(r.get('kept_wrong', 0) for r in rows)
    tot = {f: sum(r.get(f, 0) for r in rows) for f in ('taught_outer', 'taught_element', 'kept_outer', 'kept_element',
                                                        'kept_wrong', 'kept_calling_piece', 'store_failed', 'skip_repeat',
                                                        'skip_bare', 'skip_few_cases', 'skip_identity', 'skip_same_as_kept',
                                                        'step_errors')}
    s = {'concepts': len(per), 'H1': sum(v['set'] == 'H1' for v in per.values()), 'H2': sum(v['set'] == 'H2' for v in per.values()),
         'rows': len(rows), 'errors': collections.Counter(r['error'] for r in rows if 'error' in r),
         'missing_direct': sum('direct' not in r for r in rows if 'error' not in r),
         'chain': sum(v['chain'] for v in per.values()), 'direct': sum(v['direct'] for v in per.values()),
         'K': K(lambda v: True), 'K_H1': K(lambda v: v['set'] == 'H1'), 'K_H2': K(lambda v: v['set'] == 'H2'),
         'K_outer_only': sum(v['outer_only'] and not v['direct'] for v in per.values()),
         'K_any_chain': sum(v['chain'] and not v['direct'] for v in per.values()),     # descriptive: calls no piece allowed
         'kept_pieces': kept, 'kept_wrong_share': round(kw / kept, 4) if kept else 0.0,
         'root_wrong_bench': sum(r.get('root_wrong_bench', False) for r in rows),
         'direct_wrong_bench': sum(r.get('direct_wrong_bench', False) for r in rows),
         'cap_binds_rows': sum(r.get('cap_binds', False) for r in rows),
         'work_chain_total': round(sum(r.get('work_chain', 0) for r in rows), 1),
         'work_direct_total': round(sum(r.get('work_direct', 0) for r in rows), 1), **tot}
    s['verdict'] = verdict(s)
    return s


def invalid_reasons(s):
    r = []
    if s['concepts'] < 15: r.append(f"concepts {s['concepts']} < 15")
    if s['errors']: r.append(f"row errors {dict(s['errors'])}")
    if s.get('missing_direct'): r.append(f"rows without direct {s['missing_direct']}")
    if s['kept_wrong_share'] > 0.10: r.append(f"kept wrong {s['kept_wrong_share']} > 0.10")
    wc = s.get('witness_check', 'unchecked')
    if wc != 'unchecked' and (not wc or wc['exact'] != wc['witnesses']): r.append(f'witness check {wc}')
    return r


def verdict(s):
    """KILL-TEST.md's rule."""
    if invalid_reasons(s):
        return 'INVALID'
    return 'GO' if s['K'] >= 5 else 'STOP'


def cmd_summary(a):
    out = Path(a.out)
    rows = [json.loads(l) for l in (out / 'rows.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    s = summarize(rows)
    wf = out / 'witness.json'
    s['witness_check'] = json.loads(wf.read_text(encoding='utf-8')) if wf.exists() else None
    s['invalid_reasons'] = invalid_reasons(s); s['verdict'] = verdict(s)
    (out / 'summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print('invalid reasons: ' + ('; '.join(s['invalid_reasons']) or 'none'))
    print(json.dumps(s))
    if s['errors'] or s['missing_direct']:            # a harness fault, in smoke and full runs alike: fail loudly
        print('harness fault: row errors or missing control'); sys.exit(2)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('count'); c.add_argument('--material', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1); r.add_argument('--secs', type=float, default=SECS)
    r.add_argument('--relearn', type=float, default=RELEARN); r.add_argument('--direct-cap', type=float, default=DIRECT_CAP)
    s = sub.add_parser('summary'); s.add_argument('--out', required=True)
    w = sub.add_parser('witness'); w.add_argument('--material', required=True); w.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    {'count': cmd_count, 'run': cmd_run, 'summary': cmd_summary, 'witness': cmd_witness}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
