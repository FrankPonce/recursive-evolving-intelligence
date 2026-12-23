"""CASES-1 (PLAN.md; development check on LESSONS-3's spent 80). Two arms of LESSONS-3's chain, the same tree and settings:

  SEEDED+H         as LESSONS-3, with rei.lessons.keep_step (the store with the type fallback)
  SEEDED+H+CASES   the same, and every taught step is shown 8 cases chosen from the teacher's own pool
                   (rei.lessons.teacher_cases, CASE_SELECTION) instead of the first 8 its scope gives. Gate, hidden cases,
                   time and everything else unchanged.

The teacher's pool for a step: 200 wide concept inputs from the custodian's draw_hidden with the seed 'lesson-pool', run
through the witness to the step, with every visible, hidden and gate input of the step removed (LESSONS-3 diagnosis 5).
Rows hold ids, flags and counts only.

  python cases1.py run --material DIR --out DIR [--workers N]
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SL = HERE.parent / 'SMALLER-LESSONS'; L2 = HERE.parent / 'LESSONS-2'; L3D = HERE.parent / 'LESSONS-3'
for _p in (SL, L2, L3D, HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import diag as D  # noqa: E402
import diag2 as D2  # noqa: E402
import diag5 as D5  # noqa: E402
import killtest as KT  # noqa: E402
import lessons2 as L2M  # noqa: E402
import lessons3 as L3  # noqa: E402
from lessons3 import extra_gates, step_extra  # noqa: E402,F401
from rei import lessons as LS  # noqa: E402

ARMS = ('SEEDED+H', 'SEEDED+H+CASES')


def chain(args):                                    # lessons3.chain with case selection and rei.lessons.keep_step
    """One concept, one arm: LESSONS-2's chain (lessons2.chain's loop), plus A (lesson search) and B (counterexample
    retry) in the SEEDED+A and SEEDED+A+B arms. HIDDEN, VISIBLE and SEEDED call killtest.learn exactly as LESSONS-2."""
    spec, cid, arm, secs, relearn = args
    base, use_a, use_b, use_h = L3.ARM_SPEC['SEEDED+H']
    use_cases = arm == 'SEEDED+H+CASES'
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
                extra = extra_gates(spec, c, cvis + chid + cg1 + cg2) if use_b else ([], [])
                more = [step_extra(w, st, extra, prepared[i][1], ex, hr, higher, (cid, 0, st['path'])) if use_b else ([], [])
                        for i, st in enumerate(steps)]
            cnt = collections.Counter(); kept_names = set(); kept_out = {}; taught_subtrees = set(); work = 0.0
            kept_by_key = {}; procs_all = set(); root = None
            for i, (st, (vis, hid, g1, g2)) in enumerate(prepared):
                last = i == len(prepared) - 1
                key = KT._dump(KT.at(w, st['path']))
                g3, g4 = more[i]
                if last:
                    vis, hid, g1, g2 = cvis, chid, cg1, cg2
                    g3, g4 = extra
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
                if use_cases:                                   # after the skip rules: both arms teach the same steps
                    with solver.ab_ctx():
                        excl = {KT._dump(x['input']) for x in vis + hid + g1 + g2}
                        pool = D5.step_pool(spec, c, w, st, steps, higher, ex, hr, excl)
                    chosen = LS.teacher_cases(pool, LS.N_CASES)
                    cnt['pool_small'] += int(len(chosen) < LS.N_CASES)
                    if len(chosen) >= min(LS.N_CASES, len(vis)):
                        vis = chosen; cnt['cases_replaced'] += 1
                # the step's own pieces: the kept pieces of its direct child steps that are learned procedures
                own = {kept_by_key[k] for k in (KT._dump(KT.at(w, steps[j]['path'])) for j in D.children(steps, i)) if k in kept_by_key}
                own_libs = own - procs_all
                own &= procs_all
                own_offered = own if base in ('VISIBLE', 'SEEDED') else set()
                helpers = (LS.visible_helpers(rei) - own_offered) if use_h else set()   # H: what visible pieces call
                offered = own_offered | helpers
                cnt['h_helpers'] += len(helpers)
                sl = []
                if base == 'SEEDED' and own_offered:
                    try:
                        ti = ST.fmt_type(ST.infer_types(vis)[0])
                        sl = [(n, ['input']) for n in sorted(own_offered) if rei.learned_procedures[n]['types']['in'] == ti]
                    except Exception:  # noqa: BLE001
                        sl = []
                cnt['offered'] += len(offered); cnt['seeded'] += len(sl)
                try:
                    with taught.visible(offered), seeds.seeded(sl):
                        if not use_a and not use_b:                    # (H alone changes only what is visible)
                            p, rec, spent, cases = KT.learn(rei, S, vis, hid, g1, g2, secs, relearn)
                        else:
                            a = {'procs': set(offered), 'libs': set(own_libs), 'seed_procs': set(own_offered)} if use_a and (own_offered or own_libs) else None
                            p, rec, spent, cases = LS.learn_with_retry(rei, S, vis, hid, [g1, g2, g3, g4], secs, relearn, a=a, retry=use_b)
                            cnt['a_found'] += int(rec.get('a_found', False)); cnt['b_rounds'] += rec.get('rounds', 0) if use_b else 0
                            cnt['b_steps_retried'] += int(use_b and rec.get('rounds', 0) > 0)
                            cnt['teacher_answers'] += rec.get('answers', 0); cnt['a_seeds'] += rec.get('a_seeds', 0)
                    work += spent
                except Exception as e:  # noqa: BLE001  (an error inside one step fails that step)
                    cnt['step_errors'] += 1; row.setdefault('step_error_types', {})[D2.error_label(e)] = 1
                    p, rec = None, {'found': False, 'gate_pass': False, 'hidden_exact': False, 'wrong_bench': False}
                if taught.VISIBLE[0] or seeds.active():
                    raise RuntimeError('switch not restored')
                calls = bool(p is not None and KT.ops_in(p) & kept_names)
                if p is not None:
                    label, name = LS.keep_step(rei, p, cases)          # the store with the type fallback, both arms
                    if name is not None:
                        kept_names.add(name); kept_by_key[key] = name
                        if label == 'procedure':
                            procs_all.add(name)
                        elif KT.ops_in(p) & procs_all:
                            cnt['lib_calls_proc'] += 1                  # a library piece calling a procedure (H's case)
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


def summarize(rows):
    s = L2M.summarize(rows)
    for arm in ARMS:
        rs = [r for r in rows if r['arm'] == arm and 'error' not in r]
        for f in ('cases_replaced', 'pool_small', 'store_failed'):
            if arm in s:
                s[arm][f] = sum(r.get(f, 0) for r in rs)
    s['CASES_vs_SEEDED+H'] = L2M.paired(rows, 'SEEDED+H+CASES', 'SEEDED+H')
    m = s['CASES_vs_SEEDED+H']
    s['reading'] = ('net gain (development only; a gain needs fresh concepts)' if m['net'] > 0 else
                    'no net gain' if m['net'] == 0 else 'net loss')
    return s


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    concepts, _ = KT.load(a.material)
    rows = KT._pool(chain, [(a.material, c['id'], arm, L3.SECS, L3.RELEARN) for c in concepts for arm in ARMS], a.workers)
    rows.sort(key=lambda r: (r['id'], r['arm']))
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    s = summarize(rows)
    (out / 'summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    if s['errors']:
        print('harness fault: row errors'); sys.exit(2)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1)
    a = ap.parse_args(argv)
    {'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
