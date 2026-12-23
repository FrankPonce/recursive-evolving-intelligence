"""LESSONS-3 trace (RESULT.md; descriptive, after the result; the 80 concepts are now spent for development). Replays
the SEEDED+H chains of run ls3c exactly (lessons3.chain's loop, the same arguments) with LESSONS-2's per-step trace,
and classes each missed concept's first failing step (trace2.first_failure). The replay check compares the per-concept
counts with ls3c's committed rows. Ids, flags and counts only.

  python trace3.py run --material DIR --out DIR [--workers N] [--arms SEEDED+H]
"""
from __future__ import annotations

import argparse
import json
import random  # noqa: F401  (used by the copied chain through lessons3)
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SL = HERE.parent / 'SMALLER-LESSONS'; L2 = HERE.parent / 'LESSONS-2'
for _p in (SL, L2, HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import collections  # noqa: E402
import diag as D  # noqa: E402
import diag2 as D2  # noqa: E402
import killtest as KT  # noqa: E402
import lessons3 as L3  # noqa: E402
import trace2 as T2  # noqa: E402
from lessons3 import ARM_SPEC, extra_gates, step_extra  # noqa: E402,F401
from rei import lessons as LS  # noqa: E402

COUNTS = ('taught_outer', 'taught_element', 'kept_outer', 'kept_element', 'kept_wrong', 'skip_bare', 'skip_repeat', 'offered', 'seeded', 'h_helpers')


def chain_traced(args):
    """One concept, one arm: LESSONS-2's chain (lessons2.chain's loop), plus A (lesson search) and B (counterexample
    retry) in the SEEDED+A and SEEDED+A+B arms. HIDDEN, VISIBLE and SEEDED call killtest.learn exactly as LESSONS-2."""
    spec, cid, arm, secs, relearn = args
    base, use_a, use_b, use_h = ARM_SPEC[arm]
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
            trace = []; status = {}
            for i, (st, (vis, hid, g1, g2)) in enumerate(prepared):
                last = i == len(prepared) - 1
                key = KT._dump(KT.at(w, st['path']))
                sub = KT.at(w, st['path']); kids = D.children(steps, i)
                t = {'i': i, 'root': last, 'kind': st['kind'], 'size': st['size'], 'depth': len(st['path']),
                     'children': len(kids), 'children_bare': sum(status.get(j) == 'bare' for j in kids),
                     'children_kept': sum(status.get(j) == 'kept' for j in kids), 'children_failed': sum(status.get(j) == 'failed' for j in kids)}
                trace.append(t)
                g3, g4 = more[i]
                if last:
                    vis, hid, g1, g2 = cvis, chid, cg1, cg2
                    g3, g4 = extra
                elif key in taught_subtrees:
                    cnt['skip_repeat'] += 1; t['skip'] = 'repeat'; status[i] = 'kept' if key in kept_by_key else 'failed'; continue
                elif KT.is_bare(sub):
                    cnt['skip_bare'] += 1; t['skip'] = 'bare'; t['big_constant'] = D.big_constant(sub); status[i] = 'bare'; continue
                elif len(vis) < KT.MIN_VIS:
                    cnt['skip_few_cases'] += 1; t['skip'] = 'few cases'; status[i] = 'skip'; continue
                elif all(KT._dump(x['input']) == KT._dump(x['output']) for x in vis):
                    cnt['skip_identity'] += 1; t['skip'] = 'identity'; status[i] = 'skip'; continue
                elif kept_out.get((st['scope'] == (), KT._dump([x['output'] for x in vis]))):
                    cnt['skip_same_as_kept'] += 1; t['skip'] = 'same as kept'; status[i] = 'kept'; continue
                t['in'], t['out'] = D.io_kind(vis)
                taught_subtrees.add(key); cnt[f"taught_{st['kind']}"] += 1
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
                cnt['offered'] += len(offered); cnt['seeded'] += len(sl); t['offered'] = len(offered); t['seeded'] = len(sl); t['helpers'] = len(helpers)
                spent = None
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
                t.update(found=bool(rec['found']), gate=bool(rec['gate_pass']), exact=bool(rec['hidden_exact']), kept=False,
                         relearned=bool(rec.get('relearned')), work=round(spent, 3) if spent is not None else None)
                if p is not None:
                    label, name = KT.keep_step(rei, p, cases)
                    if name is not None:
                        t['kept'] = True; t['store'] = label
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
                status[i] = 'kept' if t['kept'] else 'failed'
                if last:
                    root = rec; root['uses_piece'] = calls
            row.update(dict(cnt))
            row['acquired'] = bool(root and root['gate_pass'] and root['hidden_exact'])
            row['kept_wrong_concept'] = bool(root and root['gate_pass'] and not root['hidden_exact'])
            row['uses_piece'] = bool(root and root['gate_pass'] and root['uses_piece'])
            row['final_found'] = bool(root and root['found']); row['final_wrong_bench'] = bool(root and root['wrong_bench'])
            row['work'] = round(work, 3); row['cap_binds'] = any(o < h for o, h in S.CAP_LOG)
            row['trace'] = trace
    except Exception as e:  # noqa: BLE001
        row['error'] = D2.error_label(e)
    return row


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    concepts, _ = KT.load(a.material)
    arms = [x for x in a.arms.split(',') if x]
    rows = KT._pool(chain_traced, [(a.material, c['id'], arm, L3.SECS, L3.RELEARN) for c in concepts for arm in arms], a.workers)
    rows.sort(key=lambda r: (r['id'], r['arm']))
    (out / 'trace.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    ref = None
    if a.ref and Path(a.ref).exists():
        ref = {(r['id'], r['arm']): r for r in (json.loads(l) for l in Path(a.ref).read_text(encoding='utf-8').splitlines() if l.strip())}
    s = T2.summarize(rows)
    if ref is not None:
        s['replay_matches'] = sum(all(r.get(k, 0) == ref.get((r['id'], r['arm']), {}).get(k, 0) for k in COUNTS + ('acquired',))
                                  for r in rows if 'error' not in r)
    (out / 'trace-summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    if s['errors']:
        print('harness fault: row errors'); sys.exit(2)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1); r.add_argument('--arms', default='SEEDED+H')
    r.add_argument('--ref', default=str(HERE / 'results' / 'run1' / 'rows.jsonl'))
    a = ap.parse_args(argv)
    {'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
