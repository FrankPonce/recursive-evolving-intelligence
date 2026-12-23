"""COMPONENT-1 stage 2 (PLAN.md; development check on LESSONS-3's spent 80). Three arms of LESSONS-3's chain, the same tree
and settings, rei.lessons.keep_step and rei.lessons.learn_staged in every arm (learn_staged without a stage is
killtest.learn step for step, and records the stage that built each step: `via`):

  SEEDED+H                  the baseline
  SEEDED+H+PIECES           on steps with own kept pieces, the piece-first search first (programs calling every piece;
                            rei.lessons.piece_first), then the solver on the rest of the step's 10 s
  SEEDED+H+PIECES+LEVEL3    the same, and on steps without pieces an open search to level 3 first (cap LEVEL3_CAP)

Rows hold ids, flags and counts only, plus a per-step log (step index, kind, stage, found, gate, exact, via).

  python comp1.py run --material DIR --out DIR [--workers N] [--targets results/stage1/targets.json]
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
import diag as D  # noqa: E402
import diag2 as D2  # noqa: E402
import killtest as KT  # noqa: E402
import lessons2 as L2M  # noqa: E402
import lessons3 as L3  # noqa: E402
from lessons3 import extra_gates, step_extra  # noqa: E402,F401
from rei import lessons as LS  # noqa: E402

ARMS = ('SEEDED+H', 'SEEDED+H+PIECES', 'SEEDED+H+PIECES+LEVEL3')


def chain(args):
    """One concept, one arm: LESSONS-2's chain (lessons2.chain's loop), plus A (lesson search) and B (counterexample
    retry) in the SEEDED+A and SEEDED+A+B arms. HIDDEN, VISIBLE and SEEDED call killtest.learn exactly as LESSONS-2."""
    spec, cid, arm, secs, relearn = args
    base, use_a, use_b, use_h = L3.ARM_SPEC['SEEDED+H']
    use_pieces = 'PIECES' in arm; use_level3 = 'LEVEL3' in arm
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
            steps_log = []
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
                        if not use_a and not use_b:                    # every arm: killtest.learn, step for step, + stages
                            own_all = set(own_offered) | set(own_libs)   # the step's own kept pieces (procedures, list pieces)
                            p, rec, spent, cases = LS.learn_staged(rei, S, vis, hid, g1, g2, secs, relearn,
                                                                   pieces=own_all if (use_pieces and own_all) else None,
                                                                   level3=bool(use_level3 and not own_all))
                            if rec.get('pre'):
                                cnt[f"pre_{rec['pre']}"] += 1; cnt[f"pre_{rec['pre']}_found"] += int(rec['pre_found'])
                                cnt[f"pre_{rec['pre']}_found_gate_rejected"] += int(rec['pre_found'] and rec['via_first'] == rec['pre'] and not rec['gate_pass'])
                            steps_log.append({'i': i, 'kind': st['kind'], 'root': last, 'pieces': len(own_all), 'pre': rec.get('pre'),
                                              'pre_found': rec.get('pre_found'), 'pre_level': rec.get('pre_level'),
                                              'found': rec['found'], 'gate': rec['gate_pass'], 'exact': rec['hidden_exact'],
                                              'via_first': rec.get('via_first'), 'via': rec.get('via')})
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
                    label, name = LS.keep_step(rei, p, cases)          # the store with the type fallback, every arm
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
            for sl_ in steps_log:                                  # kept: the step's program was stored
                sl_['kept'] = bool(sl_['gate'])
            row['steps'] = steps_log
    except Exception as e:  # noqa: BLE001
        row['error'] = D2.error_label(e)
    return row


def kill2(rows, targets):
    """Kill condition 2 on arm b (SEEDED+H+PIECES): the 17 target steps kept and exact; wrong first fits of the piece-first
    stage among the steps where it found a program; net per concept against the baseline."""
    b = {r['id']: r for r in rows if r['arm'] == 'SEEDED+H+PIECES' and 'error' not in r}
    tgt = {(t['id'], t['step']) for t in targets}
    st = [(cid, s) for cid, r in b.items() for s in r.get('steps', []) if (cid, s['i']) in tgt]
    kept_exact = sum(s['kept'] and s['exact'] for _, s in st)
    found = [s for r in b.values() for s in r.get('steps', []) if s.get('pre') == 'pieces' and s.get('pre_found')]
    rejected = sum(not s['gate'] for s in found)
    net = L2M.paired(rows, 'SEEDED+H+PIECES', 'SEEDED+H')
    reasons = []
    if kept_exact < 6: reasons.append(f'{kept_exact} of the target steps kept and exact (6 needed)')
    if found and rejected * 2 > len(found): reasons.append(f'wrong first fits {rejected} of {len(found)} (more than half)')
    if net['net'] <= 0: reasons.append(f"net {net['net']} (positive needed)")
    return {'targets_seen': len(st), 'targets_kept_exact': kept_exact, 'pieces_found': len(found), 'pieces_found_gate_rejected': rejected,
            'net': net, 'killed': bool(reasons), 'reasons': reasons}


def summarize(rows, targets):
    s = L2M.summarize(rows)
    for arm in ARMS:
        rs = [r for r in rows if r['arm'] == arm and 'error' not in r]
        if arm in s:
            for f in ('pre_pieces', 'pre_pieces_found', 'pre_pieces_found_gate_rejected', 'pre_level3', 'pre_level3_found',
                      'pre_level3_found_gate_rejected', 'store_failed'):
                s[arm][f] = sum(r.get(f, 0) for r in rs)
            s[arm]['via_kept'] = dict(collections.Counter(x.get('via') for r in rs for x in r.get('steps', []) if x['kept']))
    s['b_vs_a'] = L2M.paired(rows, 'SEEDED+H+PIECES', 'SEEDED+H')
    s['c_vs_b'] = L2M.paired(rows, 'SEEDED+H+PIECES+LEVEL3', 'SEEDED+H+PIECES')
    s['c_vs_a'] = L2M.paired(rows, 'SEEDED+H+PIECES+LEVEL3', 'SEEDED+H')
    s['kill2_b'] = kill2(rows, targets)
    return s


def write_outputs(out, rows, targets):
    """cmd_run's writing: the rows and the summary (printed as one line too)."""
    rows.sort(key=lambda r: (r['id'], r['arm']))
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    s = summarize(rows, targets)
    (out / 'summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    return s


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    targets = json.loads(Path(a.targets).read_text(encoding='utf-8')) if a.targets and Path(a.targets).exists() else []
    concepts, _ = KT.load(a.material)
    rows = KT._pool(chain, [(a.material, c['id'], arm, L3.SECS, L3.RELEARN) for c in concepts for arm in ARMS], a.workers)
    s = write_outputs(out, rows, targets)
    if s['errors']:
        print('harness fault: row errors'); sys.exit(2)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1); r.add_argument('--targets', default='')
    a = ap.parse_args(argv)
    {'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
