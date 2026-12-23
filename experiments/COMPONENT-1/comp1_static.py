"""COMPONENT-1 stage 1 (PLAN.md; static, no lesson solved; reads witnesses, so it runs on Verda). Kill condition 1: are the
17 reachable steps (LESSONS-3 COMPONENT.md: kept pieces, no constant of 10 or more, at most 4 operators with pieces and
constants as one node) inside the piece-first search's space within its budget?

Per step: the subtree assembled from the children SEEDED+H kept (LESSONS-3's trace), each a piece (diagnosis 6's
assemble). INSIDE if every node outside the pieces is a first-order operator of the live table or a higher-order operator
whose body is exactly a piece, every constant is a digit 0 to 9 (one enumerator node), and the assembled size is at most
the size the piece-first search completes within its cap on the step's visible cases (pieces installed as the witness's
own subtrees). Also reported: whether the search found a program, and whether it is exact on the step's hidden cases.

Output: ids, flags and counts; targets.json (id, step) for stage 2's kill condition 2. Exits non-zero, with
NO MEASUREMENT, if any step lacks its measurement, and with KILLED if fewer than 12 of the 17 are inside.

  python comp1_static.py run --material DIR --out DIR [--workers N] [--first]
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SL = HERE.parent / 'SMALLER-LESSONS'; L2 = HERE.parent / 'LESSONS-2'; L3D = HERE.parent / 'LESSONS-3'
for _p in (SL, L2, L3D, HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import diag2 as D2  # noqa: E402
import diag6 as D6  # noqa: E402
import killtest as KT  # noqa: E402

NEEDED = 12


def grammar_size(asm, first_order, higher):
    """(inside the grammar, size in enumerator nodes) of an assembled program: pieces one node each; a digit constant
    0 to 9 one node; any other constant or operator outside the grammar -> not inside."""
    size = 0
    for path, q in D6.walk(asm):
        n = q[0]
        if n == 'input':
            continue
        if n == D6.PIECE:
            size += 1; continue
        if n == 'lit':
            v = q[1]
            if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 9:
                return False, None
            size += 1; continue
        if n in higher:
            body = q[1]
            if not (isinstance(body, list) and body and body[0] == D6.PIECE):
                return False, None
            size += 1; continue
        if n not in first_order:
            return False, None
        size += 1
    return True, size


def select17(diag6_rows, trace_rows, diag5_rows):
    want = {(r['id'], r['step']) for r in diag6_rows if r['group'] != 'built' and r['kept_children'] > 0
            and r['const_ge10'] == 0 and r['ops_const_one'] <= 4}
    return [x for x in D6.select(trace_rows, diag5_rows) if (x[0], x[1]) in want and x[2] != 'built']


def job(args):
    spec, cid, i, group, status = args
    from rei import lessons as LS, solver, work as W
    from exnihilo import cosmos
    out = {'id': cid, 'step': i, 'group': group}
    try:
        concepts, _ = KT.load(spec); c = next(x for x in concepts if x['id'] == cid)
        solver.Rei(mode='single-shot')
        with solver.language(), solver.ab_ctx():
            higher = dict(cosmos.HIGHER)
            w = c['witnesses'][0]; steps = KT.cut(w, set(higher)); st = steps[i]
            ex = lambda p, x: cosmos.execute(KT.expand(p), x, {})        # noqa: E731
            hr = lambda name: cosmos.HIGHER[name][4]                     # noqa: E731
            cvis, chid, cg1, cg2 = KT.concept_cases(spec, c)
            xs = [[x['input'] for x in s] for s in (cvis, chid, cg1, cg2)]
            root = i == len(steps) - 1
            vis, hid = (cvis, chid) if root else KT.step_cases(w, st, xs, ex, hr, set(higher), (cid, 0, st['path']))[:2]
            asm, kept = D6.assemble(w, steps, i, status)
            rei = object.__new__(solver.Rei)
            rei.library, rei.abstraction, rei.ctx, rei.learned_procedures, rei.procedures = [], 'named', None, {}, {}
            names = {}
            for j in kept:
                body = KT.expand(KT.at(w, steps[j]['path']))
                cv = cvis if j == len(steps) - 1 else KT.step_cases(w, steps[j], xs, ex, hr, set(higher), (cid, 0, steps[j]['path']))[0]
                label, nm = LS.keep_step(rei, body, cv)
                if nm is None:
                    raise RuntimeError('piece not stored')
                names[j] = nm
            m = W.Meter()
            with W.work_mode(m), rei._named():
                table = LS.live_first_order(set(names.values()))
                inside, size = grammar_size(asm, set(table) - set(names.values()), higher)
                p, done, cnt = LS.piece_first(vis, set(names.values()), table, m, higher=higher)
                exact = bool(p is not None and solver._fits(p, hid))
            out.update(kept_children=len(kept), grammar_ok=inside, size=size, level_done=done, candidates=cnt,
                       work=round(m.units() / W.SCALE, 3), found=p is not None, exact=exact,
                       inside=bool(inside and size is not None and size <= done))
    except Exception as e:  # noqa: BLE001
        out['error'] = D2.error_label(e)
    return out


def toy_selection(material):
    """Smoke only: toy T4's loop step with its body kept (the builder's toys have no trace or diagnosis rows)."""
    x = ['input']; w = ['sum', ['h_map', ['add', ['d_mul', x, x], ['d_k1', x]], ['delta', x]]]
    steps = KT.cut(w, {'h_map', 'h_filter'}); paths = [s['path'] for s in steps]
    return [('T4', paths.index((1,)), 'not_found', {paths.index((1, 1)): 'kept'})]


def measured(r):
    return 'error' not in r and 'inside' in r


def summarize(rows):
    C = collections.Counter
    s = {'steps': len(rows), 'errors': dict(C(r['error'] for r in rows if 'error' in r))}
    missing = [f"{r['id']}:{r['step']}" for r in rows if not measured(r)]
    if missing or not rows:
        s.update(status='NO MEASUREMENT', missing=missing); return s
    s.update(status='measured', inside=sum(r['inside'] for r in rows), grammar_ok=sum(r['grammar_ok'] for r in rows),
             found=sum(r['found'] for r in rows), exact=sum(r['exact'] for r in rows),
             size=dict(sorted(C(r['size'] for r in rows if r['size'] is not None).items())),
             level_done=dict(sorted(C(r['level_done'] for r in rows).items())),
             work=sorted(r['work'] for r in rows), by_group=dict(C(f"{r['group']}:{'inside' if r['inside'] else 'outside'}" for r in rows)))
    s['kill1'] = 'KILLED' if s['inside'] < NEEDED else 'PASSED'
    return s


def write_outputs(out, rows):
    """cmd_run's writing: the rows, the targets for stage 2, the summary (printed as one line too)."""
    rows.sort(key=lambda r: (r['id'], r['step']))
    (out / 'static.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    (out / 'targets.json').write_text(json.dumps([{'id': r['id'], 'step': r['step']} for r in rows]), encoding='utf-8')
    s = summarize(rows)
    (out / 'static-summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    return s


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rd = lambda p: [json.loads(l) for l in Path(p).read_text(encoding='utf-8').splitlines() if l.strip()]  # noqa: E731
    sel = toy_selection(a.material) if a.toy else select17(rd(a.diag6), rd(a.trace), rd(a.diag5))
    if a.first:
        sel = sel[:1]
    rows = KT._pool(job, [(a.material, cid, i, g, st) for cid, i, g, st in sel], a.workers)
    s = write_outputs(out, rows)
    if s['errors'] or s['status'] != 'measured':
        print('harness fault or no measurement: ' + s['status']); sys.exit(2)
    if a.toy:
        return
    if not a.first and len(sel) != 17:
        print(f'harness fault: {len(sel)} steps selected, 17 expected'); sys.exit(2)
    if not a.first and s['kill1'] == 'KILLED':
        print('KILLED by condition 1: stage 2 does not run'); sys.exit(3)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1); r.add_argument('--first', action='store_true')
    r.add_argument('--toy', action='store_true', help='smoke: the builder toy T4 (its loop step, body kept)')
    r.add_argument('--diag6', default=str(L3D / 'results' / 'diag6' / 'diag6.jsonl'))
    r.add_argument('--trace', default=str(L3D / 'results' / 'trace' / 'trace.jsonl'))
    r.add_argument('--diag5', default=str(L3D / 'results' / 'diag5' / 'diag5.jsonl'))
    a = ap.parse_args(argv)
    {'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
