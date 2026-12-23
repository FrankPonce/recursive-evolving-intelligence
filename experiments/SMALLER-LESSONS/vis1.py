"""VISIBLE-1 (VISIBLE-1.md; development check after the SMALLER-LESSONS diagnoses). With the step's OWN pieces (its direct
children) visible to ordinary search, how many of the 59 steps DIAGNOSIS-1 found "not built from given pieces" are built?

Phase 1 replays run 1 (diag.replay, the frozen killtest functions) to get, for every step not kept, the pieces REI held
and the step's children and cases. Phase 2 solves each of the 59 steps in four cells, each in a fresh process, with
run 1's pieces plus the children installed exactly as DIAGNOSIS-1's W cells:

  H10, H60  today: learned procedures hidden from ordinary search (must reproduce DIAGNOSIS-1's W10 / W60)
  V10, V60  rei.taught.visible(the step's procedure children): those procedures, and only those, enter the operator
            table ordinary search reads (and so the element pools of loop bodies when their types fit)

Rows hold ids, flags and counts only.

  python vis1.py run --material toys|DIR --out DIR [--workers N] [--lo 10] [--hi 60]
  python vis1.py summary --out DIR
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
import diag2 as D2  # noqa: E402
import killtest as KT  # noqa: E402

LO, HI = (1.0, 5.0) if os.environ.get('SMOKE') == '1' else (10.0, 60.0)
CELLS = ('H10', 'H60', 'V10', 'V60')
# toy steps (toys_kill.py) whose assembled programs the procedure stage cannot express, one per reason; the smoke must
# build all three in V60 (KILL check of the switch itself, not evidence)
TOY_SHAPES = {('K2', 1): 'input used outside the call', ('K2', 4): 'procedure inside a loop body',
              ('K3', 6): 'more than one procedure call'}


def cell(args):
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
            procs = set()
            with solver.ab_ctx():
                for body, cv in kids:
                    label, nm = KT.keep_step(rei, body, cv)
                    if nm is None:
                        raise RuntimeError('install failed')
                    if label == 'procedure':
                        procs.add(nm)
            held = {solver.lib_name(e) for e in rei.library} | set(getattr(rei, 'learned_procedures', None) or {})
            offered = procs if name.startswith('V') else set()
            out['offered'] = len(offered)
            with taught.visible(offered):
                p, rec, spent, _ = KT.learn(rei, S, vis, hid, g1, g2, secs, secs / 2)
            out['visible_after'] = len(taught.VISIBLE[0])                  # 0: the switch is restored
        out.update(found=rec['found'], kept=bool(rec['gate_pass']), right=bool(rec['gate_pass'] and rec['hidden_exact']),
                   gate_rejected=bool(rec['found'] and not rec['gate_pass']),
                   calls_piece=bool(p is not None and KT.ops_in(p) & held),
                   calls_offered=bool(p is not None and KT.ops_in(p) & offered), work=round(spent, 3))
    except Exception as e:  # noqa: BLE001
        out['error'] = D2.error_label(e)
    return out


def select(rows):
    """(id, step) of DIAGNOSIS-1's "not built from given pieces"."""
    out = set()
    for s in rows:
        cls = D.classify({'S60': s['S60'].get('kept', False), 'W10': s['W10'].get('kept', False), 'W60': s['W60'].get('kept', False),
                          'has_children': s['children'] - s['children_bare'] > 0})
        if cls == 'not built from given pieces':
            out.add((s['id'], s['step']))
    return out


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    concepts, _ = KT.load(a.material)
    res = KT._pool(D.replay, [(a.material, c['id'], a.lo, a.hi) for c in concepts], a.workers)
    jobs = [j for _, js in res for j in js]
    if a.material == 'toys':
        want = set(TOY_SHAPES)
    else:
        want = select(json.loads(l) for l in Path(a.diag1).read_text(encoding='utf-8').splitlines() if l.strip())
    jobs = [j for j in jobs if (j[0]['id'], j[0]['step']) in want]
    if a.material == 'toys':                                      # the toy steps are kept in a replay; add them anyway
        have = {(j[0]['id'], j[0]['step']) for j in jobs}
        jobs += toy_jobs(want - have, a.lo, a.hi)
    cjobs = [(meta, snap, kids, cases, nm, (lo if nm.endswith('10') else hi))
             for meta, snap, kids, cases, lo, hi in jobs for nm in CELLS]
    cres = KT._pool(cell, cjobs, a.workers)
    by = collections.defaultdict(dict)
    for r in cres:
        by[(r['id'], r['step'])][r['cell']] = {k: v for k, v in r.items() if k not in ('id', 'step', 'cell')}
    d2 = {}
    if a.diag2 and Path(a.diag2).exists() and a.material != 'toys':
        d2 = {(r['id'], r['step']): r for r in (json.loads(l) for l in Path(a.diag2).read_text(encoding='utf-8').splitlines() if l.strip())}
    steps = []
    for meta, *_ in jobs:
        k = (meta['id'], meta['step'])
        s = {key: meta[key] for key in ('id', 'set', 'step', 'is_root', 'kind', 'in_body', 'size', 'children', 'children_bare')}
        s['reason'] = d2.get(k, {}).get('relevant_reason') or TOY_SHAPES.get(k)
        s['diag2_class'] = d2.get(k, {}).get('class')
        s.update(by[k]); steps.append(s)
    steps.sort(key=lambda s: (s['id'], s['step']))
    (out / 'vis1.jsonl').write_text(''.join(json.dumps(s, sort_keys=True) + '\n' for s in steps), encoding='utf-8')
    cmd_summary(a)


def toy_jobs(keys, lo, hi):
    """Smoke only: cell jobs for toy steps that the replay kept (so it made no job for them): no run-1 pieces, the
    step's children installed, the step's own cases."""
    from rei import solver
    from exnihilo import cosmos
    out = []
    solver.Rei(mode='single-shot')
    with solver.language(), solver.ab_ctx():
        higher = set(cosmos.HIGHER)
        ex = lambda p, x: cosmos.execute(KT.expand(p), x, {})        # noqa: E731
        hr = lambda name: cosmos.HIGHER[name][4]                     # noqa: E731
        concepts, _ = KT.load('toys')
        for cid, i in sorted(keys):
            c = next(x for x in concepts if x['id'] == cid); w = c['witnesses'][0]; steps = KT.cut(w, higher)
            cvis, chid, cg1, cg2 = KT.concept_cases('toys', c)
            xs = [[x['input'] for x in s] for s in (cvis, chid, cg1, cg2)]
            st = steps[i]; root = i == len(steps) - 1
            cases = (cvis, chid, cg1, cg2) if root else KT.step_cases(w, st, xs, ex, hr, higher, (cid, 0, st['path']))
            kids = [(KT.expand(KT.at(w, steps[j]['path'])), KT.step_cases(w, steps[j], xs, ex, hr, higher, (cid, 0, steps[j]['path']))[0])
                    for j in D.children(steps, i)]
            meta = {'id': cid, 'set': c.get('set'), 'step': i, 'is_root': root, 'kind': st['kind'], 'in_body': st['scope'] != (),
                    'size': st['size'], 'children': len(D.children(steps, i)), 'children_bare': 0}
            out.append((meta, ([], {}), kids, cases, lo, hi))
    return out


def summarize(steps, diag1=None):
    s = {'steps': len(steps), 'errors': dict(collections.Counter(st[c]['error'] for st in steps for c in CELLS if 'error' in st.get(c, {}))),
         'visible_not_restored': sum(st.get(c, {}).get('visible_after', 0) for st in steps for c in CELLS)}
    for g, sel in (('inner', lambda st: not st['is_root']), ('roots', lambda st: st['is_root'])):
        rs = [st for st in steps if sel(st)]
        s[g] = {'n': len(rs)}
        for c in CELLS:
            s[g][c] = {f: sum(bool(st.get(c, {}).get(f)) for st in rs) for f in ('found', 'kept', 'right', 'gate_rejected', 'calls_offered')}
            s[g][c]['kept_wrong'] = sum(bool(st.get(c, {}).get('kept')) and not st.get(c, {}).get('right') for st in rs)
        s[g]['V60_right_by_reason'] = dict(collections.Counter(st['reason'] for st in rs if st.get('V60', {}).get('right')))
        s[g]['by_reason'] = dict(collections.Counter(st['reason'] for st in rs))
    if diag1 is not None:                     # H cells must reproduce DIAGNOSIS-1's W cells (kept), step by step
        s['hidden_mismatch'] = sum((bool(st.get('H10', {}).get('kept')) != bool(diag1[(st['id'], st['step'])]['W10'].get('kept'))) +
                                   (bool(st.get('H60', {}).get('kept')) != bool(diag1[(st['id'], st['step'])]['W60'].get('kept')))
                                   for st in steps if (st['id'], st['step']) in diag1)
    s['verdict'] = verdict(s)
    return s


def verdict(s):
    """VISIBLE-1.md's rule, fixed before the run."""
    if s['errors'] or s['visible_not_restored'] or s.get('hidden_mismatch', 0) or s['inner']['n'] != 47 or s['roots']['n'] != 12:
        return 'INVALID'
    v = [s['inner']['V60'], s['roots']['V60']]
    kept = sum(x['kept'] for x in v); wrong = sum(x['kept_wrong'] for x in v)
    if s['inner']['V60']['right'] >= 24 and s['roots']['V60']['right'] >= 5 and (kept == 0 or wrong / kept <= 0.10):
        return 'JUSTIFIED (a new frozen kill test on fresh concepts)'
    return 'NOT JUSTIFIED'


def cmd_summary(a):
    out = Path(a.out)
    steps = [json.loads(l) for l in (out / 'vis1.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    diag1 = None
    if getattr(a, 'diag1', None) and Path(a.diag1).exists() and getattr(a, 'material', '') != 'toys':
        diag1 = {(r['id'], r['step']): r for r in (json.loads(l) for l in Path(a.diag1).read_text(encoding='utf-8').splitlines() if l.strip())}
    s = summarize(steps, diag1)
    if getattr(a, 'material', '') == 'toys':                    # the smoke checks the switch on the three shapes
        s['toy_shapes_built_V60'] = sum(bool(st.get('V60', {}).get('right')) for st in steps if (st['id'], st['step']) in TOY_SHAPES)
    (out / 'vis1-summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    if s['errors'] or s['visible_not_restored']:
        print('harness fault: cell errors or switch not restored'); sys.exit(2)
    if getattr(a, 'material', '') == 'toys' and s['toy_shapes_built_V60'] < len(TOY_SHAPES):
        print('smoke check failed: the switch did not build every toy shape'); sys.exit(3)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1); r.add_argument('--lo', type=float, default=LO); r.add_argument('--hi', type=float, default=HI)
    r.add_argument('--diag1', default=str(HERE / 'results' / 'diag1' / 'steps.jsonl'))
    r.add_argument('--diag2', default=str(HERE / 'results' / 'diag2' / 'diag2.jsonl'))
    s = sub.add_parser('summary'); s.add_argument('--out', required=True); s.add_argument('--diag1', default=None)
    s.add_argument('--material', default='')
    a = ap.parse_args(argv)
    {'run': cmd_run, 'summary': cmd_summary}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
