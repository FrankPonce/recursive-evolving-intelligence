"""SMALLER-LESSONS diagnosis (DIAGNOSIS.md; descriptive, after the frozen kill test, which stays as it is). Why do small
inner steps fail at 10 s? Phase 1 replays run 1's chain for every concept with the frozen killtest.py functions (same cut,
seeds, cases, budgets and gate) and records each step's outcome. Phase 2 solves every non-skipped step that was NOT kept,
in a fresh process each, in three more cells of a 2 x 2:

  S10  pieces as run 1 left them, work 10 s     (the replay itself)
  S60  pieces as run 1 left them, work 60 s
  W10  run 1's pieces plus every child step installed as a correct piece from the witness, work 10 s
  W60  the same, work 60 s

Rows hold ids, flags and counts only: never a program, an input, an output or concept text. Programs and cases pass
between processes in memory only.

  python diag.py run --material toys|DIR --out DIR [--workers N] [--lo 10] [--hi 60]
  python diag.py summary --out DIR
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
import killtest as KT  # noqa: E402

LO, HI = 10.0, 60.0
if os.environ.get('SMOKE') == '1':
    LO, HI = 1.0, 2.0
CELLS = ('S10', 'S60', 'W10', 'W60')


# ---- pure helpers ------------------------------------------------------------------------------------------------------
def children(steps, i):
    """Indices of the nearest steps strictly inside step i (any scope): descendants with no other step between."""
    P = steps[i]['path']
    below = [j for j, s in enumerate(steps) if len(s['path']) > len(P) and s['path'][:len(P)] == P]
    return [j for j in below if not any(k != j and len(steps[k]['path']) < len(steps[j]['path'])
                                        and steps[j]['path'][:len(steps[k]['path'])] == steps[k]['path'] for k in below)]


def big_constant(p, limit=10):
    """True if a direct argument of p is ['lit', n] with |n| >= limit (the kernel builds it from several nodes)."""
    return any(isinstance(c, list) and c and c[0] == 'lit' and abs(int(c[1])) >= limit for c in p[1:])


def kind(v):
    if isinstance(v, bool):
        return 'bool'
    if isinstance(v, (int, float)):
        return 'number'
    if isinstance(v, list):
        if all(isinstance(e, (int, float)) and not isinstance(e, bool) for e in v):
            return 'list'
        if all(isinstance(e, list) and all(not isinstance(f, list) for f in e) for e in v):
            return 'list-of-lists'
        return 'nested'
    return 'other'


def io_kind(cases):
    ins = sorted({kind(c['input']) for c in cases}); outs = sorted({kind(c['output']) for c in cases})
    return '|'.join(ins), '|'.join(outs)


def classify(c):
    """DIAGNOSIS.md's reading, in order, for a step not kept in S10. c: {cell: kept bool}; has_children: bool."""
    if c['S60']:
        return 'budget'
    if not c['has_children']:
        return 'no children, not built at 60 s'
    if c['W10']:
        return 'missing piece'
    if c['W60']:
        return 'missing piece and budget'
    return 'not built from given pieces'


# ---- phase 1: replay -------------------------------------------------------------------------------------------------
def replay(args):
    """run 1's chain for one concept, step for step as killtest.job does it. Returns (row, jobs): row has the replay's
    counts (to compare with run 1) and the bare-skip constant counter; jobs are the phase-2 cell jobs (in memory)."""
    spec, cid, lo, hi = args
    S = KT._stones()
    from rei import solver, taught
    from exnihilo import cosmos
    concepts, _ = KT.load(spec); c = next(x for x in concepts if x['id'] == cid)
    row = {'id': cid, 'set': c.get('set')}; jobs = []
    try:
        rei = solver.Rei(mode='single-shot')
        S._install_cap_log(); S.CAP_LOG.clear()                          # as in killtest.job (logging only)
        with solver.language():
            w = c['witnesses'][0]
            with solver.ab_ctx():
                ex = lambda p, x: cosmos.execute(KT.expand(p), x, {})        # noqa: E731
                hr = lambda name: cosmos.HIGHER[name][4]                     # noqa: E731
                higher = set(cosmos.HIGHER); steps = KT.cut(w, higher)
                cvis, chid, cg1, cg2 = KT.concept_cases(spec, c)
                xs = [[x['input'] for x in s] for s in (cvis, chid, cg1, cg2)]
                prepared = [(st, KT.step_cases(w, st, xs, ex, hr, higher, (cid, 0, st['path']))) for st in steps]
            cnt = collections.Counter(); kept_names = set(); kept_out = {}; taught_subtrees = set(); kept_keys = set()
            status = {}
            for i, (st, (vis, hid, g1, g2)) in enumerate(prepared):
                last = i == len(prepared) - 1
                sub = KT.at(w, st['path']); key = KT._dump(sub)
                if last:
                    vis, hid, g1, g2 = cvis, chid, cg1, cg2
                elif key in taught_subtrees:
                    cnt['skip_repeat'] += 1; status[i] = 'repeat'; continue
                elif KT.is_bare(sub):
                    cnt['skip_bare'] += 1; cnt['skip_bare_big_constant'] += int(big_constant(sub)); status[i] = 'bare'; continue
                elif len(vis) < KT.MIN_VIS:
                    cnt['skip_few_cases'] += 1; status[i] = 'skip'; continue
                elif all(KT._dump(x['input']) == KT._dump(x['output']) for x in vis):
                    cnt['skip_identity'] += 1; status[i] = 'skip'; continue
                elif kept_out.get((st['scope'] == (), KT._dump([x['output'] for x in vis]))):
                    cnt['skip_same_as_kept'] += 1; status[i] = 'skip'; continue
                taught_subtrees.add(key)
                cnt[f"taught_{st['kind']}"] += 1
                snap = (list(rei.library), taught.dump_state(rei))              # the pieces held when this step is asked
                try:
                    p, rec, spent, cases = KT.learn(rei, S, vis, hid, g1, g2, lo, lo / 2)
                except Exception:  # noqa: BLE001
                    p, rec, cases = None, {'found': False, 'gate_pass': False, 'hidden_exact': False}, vis
                kept = False
                if p is not None:
                    label, name = KT.keep_step(rei, p, cases)
                    if name is not None:
                        kept = True; kept_names.add(name); kept_keys.add(key)
                        kept_out[(st['scope'] == (), KT._dump([x['output'] for x in vis]))] = True
                        cnt[f"kept_{st['kind']}"] += 1
                status[i] = 'kept' if kept else 'failed'
                if not kept:
                    ch = children(steps, i)
                    kids = []
                    for j in ch:                                                # correct pieces from the witness
                        cst, (cv, _, _, _) = prepared[j]
                        if len(cv) >= 1:
                            kids.append((KT.expand(KT.at(w, cst['path'])), cv))
                    ik, ok_ = io_kind(vis)
                    meta = {'id': cid, 'set': c.get('set'), 'step': i, 'is_root': last, 'kind': st['kind'],
                            'in_body': st['scope'] != (), 'size': st['size'], 'depth': len(st['path']),
                            'in': ik, 'out': ok_, 'children': len(ch),
                            'children_bare': sum(status.get(j) == 'bare' for j in ch),
                            'children_kept': sum(KT._dump(KT.at(w, steps[j]['path'])) in kept_keys for j in ch),
                            'S10': {'found': rec['found'], 'kept': False, 'right': bool(rec['hidden_exact']),
                                    'gate_rejected': bool(rec['found'] and not rec['gate_pass'])}}
                    jobs.append((meta, snap, kids, (vis, hid, g1, g2), lo, hi))
            row.update({k: cnt.get(k, 0) for k in ('taught_outer', 'taught_element', 'kept_outer', 'kept_element', 'skip_repeat',
                                                    'skip_bare', 'skip_bare_big_constant', 'skip_few_cases', 'skip_identity',
                                                    'skip_same_as_kept')})
    except Exception as e:  # noqa: BLE001
        row['error'] = type(e).__name__
    return row, jobs


# ---- phase 2: the cells ----------------------------------------------------------------------------------------------
def cell(args):
    """One step, one cell, in a fresh process: a Rei holding run 1's pieces (S) or those plus the witness's children
    installed as correct pieces (W), at work lo or hi, through the same gate and relearn (half the work)."""
    meta, snap, kids, (vis, hid, g1, g2), name, secs = args
    S = KT._stones()
    from rei import solver, taught
    out = {'id': meta['id'], 'step': meta['step'], 'cell': name}
    try:
        rei = solver.Rei(mode='single-shot')
        rei.library = list(snap[0])
        if snap[1]:
            taught.load_state(rei, snap[1])
        with solver.language():
            held = {solver.lib_name(e) for e in rei.library} | set(getattr(rei, 'learned_procedures', None) or {})
            installed = failed = 0
            if name.startswith('W'):
                with solver.ab_ctx():
                    for body, cv in kids:
                        label, nm = KT.keep_step(rei, body, cv)
                        if nm is None:
                            failed += 1
                        else:
                            installed += 1; held.add(nm)
            out['installed'] = installed; out['install_failed'] = failed
            p, rec, spent, _ = KT.learn(rei, S, vis, hid, g1, g2, secs, secs / 2)
        out.update(found=rec['found'], kept=bool(rec['gate_pass']), right=bool(rec['gate_pass'] and rec['hidden_exact']),
                   gate_rejected=bool(rec['found'] and not rec['gate_pass']),
                   calls_piece=bool(p is not None and KT.ops_in(p) & held), work=round(spent, 3))
    except Exception as e:  # noqa: BLE001
        out['error'] = type(e).__name__
    return out


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    concepts, _ = KT.load(a.material)
    res = KT._pool(replay, [(a.material, c['id'], a.lo, a.hi) for c in concepts], a.workers)
    rows = sorted((r for r, _ in res), key=lambda r: r['id'])
    jobs = [j for _, js in res for j in js]
    cjobs = []
    if a.inner_only:
        jobs = [j for j in jobs if not j[0]['is_root']]
    for meta, snap, kids, cases, lo, hi in jobs:
        for name, secs, k in (('S60', hi, []), ('W10', lo, kids), ('W60', hi, kids)):
            cjobs.append((meta, snap, k, cases, name, secs))
    cres = KT._pool(cell, cjobs, a.workers)
    by = collections.defaultdict(dict)
    for r in cres:
        by[(r['id'], r['step'])][r['cell']] = r
    steps = []
    for meta, *_ in jobs:
        s = dict(meta); s.update(by[(meta['id'], meta['step'])]); steps.append(s)
    for s in steps:
        for nm in ('S60', 'W10', 'W60'):
            s[nm] = {k: v for k, v in s.get(nm, {}).items() if k not in ('id', 'step', 'cell')}
    (out / 'replay.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    (out / 'steps.jsonl').write_text(''.join(json.dumps(s, sort_keys=True) + '\n' for s in sorted(steps, key=lambda s: (s['id'], s['step']))), encoding='utf-8')
    cmd_summary(a)


def summarize(rows, steps, run1=None):
    s = {'concepts': len(rows), 'replay_errors': sum('error' in r for r in rows),
         'cell_errors': sum('error' in st.get(c, {}) for st in steps for c in ('S60', 'W10', 'W60')),
         'install_failed': sum(st.get(c, {}).get('install_failed', 0) for st in steps for c in ('W10', 'W60')),
         'steps_not_kept': len(steps), 'inner': sum(not st['is_root'] for st in steps), 'roots': sum(st['is_root'] for st in steps),
         'skip_bare': sum(r.get('skip_bare', 0) for r in rows), 'skip_bare_big_constant': sum(r.get('skip_bare_big_constant', 0) for r in rows)}
    if run1 is not None:                         # does the replay reproduce run 1's per-concept counts?
        f = ('taught_outer', 'taught_element', 'kept_outer', 'kept_element', 'skip_bare', 'skip_repeat')
        s['replay_matches_run1'] = sum(all(r.get(k) == run1.get(r['id'], {}).get(k) for k in f) for r in rows)
    for group, sel in (('inner', lambda st: not st['is_root']), ('roots', lambda st: st['is_root'])):
        g = [st for st in steps if sel(st)]
        for st in g:
            st['class'] = classify({'S60': st['S60'].get('kept', False), 'W10': st['W10'].get('kept', False),
                                    'W60': st['W60'].get('kept', False), 'has_children': st['children'] - st['children_bare'] > 0})
        s[group] = {'n': len(g), 'class': dict(collections.Counter(st['class'] for st in g)),
                    'cells_kept': {c: sum(st[c].get('kept', False) for st in g) for c in ('S60', 'W10', 'W60')},
                    'cells_found': {c: sum(st[c].get('found', False) for st in g) for c in ('S60', 'W10', 'W60')},
                    'cells_wrong_kept': {c: sum(st[c].get('kept', False) and not st[c].get('right', False) for st in g) for c in ('S60', 'W10', 'W60')},
                    'cells_gate_rejected': {c: sum(st[c].get('gate_rejected', False) for st in g) for c in ('S60', 'W10', 'W60')},
                    'cells_calls_piece': {c: sum(st[c].get('calls_piece', False) for st in g) for c in ('S60', 'W10', 'W60')},
                    'S10_gate_rejected': sum(st['S10']['gate_rejected'] for st in g),
                    'in_body': sum(st['in_body'] for st in g),
                    'children_kept_all': sum(st['children'] - st['children_bare'] > 0 and st['children_kept'] == st['children'] - st['children_bare'] for st in g)}
        nb = [st for st in g if st['class'] == 'not built from given pieces']
        s[group]['not_built_by'] = {
            'size': dict(sorted(collections.Counter(st['size'] for st in nb).items())),
            'io': dict(collections.Counter(f"{st['in']}->{st['out']}" for st in nb)),
            'in_body': sum(st['in_body'] for st in nb), 'depth': dict(sorted(collections.Counter(st['depth'] for st in nb).items()))}
        s[group]['by_class_size'] = {k: dict(sorted(collections.Counter(st['size'] for st in g if st['class'] == k).items()))
                                     for k in sorted({st['class'] for st in g})}
    return s


def cmd_summary(a):
    out = Path(a.out)
    rows = [json.loads(l) for l in (out / 'replay.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    steps = [json.loads(l) for l in (out / 'steps.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    run1 = None
    if getattr(a, 'run1', None):
        run1 = {r['id']: r for r in (json.loads(l) for l in Path(a.run1).read_text(encoding='utf-8').splitlines() if l.strip())}
    s = summarize(rows, steps, run1)
    (out / 'diag-summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    if s['replay_errors'] or s['cell_errors']:
        print('harness fault: replay or cell errors'); sys.exit(2)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1); r.add_argument('--lo', type=float, default=LO)
    r.add_argument('--hi', type=float, default=HI); r.add_argument('--run1', default=None)
    r.add_argument('--inner-only', action='store_true', help='cells for inner steps only (roots left out, to save time)')
    s = sub.add_parser('summary'); s.add_argument('--out', required=True); s.add_argument('--run1', default=None)
    a = ap.parse_args(argv)
    {'run': cmd_run, 'summary': cmd_summary}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
