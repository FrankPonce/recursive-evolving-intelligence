"""LESSONS-2 trace (DIAGNOSIS.md; descriptive, after the result; the 40 concepts are now spent for development). Replays
the VISIBLE and SEEDED chains of run ls2 exactly (lessons2.chain's loop, the same arguments) and records each step:
position, kind, size, depth, children (total, bare, kept, failed), skip reason, and outcome (found, gate, exact on hidden,
kept, relearned, work). The replay check compares the per-concept counts with ls2's committed rows. Ids, flags and counts
only; never a program or a value.

  python trace2.py run --material DIR --out DIR [--workers N] [--arms VISIBLE,SEEDED]
"""
from __future__ import annotations

import argparse
import collections
import json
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
import lessons2 as L  # noqa: E402

COUNTS = ('taught_outer', 'taught_element', 'kept_outer', 'kept_element', 'kept_wrong', 'skip_bare', 'skip_repeat', 'offered', 'seeded')


def chain_traced(args):
    """lessons2.chain, step for step, plus a per-step trace (ids, flags, counts; never a program or a value)."""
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
            trace = []; status = {}
            for i, (st, (vis, hid, g1, g2)) in enumerate(prepared):
                last = i == len(prepared) - 1
                key = KT._dump(KT.at(w, st['path']))
                sub = KT.at(w, st['path']); kids = D.children(steps, i)
                t = {'i': i, 'root': last, 'kind': st['kind'], 'size': st['size'], 'depth': len(st['path']),
                     'children': len(kids), 'children_bare': sum(status.get(j) == 'bare' for j in kids),
                     'children_kept': sum(status.get(j) == 'kept' for j in kids),
                     'children_failed': sum(status.get(j) == 'failed' for j in kids)}
                trace.append(t)
                if last:
                    vis, hid, g1, g2 = cvis, chid, cg1, cg2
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
                own &= procs_all
                offered = own if arm in ('VISIBLE', 'SEEDED') else set()
                sl = []
                if arm == 'SEEDED' and offered:
                    try:
                        ti = ST.fmt_type(ST.infer_types(vis)[0])
                        sl = [(n, ['input']) for n in sorted(offered) if rei.learned_procedures[n]['types']['in'] == ti]
                    except Exception:  # noqa: BLE001
                        sl = []
                cnt['offered'] += len(offered); cnt['seeded'] += len(sl); t['offered'] = len(offered); t['seeded'] = len(sl)
                spent = None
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
                t.update(found=bool(rec['found']), gate=bool(rec['gate_pass']), exact=bool(rec['hidden_exact']), kept=False,
                         relearned=bool(rec.get('relearned')), work=round(spent, 3) if spent is not None else None)
                if p is not None:
                    label, name = KT.keep_step(rei, p, cases)
                    if name is not None:
                        t['kept'] = True; t['store'] = label
                        kept_names.add(name); kept_by_key[key] = name
                        if label == 'procedure':
                            procs_all.add(name)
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


def first_failure(row):
    """(class, step record) of the first taught step that was not kept, or ('acquired', None)."""
    if row.get('acquired'):
        return 'acquired', None
    for t in row['trace']:
        if 'skip' in t or t.get('kept'):
            continue
        if t['children'] - t['children_bare'] > t['children_kept']:
            cls = 'unreachable: a child piece missing'
        elif t['root']:
            cls = 'final join failed, all pieces kept' if not t['found'] else 'final join found, rejected by the gate'
        elif not t['found']:
            cls = 'not found in the work budget'
        elif not t['gate']:
            cls = 'found, rejected by the gate'
        else:
            cls = 'passed the gate, not stored'
        return cls, t
    return 'no failed step recorded', None


def summarize(rows, ls2=None):
    s = {'rows': len(rows), 'errors': dict(collections.Counter(r['error'] for r in rows if 'error' in r))}
    if ls2 is not None:
        s['replay_matches_ls2'] = sum(all(r.get(k, 0) == ls2.get((r['id'], r['arm']), {}).get(k, 0) for k in COUNTS + ('acquired',))
                                      for r in rows if 'error' not in r)
    for arm in sorted({r['arm'] for r in rows}):
        rs = [r for r in rows if r['arm'] == arm and 'error' not in r]
        firsts = [(first_failure(r), r) for r in rs]
        fails = [(c, t, r) for (c, t), r in firsts if c != 'acquired']
        a = {'concepts': len(rs), 'acquired': sum(r['acquired'] for r in rs),
             'first_failure': dict(collections.Counter(c for c, _, _ in fails)),
             'first_failure_kind': dict(collections.Counter(f"{c} | {t['kind']}" for c, t, _ in fails if t)),
             'first_failure_size': dict(sorted(collections.Counter(t['size'] for _, t, _ in fails if t).items())),
             'first_failure_io': dict(collections.Counter(f"{t.get('in')}->{t.get('out')}" for _, t, _ in fails if t)),
             'first_failure_children_kept': dict(collections.Counter(t['children_kept'] for _, t, _ in fails if t))}
        # one step from done: every taught step kept except exactly one (the root counts)
        failed_steps = {r['id']: sum(1 for t in r['trace'] if 'skip' not in t and not t.get('kept')) for r in rs if not r['acquired']}
        a['failed_steps_per_concept'] = dict(sorted(collections.Counter(min(v, 5) for v in failed_steps.values()).items()))
        a['one_step_from_done'] = sum(v == 1 for v in failed_steps.values())
        a['all_failed_steps'] = dict(collections.Counter(
            ('unreachable' if t['children'] - t['children_bare'] > t['children_kept'] else
             ('root ' if t['root'] else '') + ('not found' if not t['found'] else 'gate rejected' if not t['gate'] else 'not stored'))
            for r in rs if not r['acquired'] for t in r['trace'] if 'skip' not in t and not t.get('kept')))
        a['kept_wrong_steps_in_failed'] = sum(1 for r in rs if not r['acquired'] for t in r['trace'] if t.get('kept') and not t.get('exact'))
        a['bare_big_constant'] = sum(1 for r in rs for t in r['trace'] if t.get('skip') == 'bare' and t.get('big_constant'))
        a['work_not_found_steps'] = round(sum(t.get('work') or 0 for r in rs if not r['acquired'] for t in r['trace'] if 'skip' not in t and not t.get('found')), 1)
        s[arm] = a
    return s


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    concepts, _ = KT.load(a.material)
    arms = [x for x in a.arms.split(',') if x]
    rows = KT._pool(chain_traced, [(a.material, c['id'], arm, L.SECS, L.RELEARN) for c in concepts for arm in arms], a.workers)
    rows.sort(key=lambda r: (r['id'], r['arm']))
    (out / 'trace.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    ls2 = None
    if a.ls2 and Path(a.ls2).exists():
        ls2 = {(r['id'], r['arm']): r for r in (json.loads(l) for l in Path(a.ls2).read_text(encoding='utf-8').splitlines() if l.strip())}
    s = summarize(rows, ls2)
    (out / 'trace-summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    if s['errors']:
        print('harness fault: row errors'); sys.exit(2)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1); r.add_argument('--arms', default='VISIBLE,SEEDED')
    r.add_argument('--ls2', default=str(HERE / 'results' / 'run1' / 'rows.jsonl'))
    a = ap.parse_args(argv)
    {'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
