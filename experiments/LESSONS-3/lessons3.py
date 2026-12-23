"""LESSONS-3 (PLAN.md): LESSONS-2's chain on 80 fresh concepts with six arms, and a development check of A and A+B on
LESSONS-2's 40 (spent) concepts.

  CONTROL       no lesson (lessons2.control), at the largest chain work among the concept's arms (cap 300 s)
  HIDDEN        as sl1 / LESSONS-2
  VISIBLE       the step's own procedure pieces visible (LESSONS-2)
  SEEDED        VISIBLE plus those pieces seeded (LESSONS-2)
  SEEDED+H      SEEDED, and every procedure a visible piece calls stays visible (rei/lessons.py H)
  SEEDED+H+A    SEEDED+H, and each taught step with own pieces first runs the lesson search (A) for 5 of its 10 s
  SEEDED+H+A+B  SEEDED+H+A, and a gate rejection triggers counterexample retries (B) inside the step's work

Rows hold ids, flags and counts only.

  python lessons3.py witness --material DIR --out DIR
  python lessons3.py run --material DIR --out DIR [--workers N] [--arms ...] [--first40 DIR40]
  python lessons3.py summary --out DIR
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import random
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
import lessons2 as L2M  # noqa: E402
from rei import lessons as LS  # noqa: E402

SECS, RELEARN, DIRECT_CAP = (2.0, 1.0, 5.0) if os.environ.get('SMOKE') == '1' else (10.0, 5.0, 300.0)
ARM_SPEC = {'HIDDEN': ('HIDDEN', False, False, False), 'VISIBLE': ('VISIBLE', False, False, False),
            'SEEDED': ('SEEDED', False, False, False), 'SEEDED+H': ('SEEDED', False, False, True),
            'SEEDED+H+A': ('SEEDED', True, False, True), 'SEEDED+H+A+B': ('SEEDED', True, True, True),
            'SEEDED+A': ('SEEDED', True, False, False), 'SEEDED+A+B': ('SEEDED', True, True, False)}   # the last two: not run
ALL_ARMS = ('HIDDEN', 'VISIBLE', 'SEEDED', 'SEEDED+H', 'SEEDED+H+A', 'SEEDED+H+A+B')


def extra_gates(spec, c, seen_cases):
    """Gate rounds 3 and 4 of the concept for B: the custodian's draw_hidden with its own seeds, excluding every input
    already drawn (the empty list may be asked again, as in the kill test's gate)."""
    concepts, mods = KT.load(spec); m = mods[c['module']]; sid = c.get('source_id', c['id'])
    seen = [x['input'] for x in seen_cases]; out = []
    for rnd in (3, 4):
        g = [{'input': x, 'output': y} for x, y, _ in m.draw_hidden(sid, random.Random(KT._seed(c['id'], 'gate', rnd)), n=KT.N_FINAL,
                                                                    exclude=[x for x in seen if x != []])]
        seen += [x['input'] for x in g]; out.append(g)
    return out[0], out[1]


def step_extra(w, st, extra, earlier, ex, hr, higher, salt):
    """The step's gate rounds 3 and 4: its scope's values on the concept's extra gate inputs, without inputs the step's
    earlier sets (visible, hidden, gates 1 and 2) already hold."""
    xs = [[], [], [x['input'] for x in extra[0]], [x['input'] for x in extra[1]]]
    _, _, g3, g4 = KT.step_cases(w, st, xs, ex, hr, higher, (salt, 'extra'))
    seen = {KT._dump(c['input']) for s in earlier for c in s}
    return [c for c in g3 if KT._dump(c['input']) not in seen], [c for c in g4 if KT._dump(c['input']) not in seen]


def chain(args):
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
                    label, name = KT.keep_step(rei, p, cases)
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


def summarize(rows, arms_order=ALL_ARMS):
    s = L2M.summarize(rows)
    for arm in [a for a in arms_order if a in s.get('arms', [])]:
        rs = [r for r in rows if r['arm'] == arm and 'error' not in r]
        for f in ('a_found', 'a_seeds', 'b_rounds', 'b_steps_retried', 'teacher_answers', 'h_helpers', 'lib_calls_proc'):
            if any(f in r for r in rs):
                s[arm][f] = sum(r.get(f, 0) for r in rs)
    pairs = [('SEEDED+H+A+B', 'SEEDED'), ('SEEDED+H', 'SEEDED'), ('SEEDED+H+A', 'SEEDED'), ('SEEDED+H+A', 'SEEDED+H'),
             ('SEEDED+H+A+B', 'SEEDED+H+A'), ('VISIBLE', 'HIDDEN'), ('SEEDED', 'VISIBLE'), ('SEEDED+H+A+B', 'HIDDEN'),
             ('SEEDED+H+A+B', 'CONTROL'), ('VISIBLE', 'CONTROL'), ('HIDDEN', 'CONTROL')]
    for a, b in pairs:
        if a in s['arms'] and b in s['arms']:
            s[f'{a}_vs_{b}'] = L2M.paired(rows, a, b)
    return s


def verdicts(s, pooled=None):
    """PLAN.md's rule, written before the run."""
    if s['errors'] or (s.get('witness_check') and s['witness_check']['exact'] != s['witness_check']['witnesses']):
        return {'fix': 'INVALID', 'visible': 'INVALID', 'visible_pooled': 'INVALID'}
    fx = s.get('SEEDED+H+A+B_vs_SEEDED'); vh = s.get('VISIBLE_vs_HIDDEN')
    out = {'fix': 'NOT RUN' if fx is None else ('GO' if fx['net'] > 0 and fx['p_one_sided'] < 0.05 else
                                              'PROMISING' if fx['net'] > 0 else 'NOT POSITIVE'),
           'visible': 'NOT RUN' if vh is None else ('CONFIRMED' if vh['net'] > 0 and vh['p_one_sided'] < 0.05 else
                                                   'PROMISING' if vh['net'] > 0 else 'NOT POSITIVE')}
    if pooled is not None:
        out['visible_pooled'] = 'CONFIRMED (pooled, second look, alpha 0.025)' if pooled['net'] > 0 and pooled['p_one_sided'] < 0.025 else \
            ('PROMISING (pooled)' if pooled['net'] > 0 else 'NOT POSITIVE (pooled)')
    return out


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    concepts, _ = KT.load(a.material)
    arms = [x for x in a.arms.split(',') if x]
    rows = KT._pool(chain, [(a.material, c['id'], arm, a.secs, a.relearn) for c in concepts for arm in arms], a.workers)
    if not a.no_control:
        most = collections.defaultdict(float)
        for r in rows:
            most[r['id']] = max(most[r['id']], r.get('work', 0.0))
        rows += KT._pool(L2M.control, [(a.material, c['id'], max(a.secs, min(a.direct_cap, most[c['id']])), a.relearn) for c in concepts], a.workers)
    rows.sort(key=lambda r: (r['id'], r['arm']))
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    cmd_summary(a)


def cmd_summary(a):
    out = Path(a.out)
    rows = [json.loads(l) for l in (out / 'rows.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    if getattr(a, 'merge', None) and Path(a.merge).exists():           # dev check: ls2's arms, same concepts, merged
        have = {(r['id'], r['arm']) for r in rows}
        rows += [r for r in (json.loads(l) for l in Path(a.merge).read_text(encoding='utf-8').splitlines() if l.strip())
                 if (r['id'], r['arm']) not in have]
    s = summarize(rows)
    wf = out / 'witness.json'
    s['witness_check'] = json.loads(wf.read_text(encoding='utf-8')) if wf.exists() else None
    pooled = None
    if getattr(a, 'pool_with', None) and Path(a.pool_with).exists():
        first = [json.loads(l) for l in Path(a.pool_with).read_text(encoding='utf-8').splitlines() if l.strip()]
        pooled = L2M.paired(first + rows, 'VISIBLE', 'HIDDEN'); s['VISIBLE_vs_HIDDEN_pooled'] = pooled
    s['verdicts'] = verdicts(s, pooled)
    (out / 'summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    if s['errors']:
        print('harness fault: row errors'); sys.exit(2)
    if os.environ.get('SMOKE') == '1' and getattr(a, 'smoke_check', False):
        a_found = s.get('SEEDED+H+A', {}).get('a_found', 0) + s.get('SEEDED+H+A+B', {}).get('a_found', 0)
        b_rounds = s.get('SEEDED+H+A+B', {}).get('b_rounds', 0)
        h = s.get('SEEDED+H', {}).get('h_helpers', 0)
        print(f'smoke: helpers made visible {h}')
        print(f'smoke: lesson search found {a_found} steps, counterexample rounds {b_rounds}')
        if not a_found or not b_rounds:
            print('smoke check failed: A or B did nothing on the toys'); sys.exit(3)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1); r.add_argument('--arms', default=','.join(ALL_ARMS))
    r.add_argument('--secs', type=float, default=SECS); r.add_argument('--relearn', type=float, default=RELEARN)
    r.add_argument('--direct-cap', type=float, default=DIRECT_CAP); r.add_argument('--no-control', action='store_true')
    r.add_argument('--pool-with', default=None); r.add_argument('--smoke-check', action='store_true')
    r.add_argument('--merge', default=None)
    s = sub.add_parser('summary'); s.add_argument('--out', required=True); s.add_argument('--pool-with', default=None)
    s.add_argument('--merge', default=None)
    w = sub.add_parser('witness'); w.add_argument('--material', required=True); w.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    {'run': cmd_run, 'summary': cmd_summary, 'witness': KT.cmd_witness}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
