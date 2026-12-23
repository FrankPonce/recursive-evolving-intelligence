"""SMALLER-LESSONS diagnosis 2 (DIAGNOSIS-2.md; descriptive). For every step DIAGNOSIS-1 classed "not built from given
pieces" (inner and roots), build the ASSEMBLED program (the step's witness subtree with each installed child replaced by a
call of that child's piece) and ask why today's REI does not build it:

  - size: assembled nodes (a constant = 1) and the kernel's own size and depth once constants are expanded;
  - offering: which pieces are library entries (list -> list, named operators every ordinary stage sees) and which are
    learned procedures (hidden from ordinary search while rei/relevant.py's stage is on; reachable only through that
    stage's grammar: one call of a procedure on the task's input, then nothing, a unary list operator, or DEDUCE on the
    call's values alone);
  - vocabulary: every other operator of the assembled program against the live operator table of a solve;
  - caps: kernel size and depth limits; loop bodies against the enumerator's element-function pools (at most 3
    operators, number input only, built from the live table);
  - direct test: the kernel runs the assembled program on the step's cases; a bare Python enumerator given ONLY the
    assembled program's operators and the installed pieces (procedures unhidden) searches for it at --secs of work.

Rows hold ids, flags, counts and operator FAMILIES only: never a program, an operator name of the material, an input or an
output.

  python diag2.py run --material toys|DIR --steps STEPS.jsonl --out DIR [--workers N] [--secs 60]
  python diag2.py summary --out DIR
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import diag as D  # noqa: E402
import killtest as KT  # noqa: E402

SECS = 2.0 if os.environ.get('SMOKE') == '1' else 60.0
POOL_MAX_OPS = 3                  # exnihilo.search element-function pools: at most 3 operators, number input only


# ---- pure helpers ------------------------------------------------------------------------------------------------------
def replace_at(p, path, q):
    if not path:
        return q
    out = list(p); out[path[0]] = replace_at(p[path[0]], path[1:], q)
    return out


def assemble(sub, child_paths, names):
    """The step's subtree with each child (paths relative to the step) replaced by [name, ['input']]."""
    for cp, n in zip(child_paths, names):
        sub = replace_at(sub, cp, [n, ['input']])
    return sub


def depth(p):
    if not isinstance(p, list) or not p or not isinstance(p[0], str):
        return 0
    return 1 + max((depth(c) for c in p[1:]), default=0)


def calls_at(p, names, path=()):
    """Paths of calls whose operator is in names."""
    out = []
    if isinstance(p, list) and p and isinstance(p[0], str):
        if p[0] in names:
            out.append(path)
        for i, c in enumerate(p[1:], start=1):
            out += calls_at(c, names, path + (i,))
    return out


def in_body(p, path, higher):
    """True if the node at path lies inside a higher-order function slot."""
    for j in range(1, len(path) + 1):
        if path[j - 1] == 1 and KT.at(p, path[:j - 1])[0] in higher:
            return True
    return False


def relevant_expressible(asm, procs, higher):
    """rei/relevant.py's grammar: (ok, reason). One procedure call on ['input'], outside any function body, and no other
    use of the input outside that call (DEDUCE's residual sees only the call's values)."""
    cs = calls_at(asm, procs)
    if not cs:
        return True, 'no procedure'
    if len(cs) > 1:
        return False, 'more than one procedure call'
    c = cs[0]
    if in_body(asm, c, higher):
        return False, 'procedure inside a loop body'
    if KT.at(asm, c)[1:] != [['input']]:
        return False, 'procedure argument is not the input'
    rest = replace_at(asm, c, ['__call__']) if c else ['__call__']
    if ['input'] in _subterms(rest):
        return False, 'input used outside the call'
    return True, 'one call, the rest on its values'


def _subterms(p):
    yield p
    if isinstance(p, list) and p and isinstance(p[0], str):
        for c in p[1:]:
            yield from _subterms(c)


def bodies(p, higher):
    """(body, input kind expected) for every higher-order node."""
    out = []
    for q in _subterms(p):
        if isinstance(q, list) and q and q[0] in higher:
            out.append(q)
    return out


def ops_count(p):
    """Operator nodes (the enumerator's level): every node except ['input']."""
    if not isinstance(p, list) or not p or not isinstance(p[0], str):
        return 0
    return (0 if p[0] == 'input' else 1) + sum(ops_count(c) for c in p[1:])


def body_over_pool(asm_k, hkind, pieces):
    """A loop body the enumerator's pools cannot supply: more than POOL_MAX_OPS operators, a non-number element input,
    or a piece inside it. hkind: {higher-order name: element input kind}, captured while the operators are installed
    (the sd2b smoke raised KeyError reading cosmos.HIGHER after ab_ctx() had removed h_map / h_filter)."""
    return any(ops_count(b[1]) > POOL_MAX_OPS or hkind[b[0]] != 'number' or bool(KT.ops_in(b[1]) & pieces)
               for b in bodies(asm_k, set(hkind)))


def restricted_ops(need, full, libs, swap):
    """The bare enumerator's table: only `need`. A library piece's body runs on the FULL table (`swap(full)` around
    its call): its own operators are not in the restricted table (the sd2b smoke evaluated every piece to undefined
    without this, so nothing containing a piece was ever found)."""
    out = {}
    for n in need:
        spec = full[n]
        if n in libs:
            f = spec[2]

            def g(*a, f=f):
                with swap(full):
                    return f(*a)
            spec = (spec[0], spec[1], g)
        out[n] = spec
    return out


def error_label(e):
    """Exception type, the key of a KeyError (truncated), and the innermost file:line: never program text."""
    import traceback
    tb = traceback.extract_tb(e.__traceback__)
    where = f'{Path(tb[-1].filename).name}:{tb[-1].lineno}' if tb else '?'
    key = f'[{str(e.args[0])[:40]!r}]' if isinstance(e, KeyError) and e.args else ''
    return f'{type(e).__name__}{key} at {where}'


def family(name, fam):
    for f, names in fam.items():
        if name in names:
            return f
    if name.startswith('d_k'):
        return 'digit constant'
    return 'other'


def classify(r):
    """DIAGNOSIS-2.md's classes, in order."""
    if not r['kernel_fits']:
        return 'assembled program does not fit'
    if r['pieces_procedure'] and not r['relevant_ok']:
        return 'piece never offered'
    if r['ops_absent']:
        return 'operator absent from the vocabulary'
    if r['over_kernel_cap'] or r['body_over_pool']:
        return 'over a cap'
    if r['bare_found']:
        return 'offered and in range, not reached in order'
    return 'assembled program not small'


# ---- the job ----------------------------------------------------------------------------------------------------------
def job(args):
    spec, cid, step_i, is_root, secs = args
    S = KT._stones()
    from rei import solver, relevant, work as W
    from exnihilo import cosmos, positional, search, substrates
    concepts, _ = KT.load(spec); c = next(x for x in concepts if x['id'] == cid)
    out = {'id': cid, 'step': step_i, 'is_root': is_root}
    try:
        rei = solver.Rei(mode='single-shot')
        base_ops = set(cosmos.OPS)                                     # the kernel's own table before language()
        with solver.language():
            w = c['witnesses'][0]
            with solver.ab_ctx():
                ex = lambda p, x: cosmos.execute(KT.expand(p), x, {})        # noqa: E731
                hr = lambda name: cosmos.HIGHER[name][4]                     # noqa: E731
                higher = set(cosmos.HIGHER); steps = KT.cut(w, higher)
                hkind = {n: cosmos.HIGHER[n][0] for n in higher}
                cvis, chid, cg1, cg2 = KT.concept_cases(spec, c)
                xs = [[x['input'] for x in s] for s in (cvis, chid, cg1, cg2)]
                st = steps[step_i]
                vis, hid, _, _ = KT.step_cases(w, st, xs, ex, hr, higher, (cid, 0, st['path'])) if not is_root else (cvis, chid, None, None)
                fam = {'positional': set(positional.OPS), 'A3 / extras': set(substrates.A3) | set(solver.EXTRAS),
                       'kernel base': base_ops, 'higher-order': higher}
                kids = D.children(steps, step_i)
                names, kinds = [], []
                for j in kids:
                    cst = steps[j]; body = KT.expand(KT.at(w, cst['path']))
                    cv = KT.step_cases(w, cst, xs, ex, hr, higher, (cid, 0, cst['path']))[0]
                    label, nm = KT.keep_step(rei, body, cv)
                    if nm is None:
                        raise RuntimeError('install failed')
                    names.append(nm); kinds.append(label)
            sub = KT.at(w, st['path'])
            rel = [steps[j]['path'][len(st['path']):] for j in kids]
            asm = assemble(sub, rel, names)
            procs = {n for n, k in zip(names, kinds) if k == 'procedure'}
            libs = {n for n, k in zip(names, kinds) if k == 'library'}
            asm_k = KT.expand(asm)
            out.update(size=st['size'], children=len(kids), pieces_library=len(libs), pieces_procedure=len(procs),
                       asm_nodes=KT.nodes(asm), asm_ops=ops_count(asm_k), asm_depth=depth(asm_k))
            ok_rel, why = relevant_expressible(asm, procs, higher)
            out['relevant_ok'] = ok_rel; out['relevant_reason'] = why
            out['procedure_in_body'] = sum(in_body(asm, cp, higher) for cp in calls_at(asm, procs))
            # the live table of a solve: language() + ab_ctx() + named library entries, procedures hidden (relevant on)
            with solver.ab_ctx(), relevant.installed(), rei._named():
                live_ops, live_higher = set(cosmos.OPS), set(cosmos.HIGHER)
            own = KT.ops_in(asm_k) - {'input'} - procs - libs
            absent = {o for o in own if o not in live_ops and o not in live_higher}
            out['ops_absent'] = len(absent)
            out['families'] = dict(collections.Counter(family(o, fam) for o in own))
            out['families_absent'] = dict(collections.Counter(family(o, fam) for o in absent))
            out['library_live'] = all(n in live_ops for n in libs)
            out['procedures_live'] = sum(n in live_ops for n in procs)        # 0 expected: hidden from ordinary search
            try:
                cosmos.size(asm_k); over = depth(asm_k) > cosmos.MAX_DEPTH
            except ValueError:
                over = True
            out['over_kernel_cap'] = bool(over)
            out['bodies'] = len(bodies(asm_k, higher))
            out['body_over_pool'] = body_over_pool(asm_k, hkind, procs | libs)
            with solver.ab_ctx(), rei._named():                                   # procedures installed (not hidden) to run it
                out['kernel_fits'] = S.ok({'program': asm_k, 'ok': lambda cs: all(cosmos.dump(cosmos.execute(asm_k, x['input'], {})) == cosmos.dump(x['output']) for x in cs)}, vis + hid)
                # bare enumerator: only the assembled program's operators and the pieces
                need_ops = (KT.ops_in(asm_k) - {'input'}) & set(cosmos.OPS)
                need_higher = (KT.ops_in(asm_k) - {'input'}) & set(cosmos.HIGHER)
                saved_o, saved_h = dict(cosmos.OPS), dict(cosmos.HIGHER)
                import contextlib

                @contextlib.contextmanager
                def swap(full):                                           # a piece's body: the full OPS and HIGHER
                    cur, curh = dict(cosmos.OPS), dict(cosmos.HIGHER)
                    cosmos.OPS.clear(); cosmos.OPS.update(full); cosmos.HIGHER.clear(); cosmos.HIGHER.update(saved_h)
                    try:
                        yield
                    finally:
                        cosmos.OPS.clear(); cosmos.OPS.update(cur); cosmos.HIGHER.clear(); cosmos.HIGHER.update(curh)
                try:
                    cosmos.OPS.clear(); cosmos.OPS.update(restricted_ops(need_ops, saved_o, libs, swap))
                    cosmos.HIGHER.clear(); cosmos.HIGHER.update({n: saved_h[n] for n in need_higher})
                    m = W.Meter()
                    with W.work_mode(m):
                        e = search.Enumerator({'t': {'train': [x['input'] for x in vis], 'probe': [x['input'] for x in vis]}}, [])
                        e.run(0.0); e.run(secs)
                        p = next((t['program'] for t in e.trials if solver._fits(t['program'], vis)), None)
                    out['bare_found'] = p is not None
                    out['bare_right'] = bool(p is not None and solver._fits(p, hid))
                    out['bare_work'] = round(m.units() / W.SCALE, 3)
                    out['bare_level'] = max((lv for lv, items in e.levels['t'].items() if items), default=0)
                finally:
                    cosmos.OPS.clear(); cosmos.OPS.update(saved_o); cosmos.HIGHER.clear(); cosmos.HIGHER.update(saved_h)
        out['class'] = classify(out)
    except Exception as e:  # noqa: BLE001
        out['error'] = error_label(e)
    return out


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in Path(a.steps).read_text(encoding='utf-8').splitlines() if l.strip()]
    sel = []
    for s in rows:
        cls = D.classify({'S60': s['S60'].get('kept', False), 'W10': s['W10'].get('kept', False), 'W60': s['W60'].get('kept', False),
                          'has_children': s['children'] - s['children_bare'] > 0})
        if cls == 'not built from given pieces':
            sel.append((a.material, s['id'], s['step'], s['is_root'], a.secs))
    if a.material == 'toys':                                     # smoke: every toy step with children, roots included
        concepts, _ = KT.load('toys'); sel = []
        from exnihilo import cosmos  # noqa: F401
        for c in concepts:
            st = KT.cut(c['witnesses'][0], {'h_map', 'h_filter'})
            sel += [(a.material, c['id'], i, i == len(st) - 1, a.secs) for i in range(len(st)) if D.children(st, i)]
    res = KT._pool(job, sel, a.workers)
    res.sort(key=lambda r: (r['id'], r['step']))
    (out / 'diag2.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in res), encoding='utf-8')
    cmd_summary(a)


def summarize(res):
    s = {'steps': len(res), 'errors': dict(collections.Counter(r['error'] for r in res if 'error' in r))}   # type, key, file:line
    for g, sel in (('inner', lambda r: not r['is_root']), ('roots', lambda r: r['is_root'])):
        rs = [r for r in res if sel(r) and 'error' not in r]
        s[g] = {'n': len(rs), 'class': dict(collections.Counter(r['class'] for r in rs)),
                'asm_ops': dict(sorted(collections.Counter(r['asm_ops'] for r in rs).items())),
                'asm_nodes': dict(sorted(collections.Counter(r['asm_nodes'] for r in rs).items())),
                'asm_depth': dict(sorted(collections.Counter(r['asm_depth'] for r in rs).items())),
                'with_procedure': sum(r['pieces_procedure'] > 0 for r in rs),
                'relevant_reason': dict(collections.Counter(r['relevant_reason'] for r in rs)),
                'procedure_in_body': sum(r['procedure_in_body'] > 0 for r in rs),
                'procedures_live': sum(r['procedures_live'] for r in rs), 'library_live_all': sum(r['library_live'] for r in rs),
                'ops_absent_steps': sum(r['ops_absent'] > 0 for r in rs),
                'families_absent': dict(sum((collections.Counter(r['families_absent']) for r in rs), collections.Counter())),
                'families': dict(sum((collections.Counter(r['families']) for r in rs), collections.Counter())),
                'over_kernel_cap': sum(r['over_kernel_cap'] for r in rs), 'body_over_pool': sum(r['body_over_pool'] for r in rs),
                'kernel_fits': sum(r['kernel_fits'] for r in rs), 'bare_found': sum(r['bare_found'] for r in rs),
                'bare_right': sum(r['bare_right'] for r in rs),
                'bare_found_work': sorted(r['bare_work'] for r in rs if r['bare_found']),
                'bare_level_when_not_found': dict(sorted(collections.Counter(r['bare_level'] for r in rs if not r['bare_found']).items())),
                'class_by_asm_ops': {k: dict(sorted(collections.Counter(r['asm_ops'] for r in rs if r['class'] == k).items()))
                                     for k in sorted({r['class'] for r in rs})}}
    return s


def cmd_summary(a):
    out = Path(a.out)
    res = [json.loads(l) for l in (out / 'diag2.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    s = summarize(res)
    (out / 'diag2-summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    if s['errors']:
        print('harness fault: step errors'); sys.exit(2)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--steps', default=str(HERE / 'results' / 'diag1' / 'steps.jsonl'))
    r.add_argument('--workers', type=int, default=1); r.add_argument('--secs', type=float, default=SECS)
    s = sub.add_parser('summary'); s.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    {'run': cmd_run, 'summary': cmd_summary}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
