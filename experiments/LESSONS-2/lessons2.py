"""LESSONS-2 (PLAN.md): the SMALLER-LESSONS kill test on FRESH concepts, with three chain arms on the same concepts and
the no-lesson control.

Each arm runs the kill test's chain (the frozen killtest.py functions: mechanical cut of the witness, post-order steps,
10 s per step, the STEPPING-STONES gate, kept pieces offered in every later step). The arms differ only in how the pieces
the current step's children left are offered to ordinary search:

  HIDDEN    as sl1: learned procedures hidden from ordinary search (rei/relevant.py's stage only)
  VISIBLE   the current step's own procedure pieces (the kept pieces of its direct child steps) visible to ordinary
            search through rei.taught.visible; nothing else from the store
  SEEDED    VISIBLE plus those pieces as level-0 seeds of BIDIR's forward enumerator (rei.seeds), when their declared
            input type is the step's input type (only if SEEDED-1 was net positive; --arms decides)

CONTROL: a fresh REI with no pieces learns the concept directly, through the same gate and relearn, at the largest chain
work of the concept's arms (cap 300 s), in its own process after the chains.

Rows hold ids, flags and counts only; no program is written.

  python lessons2.py witness --material toys|DIR --out DIR
  python lessons2.py run --material toys|DIR --out DIR [--workers N] [--arms HIDDEN,VISIBLE,SEEDED]
  python lessons2.py summary --out DIR
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SL = HERE.parent / 'SMALLER-LESSONS'
for _p in (SL, HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import diag as D  # noqa: E402
import diag2 as D2  # noqa: E402
import killtest as KT  # noqa: E402

SECS, RELEARN, DIRECT_CAP = (2.0, 1.0, 5.0) if os.environ.get('SMOKE') == '1' else (10.0, 5.0, 300.0)
ARMS = ('HIDDEN', 'VISIBLE', 'SEEDED')


def chain(args):
    """One concept, one arm: the kill test's chain (killtest.job's loop, with the arm's offering of the step's pieces)."""
    spec, cid, arm, secs, relearn = args
    S = KT._stones()
    from rei import seeds, seqtypes as ST, solver, taught
    from exnihilo import cosmos
    concepts, _ = KT.load(spec); c = next(x for x in concepts if x['id'] == cid)
    row = {'id': cid, 'set': c.get('set'), 'arm': arm}
    try:
        rei = solver.Rei(mode='single-shot')
        S._install_cap_log(); S.CAP_LOG.clear()
        with solver.language():
            w = c['witnesses'][0]
            with solver.ab_ctx():
                ex = lambda p, x: cosmos.execute(KT.expand(p), x, {})        # noqa: E731
                hr = lambda name: cosmos.HIGHER[name][4]                     # noqa: E731
                higher = set(cosmos.HIGHER); steps = KT.cut(w, higher)
                cvis, chid, cg1, cg2 = KT.concept_cases(spec, c)
                xs = [[x['input'] for x in s] for s in (cvis, chid, cg1, cg2)]
                prepared = [(st, KT.step_cases(w, st, xs, ex, hr, higher, (cid, 0, st['path']))) for st in steps]
            cnt = collections.Counter(); kept_names = set(); kept_out = {}; taught_subtrees = set(); work = 0.0
            kept_by_key = {}; procs_all = set(); root = None
            for i, (st, (vis, hid, g1, g2)) in enumerate(prepared):
                last = i == len(prepared) - 1
                key = KT._dump(KT.at(w, st['path']))
                if last:
                    vis, hid, g1, g2 = cvis, chid, cg1, cg2
                elif key in taught_subtrees:
                    cnt['skip_repeat'] += 1; continue
                elif KT.is_bare(KT.at(w, st['path'])):
                    cnt['skip_bare'] += 1; continue
                elif len(vis) < KT.MIN_VIS:
                    cnt['skip_few_cases'] += 1; continue
                elif all(KT._dump(x['input']) == KT._dump(x['output']) for x in vis):
                    cnt['skip_identity'] += 1; continue
                elif kept_out.get((st['scope'] == (), KT._dump([x['output'] for x in vis]))):
                    cnt['skip_same_as_kept'] += 1; continue
                taught_subtrees.add(key); cnt[f"taught_{st['kind']}"] += 1
                # the step's own pieces: the kept pieces of its direct child steps that are learned procedures
                own = {kept_by_key[k] for k in (KT._dump(KT.at(w, steps[j]['path'])) for j in D.children(steps, i)) if k in kept_by_key}
                own &= procs_all
                offered = own if arm in ('VISIBLE', 'SEEDED') else set()
                sl = []
                if arm == 'SEEDED' and offered:
                    try:
                        ti = ST.fmt_type(ST.infer_types(vis)[0])
                        sl = [(n, ['input']) for n in sorted(offered) if rei.learned_procedures[n]['types']['in'] == ti]
                    except Exception:  # noqa: BLE001
                        sl = []
                cnt['offered'] += len(offered); cnt['seeded'] += len(sl)
                try:
                    with taught.visible(offered), seeds.seeded(sl):
                        p, rec, spent, cases = KT.learn(rei, S, vis, hid, g1, g2, secs, relearn)
                    work += spent
                except Exception as e:  # noqa: BLE001  (an error inside one step fails that step)
                    cnt['step_errors'] += 1; row.setdefault('step_error_types', {})[D2.error_label(e)] = 1
                    p, rec = None, {'found': False, 'gate_pass': False, 'hidden_exact': False, 'wrong_bench': False}
                if taught.VISIBLE[0] or seeds.active():
                    raise RuntimeError('switch not restored')
                calls = bool(p is not None and KT.ops_in(p) & kept_names)
                if p is not None:
                    label, name = KT.keep_step(rei, p, cases)
                    if name is not None:
                        kept_names.add(name); kept_by_key[key] = name
                        if label == 'procedure':
                            procs_all.add(name)
                        kept_out[(st['scope'] == (), KT._dump([x['output'] for x in vis]))] = True
                        cnt[f"kept_{st['kind']}"] += 1; cnt['kept_wrong'] += int(not rec['hidden_exact'])
                        cnt['kept_calling_piece'] += int(calls)
                        cnt['kept_calling_offered'] += int(bool(KT.ops_in(p) & offered))
                    else:
                        cnt['store_failed'] += 1
                if last:
                    root = rec; root['uses_piece'] = calls
            row.update(dict(cnt))
            row['acquired'] = bool(root and root['gate_pass'] and root['hidden_exact'])
            row['kept_wrong_concept'] = bool(root and root['gate_pass'] and not root['hidden_exact'])
            row['uses_piece'] = bool(root and root['gate_pass'] and root['uses_piece'])
            row['final_found'] = bool(root and root['found']); row['final_wrong_bench'] = bool(root and root['wrong_bench'])
            row['work'] = round(work, 3); row['cap_binds'] = any(o < h for o, h in S.CAP_LOG)
    except Exception as e:  # noqa: BLE001
        row['error'] = D2.error_label(e)
    return row


def control(args):
    """The no-lesson control: a fresh REI, the concept's own cases, the same gate and relearn, at the given work."""
    spec, cid, secs, relearn = args
    S = KT._stones()
    from rei import solver
    concepts, _ = KT.load(spec); c = next(x for x in concepts if x['id'] == cid)
    row = {'id': cid, 'set': c.get('set'), 'arm': 'CONTROL'}
    try:
        rei = solver.Rei(mode='single-shot')
        if sum(KT.kept_state(rei)):
            raise RuntimeError('control holds pieces')
        with solver.language():
            cvis, chid, cg1, cg2 = KT.concept_cases(spec, c)
            _, rec, spent, _ = KT.learn(rei, S, cvis, chid, cg1, cg2, secs, relearn)
        row.update(acquired=bool(rec['gate_pass'] and rec['hidden_exact']),
                   kept_wrong_concept=bool(rec['gate_pass'] and not rec['hidden_exact']),
                   final_found=rec['found'], final_wrong_bench=rec['wrong_bench'], work=round(spent, 3), secs=round(secs, 3))
    except Exception as e:  # noqa: BLE001
        row['error'] = D2.error_label(e)
    return row


# ---- the rule ---------------------------------------------------------------------------------------------------------
def sign_p(wins, losses):
    """One-sided sign test: P(X >= wins) for X ~ Binomial(wins + losses, 1/2). 1.0 when nothing differs."""
    n = wins + losses
    if n == 0:
        return 1.0
    return sum(math.comb(n, k) for k in range(wins, n + 1)) / 2 ** n


def paired(rows, a, b):
    """a against b over the concepts both ran: wins, losses, extra concepts kept wrong, net, sign-test p."""
    by = collections.defaultdict(dict)
    for r in rows:
        if 'error' not in r:
            by[r['id']][r['arm']] = r
    both = [v for v in by.values() if a in v and b in v]
    wins = sum(v[a]['acquired'] and not v[b]['acquired'] for v in both)
    losses = sum(v[b]['acquired'] and not v[a]['acquired'] for v in both)
    extra = sum(v[a]['kept_wrong_concept'] for v in both) - sum(v[b]['kept_wrong_concept'] for v in both)
    net = wins - losses - 2 * extra
    return {'concepts': len(both), 'acquired_a': sum(v[a]['acquired'] for v in both), 'acquired_b': sum(v[b]['acquired'] for v in both),
            'wins': wins, 'losses': losses, 'extra_kept_wrong': extra, 'net': net, 'p_one_sided': round(sign_p(wins, losses), 5),
            'won_ids': sorted(i for i, v in by.items() if a in v and b in v and v[a]['acquired'] and not v[b]['acquired']),
            'lost_ids': sorted(i for i, v in by.items() if a in v and b in v and v[b]['acquired'] and not v[a]['acquired'])}


def verdict(s):
    """PLAN.md's rule, written before the run."""
    if s['errors'] or s['concepts'] < 1 or s.get('witness_check') is not None and s['witness_check']['exact'] != s['witness_check']['witnesses']:
        return 'INVALID'
    m = s['VISIBLE_vs_HIDDEN']
    if m['net'] > 0 and m['p_one_sided'] < 0.05:
        return 'GO'
    if m['net'] > 0:
        return 'PROMISING (more concepts next, not a stop)'
    return 'NOT POSITIVE'


def summarize(rows):
    arms = sorted({r['arm'] for r in rows})
    s = {'concepts': len({r['id'] for r in rows}), 'arms': arms,
         'errors': dict(collections.Counter(r['error'] for r in rows if 'error' in r)),
         'step_errors': sum(r.get('step_errors', 0) for r in rows)}
    for arm in arms:
        rs = [r for r in rows if r['arm'] == arm and 'error' not in r]
        s[arm] = {'acquired': sum(r['acquired'] for r in rs), 'kept_wrong_concepts': sum(r['kept_wrong_concept'] for r in rs),
                  'uses_piece': sum(r.get('uses_piece', False) for r in rs), 'work': round(sum(r.get('work', 0) for r in rs), 1)}
        for f in ('taught_outer', 'taught_element', 'kept_outer', 'kept_element', 'kept_wrong', 'kept_calling_piece',
                  'kept_calling_offered', 'offered', 'seeded', 'store_failed', 'skip_bare', 'skip_repeat'):
            if any(f in r for r in rs):
                s[arm][f] = sum(r.get(f, 0) for r in rs)
    s['VISIBLE_vs_HIDDEN'] = paired(rows, 'VISIBLE', 'HIDDEN')
    s['VISIBLE_vs_CONTROL'] = paired(rows, 'VISIBLE', 'CONTROL')
    s['HIDDEN_vs_CONTROL'] = paired(rows, 'HIDDEN', 'CONTROL')
    if 'SEEDED' in arms:
        s['SEEDED_vs_VISIBLE'] = paired(rows, 'SEEDED', 'VISIBLE')
        s['SEEDED_vs_HIDDEN'] = paired(rows, 'SEEDED', 'HIDDEN')
        s['SEEDED_vs_CONTROL'] = paired(rows, 'SEEDED', 'CONTROL')
    return s


# ---- commands ---------------------------------------------------------------------------------------------------------
def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    concepts, _ = KT.load(a.material)
    arms = [x for x in a.arms.split(',') if x]
    if not set(arms) <= set(ARMS) or 'HIDDEN' not in arms or 'VISIBLE' not in arms:
        raise SystemExit(f'--arms must include HIDDEN and VISIBLE, from {ARMS}')
    rows = KT._pool(chain, [(a.material, c['id'], arm, a.secs, a.relearn) for c in concepts for arm in arms], a.workers)
    most = collections.defaultdict(float)
    for r in rows:
        most[r['id']] = max(most[r['id']], r.get('work', 0.0))
    rows += KT._pool(control, [(a.material, c['id'], max(a.secs, min(a.direct_cap, most[c['id']])), a.relearn) for c in concepts], a.workers)
    rows.sort(key=lambda r: (r['id'], r['arm']))
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    cmd_summary(a)


def cmd_summary(a):
    out = Path(a.out)
    rows = [json.loads(l) for l in (out / 'rows.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    s = summarize(rows)
    wf = out / 'witness.json'
    s['witness_check'] = json.loads(wf.read_text(encoding='utf-8')) if wf.exists() else None
    s['verdict'] = verdict(s)
    (out / 'summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    if s['errors']:
        print('harness fault: row errors'); sys.exit(2)
    if os.environ.get('SMOKE') == '1' and s['VISIBLE_vs_HIDDEN']['wins'] < 1:     # positive control of the arms themselves
        print('smoke check failed: VISIBLE won no toy concept against HIDDEN'); sys.exit(3)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1); r.add_argument('--arms', default='HIDDEN,VISIBLE')
    r.add_argument('--secs', type=float, default=SECS); r.add_argument('--relearn', type=float, default=RELEARN)
    r.add_argument('--direct-cap', type=float, default=DIRECT_CAP)
    s = sub.add_parser('summary'); s.add_argument('--out', required=True)
    w = sub.add_parser('witness'); w.add_argument('--material', required=True); w.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    {'run': cmd_run, 'summary': cmd_summary, 'witness': KT.cmd_witness}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
