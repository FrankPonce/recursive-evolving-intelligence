"""SEEDED-1 (SEEDED-1.md; development check, one iteration after VISIBLE-1). The same 59 steps, the step's procedure
children visible (VISIBLE-1's V cells), and additionally those children seeded at level 0 of BIDIR's forward enumerator as
[procedure, input] (rei/seeds.py), when their declared input type is the step's input type.

Cells per step, each in a fresh process, after a replay of run 1 (diag.replay):
  F10, F60  seeding off: must reproduce VISIBLE-1's V10 / V60 exactly (found, kept, right)
  S10, S60  seeding on

Rows hold ids, flags and counts only.

  python seed1.py run --material toys|DIR --out DIR [--workers N] [--lo 10] [--hi 60]
  python seed1.py summary --out DIR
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
import vis1 as V  # noqa: E402

LO, HI = (1.0, 5.0) if os.environ.get('SMOKE') == '1' else (10.0, 60.0)
CELLS = ('F10', 'F60', 'S10', 'S60')
FLAGS = ('found', 'kept', 'right')


def seed_list(rei, procs, vis):
    """(name, ['input']) for each offered procedure whose declared input type is the step's input type. Procedures with an
    element input or several packed inputs cannot be applied to the step's input and are not seeded (they stay visible as
    operators, as in VISIBLE-1)."""
    from rei import seqtypes as ST
    try:
        ti = ST.fmt_type(ST.infer_types(vis)[0])
    except Exception:  # noqa: BLE001
        return [], len(procs)
    out = [(n, ['input']) for n in sorted(procs) if rei.learned_procedures[n]['types']['in'] == ti]
    return out, len(procs) - len(out)


def cell(args):
    meta, snap, kids, (vis, hid, g1, g2), name, secs = args
    S = KT._stones()
    from rei import seeds, solver, taught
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
            sl, not_seeded = seed_list(rei, procs, vis) if name.startswith('S') else ([], 0)
            out['offered'] = len(procs); out['seeded'] = len(sl); out['not_seeded'] = not_seeded
            k0 = seeds.STATS['kept']
            with taught.visible(procs), seeds.seeded(sl):
                p, rec, spent, _ = KT.learn(rei, S, vis, hid, g1, g2, secs, secs / 2)
            out['seed_kept'] = seeds.STATS['kept'] - k0
            out['restored'] = not taught.VISIBLE[0] and not seeds.active()
        out.update(found=rec['found'], kept=bool(rec['gate_pass']), right=bool(rec['gate_pass'] and rec['hidden_exact']),
                   gate_rejected=bool(rec['found'] and not rec['gate_pass']),
                   calls_piece=bool(p is not None and KT.ops_in(p) & held),
                   calls_offered=bool(p is not None and KT.ops_in(p) & procs), work=round(spent, 3))
    except Exception as e:  # noqa: BLE001
        out['error'] = D2.error_label(e)
    return out


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    concepts, _ = KT.load(a.material)
    res = KT._pool(D.replay, [(a.material, c['id'], a.lo, a.hi) for c in concepts], a.workers)
    jobs = [j for _, js in res for j in js]
    if a.material == 'toys':
        want = set(V.TOY_SHAPES)
    else:
        want = V.select(json.loads(l) for l in Path(a.diag1).read_text(encoding='utf-8').splitlines() if l.strip())
    jobs = [j for j in jobs if (j[0]['id'], j[0]['step']) in want]
    if a.material == 'toys':
        have = {(j[0]['id'], j[0]['step']) for j in jobs}
        jobs += V.toy_jobs(want - have, a.lo, a.hi)
    cjobs = [(meta, snap, kids, cases, nm, (lo if nm.endswith('10') else hi))
             for meta, snap, kids, cases, lo, hi in jobs for nm in CELLS]
    cres = KT._pool(cell, cjobs, a.workers)
    by = collections.defaultdict(dict)
    for r in cres:
        by[(r['id'], r['step'])][r['cell']] = {k: v for k, v in r.items() if k not in ('id', 'step', 'cell')}
    vs1 = {}
    if a.material != 'toys' and Path(a.vis1).exists():
        vs1 = {(r['id'], r['step']): r for r in (json.loads(l) for l in Path(a.vis1).read_text(encoding='utf-8').splitlines() if l.strip())}
    steps = []
    for meta, *_ in jobs:
        k = (meta['id'], meta['step'])
        s = {key: meta[key] for key in ('id', 'set', 'step', 'is_root', 'kind', 'in_body', 'size')}
        s['reason'] = vs1.get(k, {}).get('reason') or V.TOY_SHAPES.get(k)
        s.update(by[k])
        if k in vs1:
            s['vs1_V10'] = {f: bool(vs1[k]['V10'].get(f)) for f in FLAGS}; s['vs1_V60'] = {f: bool(vs1[k]['V60'].get(f)) for f in FLAGS}
        steps.append(s)
    steps.sort(key=lambda s: (s['id'], s['step']))
    (out / 'seed1.jsonl').write_text(''.join(json.dumps(s, sort_keys=True) + '\n' for s in steps), encoding='utf-8')
    cmd_summary(a)


def summarize(steps, check_vs1=True):
    s = {'steps': len(steps), 'errors': dict(collections.Counter(st[c]['error'] for st in steps for c in CELLS if 'error' in st.get(c, {}))),
         'not_restored': sum(not st.get(c, {}).get('restored', True) for st in steps for c in CELLS)}
    if check_vs1:                              # seeding off must reproduce VISIBLE-1's V cells exactly
        s['off_mismatch'] = sum(any(bool(st.get(f'F{b}', {}).get(f)) != st.get(f'vs1_V{b}', {}).get(f) for f in FLAGS)
                                for st in steps for b in ('10', '60'))
    for g, sel in (('inner', lambda st: not st['is_root']), ('roots', lambda st: st['is_root'])):
        rs = [st for st in steps if sel(st)]
        s[g] = {'n': len(rs)}
        for c in CELLS:
            s[g][c] = {f: sum(bool(st.get(c, {}).get(f)) for st in rs) for f in ('found', 'kept', 'right', 'gate_rejected', 'calls_offered')}
            s[g][c]['kept_wrong'] = sum(bool(st.get(c, {}).get('kept')) and not st.get(c, {}).get('right') for st in rs)
        s[g]['seeded_steps'] = sum(st.get('S60', {}).get('seeded', 0) > 0 for st in rs)
        s[g]['not_seeded_pieces'] = sum(st.get('S60', {}).get('not_seeded', 0) for st in rs)
        s[g]['S60_right_by_reason'] = dict(collections.Counter(st['reason'] for st in rs if st.get('S60', {}).get('right')))
        s[g]['won_vs_F60'] = sorted(f"{st['id']}:{st['step']}" for st in rs if st.get('S60', {}).get('right') and not st.get('F60', {}).get('right'))
        s[g]['lost_vs_F60'] = sorted(f"{st['id']}:{st['step']}" for st in rs if st.get('F60', {}).get('right') and not st.get('S60', {}).get('right'))
    s['verdict'] = verdict(s)
    return s


def net(s):
    """The paired measure (SEEDED-1.md, amendment of 2026-12-23): S60 against F60 over the same steps."""
    won = len(s['inner']['won_vs_F60']) + len(s['roots']['won_vs_F60'])
    lost = len(s['inner']['lost_vs_F60']) + len(s['roots']['lost_vs_F60'])
    extra_wrong = sum(s[g]['S60']['kept_wrong'] - s[g]['F60']['kept_wrong'] for g in ('inner', 'roots'))
    return won, lost, extra_wrong, won - lost - 2 * extra_wrong


def verdict(s):
    """SEEDED-1.md's rule as amended before the run: net > 0 joins LESSONS-2, otherwise dropped."""
    if s['errors'] or s['not_restored'] or s.get('off_mismatch', 0) or s['inner']['n'] != 47 or s['roots']['n'] != 12:
        return 'INVALID'
    won, lost, extra_wrong, n = net(s)
    s['paired'] = {'won': won, 'lost': lost, 'extra_wrong': extra_wrong, 'net': n}
    return 'NET POSITIVE (joins LESSONS-2)' if n > 0 else 'NOT NET POSITIVE (dropped)'


def cmd_summary(a):
    out = Path(a.out)
    steps = [json.loads(l) for l in (out / 'seed1.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    toys = getattr(a, 'material', '') == 'toys'
    s = summarize(steps, check_vs1=not toys)
    if toys:                                    # smoke: the seeding path ran and the two-call toy root is built with it on
        s['toy_seeded_cells'] = sum(st.get('S60', {}).get('seed_kept', 0) > 0 for st in steps)
        s['toy_two_call_root_S60'] = bool(next((st for st in steps if (st['id'], st['step']) == ('K3', 6)), {}).get('S60', {}).get('right'))
    (out / 'seed1-summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    if s['errors'] or s['not_restored']:
        print('harness fault: cell errors or switches not restored'); sys.exit(2)
    if toys and not (s['toy_seeded_cells'] and s['toy_two_call_root_S60']):
        print('smoke check failed: no seed kept, or the two-call toy root not built with seeding on'); sys.exit(3)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1); r.add_argument('--lo', type=float, default=LO); r.add_argument('--hi', type=float, default=HI)
    r.add_argument('--diag1', default=str(HERE / 'results' / 'diag1' / 'steps.jsonl'))
    r.add_argument('--vis1', default=str(HERE / 'results' / 'visible1' / 'vis1.jsonl'))
    s = sub.add_parser('summary'); s.add_argument('--out', required=True); s.add_argument('--material', default='')
    a = ap.parse_args(argv)
    {'run': cmd_run, 'summary': cmd_summary}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
