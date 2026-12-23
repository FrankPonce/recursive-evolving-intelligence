"""LESSONS-3 diagnosis 6 (ROUTE.md; descriptive, static, the 80 are spent). No lesson is solved. For each step of interest
the witness subtree is assembled from the step's kept children: a child that SEEDED+H kept, by LESSONS-3's trace, becomes
one opaque piece. The assembled program is then measured:

  bodies     every higher-order node: is its body exactly a kept piece, a body containing a kept piece plus more, or a body
             without a piece; and does the operator's body receive more than the element (an index, a window, an
             accumulator: positional / fold / scan families) -> the three classes ROUTE.md's kill condition 1 needs
  constants  constants of 10 or more (built from several kernel nodes), and constants the enumerator has no operator for
  size       operator nodes once kept pieces count as one node (constants as the kernel builds them, and as one node),
             with the step's input and output kinds
  level      the level BIDIR's forward enumeration reaches in its real share of a 10 s solve (FORWARD x BIDIR of 10 s,
             work units) on the step's visible inputs, with the full table and the step's children installed as pieces
             (witness subtrees stand in for SEEDED+H's kept programs): Python enumerator with the step's procedure pieces
             seeded (SEEDED's path), and the native enumerator without seeds (the default path) when it is eligible
  operands   for each operator of the assembled program, the input kinds it takes (for the element steps on rows)

Steps: the 33 misses of ROUTE.md (19 not-found first failures, 14 gate-rejected steps diagnosis 5 built with no case set),
the 11 of those that are element steps on rows reported apart, and for comparison every step SEEDED+H kept.

Output: ids, flags, counts and operator classes only. Errors are counted; a step without its measurement makes the summary
NO MEASUREMENT and the run exit non-zero.

  python diag6.py run --material DIR --out DIR [--workers N] [--first]
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SL = HERE.parent / 'SMALLER-LESSONS'; L2 = HERE.parent / 'LESSONS-2'
for _p in (SL, L2, HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import diag as D  # noqa: E402
import diag2 as D2  # noqa: E402
import killtest as KT  # noqa: E402
import trace2 as T2  # noqa: E402

PIECE = '__piece__'
CONTEXT_FAMILIES = ('positional', 'fold', 'scan', 'special')


# ---- pure parts -----------------------------------------------------------------------------------------------------------
def kept_status(trace_row):
    """{step index: 'kept' | 'failed' | 'bare' | 'skip'} from a trace row (repeats and same-as-kept follow the trace)."""
    out = {}
    for t in trace_row['trace']:
        if t.get('skip') == 'bare':
            out[t['i']] = 'bare'
        elif t.get('skip') in ('repeat', 'same as kept'):
            out[t['i']] = 'kept-repeat'
        elif t.get('skip'):
            out[t['i']] = 'skip'
        else:
            out[t['i']] = 'kept' if t.get('kept') else 'failed'
    return out


def assemble(w, steps, i, status):
    """The step's subtree with each nearest child that was kept replaced by [PIECE, child index]. Also returns the kept
    children's indices. A repeat or same-as-kept child counts as kept (its piece exists)."""
    st = steps[i]; sub = KT.at(w, st['path']); kept = []
    for j in D.children(steps, i):
        if status.get(j) in ('kept', 'kept-repeat'):
            rel = steps[j]['path'][len(st['path']):]
            sub = _replace(sub, rel, [PIECE, j]); kept.append(j)
    return sub, kept


def _replace(p, path, q):
    if not path:
        return q
    out = list(p); out[path[0]] = _replace(p[path[0]], path[1:], q)
    return out


def walk(p, path=()):
    if isinstance(p, list) and p and isinstance(p[0], str):
        yield path, p
        if p[0] in (PIECE, 'lit'):
            return
        for k, c in enumerate(p[1:], start=1):
            yield from walk(c, path + (k,))


def family(name, fams):
    for f, names in fams.items():
        if name in names:
            return f
    return 'other'


def bodies(asm, fams, higher):
    """Per higher-order node: (family, class) with class in exact_piece / contains_piece / no_piece."""
    out = []
    for path, q in walk(asm):
        if q[0] in higher:
            body = q[1]
            if isinstance(body, list) and body and body[0] == PIECE:
                cls = 'exact_piece'
            elif any(n[0] == PIECE for _, n in walk(body)):
                cls = 'contains_piece'
            else:
                cls = 'no_piece'
            out.append((family(q[0], fams), cls))
    return out


def constants(asm, ops):
    """(constants of 10 or more in absolute value, constants the enumerator has no operator for: not an integer)."""
    big = lacking = 0
    for _, q in walk(asm):
        if q[0] == 'lit':
            v = q[1]
            if isinstance(v, bool) or not isinstance(v, int):
                lacking += 1
            elif abs(v) >= 10:
                big += 1
        elif q[0].startswith('d_kt') and q[0] not in ops:
            lacking += 1
    return big, lacking


def op_nodes(asm, expand=None):
    """Operator nodes: pieces count as one, ['input'] as none; constants as the kernel builds them if expand is given,
    else as one node."""
    n = 0
    for _, q in walk(asm):
        if q[0] == 'input':
            continue
        if q[0] == 'lit' and expand is not None:
            n += sum(1 for _, r in walk(expand(q)) if r[0] != 'input')
            continue
        n += 1
    return n


# ---- the job --------------------------------------------------------------------------------------------------------------
def job(args):
    spec, cid, i, group, status = args
    from rei import seeds, seqtypes as ST, solver, taught, work as W
    from exnihilo import cosmos, folds, numeric, positional, search, substrates, typed
    out = {'id': cid, 'step': i, 'group': group}
    try:
        concepts, _ = KT.load(spec); c = next(x for x in concepts if x['id'] == cid)
        solver.Rei(mode='single-shot')                              # language() needs the memory corpus built first
        with solver.language(), solver.ab_ctx():
            higher = set(cosmos.HIGHER); ops = set(cosmos.OPS)
            fams = {'plain': set(substrates.HIGHER_OPS), 'row': set(typed.SPECS), 'positional': set(positional.HIGHER),
                    'fold': set(folds.SPECS), 'numeric': set(numeric.HIGHER)}
            fams['scan'] = {n for n in higher if 'scan' in n} - fams['positional']
            w = c['witnesses'][0]; steps = KT.cut(w, higher); st = steps[i]
            ex = lambda p, x: cosmos.execute(KT.expand(p), x, {})        # noqa: E731
            hr = lambda name: cosmos.HIGHER[name][4]                     # noqa: E731
            cvis, chid, cg1, cg2 = KT.concept_cases(spec, c)
            xs = [[x['input'] for x in s] for s in (cvis, chid, cg1, cg2)]
            root = i == len(steps) - 1
            vis = cvis if root else KT.step_cases(w, st, xs, ex, hr, higher, (cid, 0, st['path']))[0]
            asm, kept = assemble(w, steps, i, status)
            out.update(kind=st['kind'], size=st['size'], kept_children=len(kept), **dict(zip(('in', 'out'), D.io_kind(vis))))
            out['bodies'] = [list(b) for b in bodies(asm, fams, higher)]
            out['const_ge10'], out['const_lacking'] = constants(asm, ops)
            out['ops_const_one'] = op_nodes(asm)
            out['ops_kernel'] = op_nodes(asm, expand=lambda q: KT.expand(q))
            used = {q[0] for _, q in walk(asm)} - {'input', 'lit', PIECE}
            out['operand_kinds'] = dict(collections.Counter(
                k for n in used for k in ((cosmos.OPS[n][0]) if n in cosmos.OPS else (('fn:' + cosmos.HIGHER[n][0],) + tuple(cosmos.HIGHER[n][2])) if n in cosmos.HIGHER else ('unknown',))))
            out['operator_families'] = dict(collections.Counter(
                family(n, fams) if n in higher else ('first-order' if n in cosmos.OPS else 'other') for n in used))
            # the level the forward enumeration reaches in its share of a 10 s solve, the children installed as pieces
            rei = object.__new__(solver.Rei)
            rei.library, rei.abstraction, rei.ctx, rei.learned_procedures, rei.procedures = [], 'named', None, {}, {}
            procs = set()
            for j in kept:
                body = KT.expand(KT.at(w, steps[j]['path']))
                cv = cvis if j == len(steps) - 1 else KT.step_cases(w, steps[j], xs, ex, hr, higher, (cid, 0, steps[j]['path']))[0]
                from rei import lessons as LS
                label, nm = LS.keep_step(rei, body, cv)
                if label == 'procedure':
                    procs.add(nm)
            share = solver.FORWARD * solver.BIDIR * 10.0
            out['forward_share_s'] = round(share, 3)
            try:
                ti = ST.fmt_type(ST.infer_types(vis)[0])
            except Exception:  # noqa: BLE001
                ti = None
            sl = [(n, ['input']) for n in sorted(procs) if ti is not None and rei.learned_procedures[n]['types']['in'] == ti]
            levels = {}
            for path_name in ('python_seeded', 'native'):
                m = W.Meter()
                try:
                    with W.work_mode(m), taught.visible(procs), rei._named():
                        xv = [x['input'] for x in vis]
                        if path_name == 'python_seeded':
                            with seeds.seeded(sl):
                                e = search.Enumerator({'t': {'train': xv, 'probe': xv}}); seeds.apply(e)
                        else:
                            E = solver.BIDIR_ENUMERATOR
                            if E is None or not getattr(E, 'eligible', lambda: True)():
                                levels[path_name] = None; continue
                            e = E({'t': {'train': xv, 'probe': xv}})
                        e.run(0.0); done = e.run(share)
                    levels[path_name] = done
                except Exception as ex2:  # noqa: BLE001
                    levels[path_name] = None; out.setdefault('level_errors', []).append(D2.error_label(ex2))
            out['level_reached'] = levels
            out['seeded'] = len(sl)
    except Exception as e:  # noqa: BLE001
        out['error'] = D2.error_label(e)
    return out


def select(trace_rows, diag5_rows):
    """(id, step, group, status) for: the 19 not-found first failures, the 14 gate-rejected steps diagnosis 5 never
    built, and every step SEEDED+H kept (comparison)."""
    d5 = {r['id']: r for r in diag5_rows}
    out = []
    for r in trace_rows:
        if r['arm'] != 'SEEDED+H':
            continue
        status = kept_status(r)
        if not r['acquired']:
            cls, t = T2.first_failure(r)
            if cls == 'not found in the work budget':
                out.append((r['id'], t['i'], 'not_found', status))
            elif cls == 'found, rejected by the gate':
                d = d5.get(r['id'], {})
                built = d.get('reach', {}).get('any_exact') or any(v.get('exact') for v in d.get('direct', {}).values())
                if not built:
                    grp = 'unreached_element_rows' if t['kind'] == 'element' and t.get('in') in ('list', 'nested', 'list-of-lists') else 'unreached'
                    out.append((r['id'], t['i'], grp, status))
        for t in r['trace']:
            if 'skip' not in t and t.get('kept'):
                out.append((r['id'], t['i'], 'built', status))
    return out


def measured(r):
    return 'error' not in r and all(k in r for k in ('bodies', 'ops_kernel', 'level_reached'))


def summarize(rows):
    C = collections.Counter
    s = {'steps': len(rows), 'errors': dict(C(r['error'] for r in rows if 'error' in r)),
         'level_errors': sum(len(r.get('level_errors', [])) for r in rows)}
    missing = [f"{r['id']}:{r['step']}" for r in rows if not measured(r)]
    s['status'] = 'NO MEASUREMENT' if missing or not rows else 'measured'
    s['missing'] = missing[:20]
    groups = {'the 33': lambda r: r['group'] in ('not_found', 'unreached', 'unreached_element_rows'),
              'not_found': lambda r: r['group'] == 'not_found',
              'unreached (all 14)': lambda r: r['group'] in ('unreached', 'unreached_element_rows'),
              'element steps on rows (of the 14)': lambda r: r['group'] == 'unreached_element_rows',
              'built (comparison)': lambda r: r['group'] == 'built'}
    for g, sel in groups.items():
        rs = [r for r in rows if sel(r) and measured(r)]
        b = [tuple(x) for r in rs for x in r['bodies']]
        s[g] = {
            'n': len(rs),
            'steps_with_body_exact_piece_element_only': sum(any(f not in CONTEXT_FAMILIES and c == 'exact_piece' for f, c in map(tuple, r['bodies'])) for r in rs),
            'steps_with_body_contains_piece': sum(any(c == 'contains_piece' for _, c in map(tuple, r['bodies'])) for r in rs),
            'steps_with_body_needing_outside_value': sum(any(f in CONTEXT_FAMILIES for f, _ in map(tuple, r['bodies'])) for r in rs),
            'steps_with_body_exact_piece_any_family': sum(any(c == 'exact_piece' for _, c in map(tuple, r['bodies'])) for r in rs),
            'steps_with_any_higher_order': sum(bool(r['bodies']) for r in rs),
            'body_classes': dict(C(f'{f}:{c}' for f, c in b)),
            'steps_with_const_ge10': sum(r['const_ge10'] > 0 for r in rs),
            'steps_with_const_lacking': sum(r['const_lacking'] > 0 for r in rs),
            'ops_kernel': dict(sorted(C(r['ops_kernel'] for r in rs).items())),
            'ops_const_one': dict(sorted(C(r['ops_const_one'] for r in rs).items())),
            'io': dict(C(f"{r.get('in')}->{r.get('out')}" for r in rs)),
            'level_python_seeded': dict(sorted(C(str(r['level_reached'].get('python_seeded')) for r in rs).items())),
            'level_native': dict(sorted(C(str(r['level_reached'].get('native')) for r in rs).items())),
            'ops_within_level_python': sum(r['level_reached'].get('python_seeded') is not None and r['ops_kernel'] <= r['level_reached']['python_seeded'] for r in rs),
            'operand_kinds': dict(sum((C(r['operand_kinds']) for r in rs), C())),
            'operator_families': dict(sum((C(r['operator_families']) for r in rs), C()))}
    return s


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tr = [json.loads(l) for l in Path(a.trace).read_text(encoding='utf-8').splitlines() if l.strip()]
    d5 = [json.loads(l) for l in Path(a.diag5).read_text(encoding='utf-8').splitlines() if l.strip()]
    sel = select(tr, d5)
    if a.first:
        sel = [x for x in sel if x[2] != 'built'][:1]
    rows = KT._pool(job, [(a.material, cid, i, g, st) for cid, i, g, st in sel], a.workers)
    rows.sort(key=lambda r: (r['group'], r['id'], r['step']))
    (out / 'diag6.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    s = summarize(rows)
    (out / 'diag6-summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    if s['errors'] or s['status'] != 'measured':
        print('harness fault or no measurement: ' + s['status']); sys.exit(2)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1); r.add_argument('--first', action='store_true')
    r.add_argument('--trace', default=str(HERE / 'results' / 'trace' / 'trace.jsonl'))
    r.add_argument('--diag5', default=str(HERE / 'results' / 'diag5' / 'diag5.jsonl'))
    a = ap.parse_args(argv)
    {'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
