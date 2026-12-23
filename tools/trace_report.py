"""TRACE-LOOP before/after trace report (experiments/TRACE-LOOP/PLAN-B.md). Two bench_mode runs at REI_OBSERVE=DETAILED
on the same tasks; one screen of per-stage and per-task differences, everything else in a JSON file. Aggregates only:
task ids, stage names, counts. Never a program or a task input.

  python3 tools/trace_report.py BEFORE AFTER --io-dir D --io-glob G [--arm-before A] [--arm-after B]
        [--accounting-pair OLD,NEW [--relabeled S1,S2]] [--profile-comparison] --json out.json

Refuses runs that differ in task ids, budget or backend. A different accounting label needs --accounting-pair naming
both (spent/allotted of the relabeled stages is then marked not comparable); a different profile needs
--profile-comparison (the gained/lost table is then a profile comparison, not a change of default).
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / 'tools', ROOT / 'experiments' / 'FAILURE-PROFILER', ROOT / 'experiments' / 'EXT-3'):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

PREDICTION = 'REI makes no explicit prediction in task solving today'
NV_NATIVE = 'not visible (native)'
NV_NONE = 'not visible (no Python enumerator)'
HOOK_FIELDS = ('repeats_executed', 'repeats_prunable', 'repeats_needed_execution', 'prunable_share_of_repeats',
               'lib_tried_mean', 'exhausted_fit_kept_before', 'exhausted_fit_at_crossing')
KEY_FIELDS = ('full_fit_not_returned', 'failed_mask_pair_covers')


# ---- loading ----------------------------------------------------------------------------------------------------------
def run_info(run_dir, arm=None):
    import profiler as P
    cfg = json.loads((Path(run_dir) / 'config.json').read_text(encoding='utf-8'))
    arms = cfg.get('arms') or []
    arm = arm or (arms[0] if len(arms) == 1 else None)
    if arm is None:
        sys.exit(f'{run_dir}: several arms {arms}; name one')
    rows = P.load_rows(run_dir, arm)
    eps, _ = P.load_episodes(run_dir)
    acc = sorted({str(r.get('accounting')) for r in rows.values()})
    return {'dir': str(run_dir), 'arm': arm, 'rows': rows, 'eps': eps, 'budget': cfg.get('budget'),
            'backend': (cfg.get('applied') or {}).get('backend') or cfg.get('backend'), 'accounting': acc,
            'profile': profile_of(arm)}


def profile_of(arm):
    try:
        import bench_mode as B
        spec = B.ARMS[B.base_arm(arm)]
        return spec[1] if spec[0] == 'PROFILE' else 'lifelong'
    except Exception:  # noqa: BLE001
        return None


def stage_runs(events):
    """Per STRATEGY_FINISHED with a matching start: source, outputs, spent units, allotted seconds."""
    starts = {(e.get('_ep'), e['event']): e for e in events if e['kind'] == 'STRATEGY_STARTED'}
    out = []
    for e in events:
        if e['kind'] != 'STRATEGY_FINISHED':
            continue
        o = e.get('outputs') or {}
        if o.get('skipped'):
            out.append({'src': e.get('source'), 'skipped': True, 'o': o, 'spent': 0, 'allot': 0}); continue
        s = starts.get((e.get('_ep'), (e.get('deps') or [None])[0]))
        if s is None:
            continue
        si = s.get('inputs') or {}
        allot = si.get('cap_given_s', si.get('seconds'))
        out.append({'src': e.get('source'), 'skipped': False, 'o': o,
                    'spent': (e.get('work_units') or 0) - (s.get('work_units') or 0), 'allot': allot})
    return out


def offers(events):
    return [e.get('outputs') or {} for e in events if e['kind'] == 'MEMORY_RETRIEVED' and e.get('source') == 'library-offer']


def lib_used(r, events):
    """Library names (offered to the solve) called by the returned program."""
    try:
        from rei.solver import calls
        p = json.loads(r['program']) if isinstance(r.get('program'), str) else r.get('program')
        names = set()
        for o in offers(events):
            names |= set(o.get('offered_names') or []) | set(o.get('library_names') or [])
        return sorted(calls(p) & names) if p is not None else []
    except Exception:  # noqa: BLE001
        return []


def solved(r):
    return bool(r and r.get('found') and r.get('hidden_kernel'))


def wrong(r):
    return bool(r and r.get('found') and r.get('fit') and r.get('hidden_kernel') is False)


# ---- the report -------------------------------------------------------------------------------------------------------
def stage_table(run, other, scale):
    rows, oth = run['rows'], other['rows']
    agg = collections.defaultdict(lambda: collections.Counter())
    ratios = collections.defaultdict(list)
    tried = collections.defaultdict(list); offered = collections.defaultdict(list)
    for tid, evs in run['eps'].items():
        offs = offers(evs)
        off_n = max((o.get('offered') or 0 for o in offs), default=0)
        for s in stage_runs(evs):
            a = agg[s['src']]; o = s['o']
            a['runs'] += 1
            if s['skipped']:
                a['skipped'] += 1; continue
            a['spent_units'] += s['spent'] or 0
            if s['allot']:
                a['allot_units'] += s['allot'] * scale
                ratios[s['src']].append((s['spent'] or 0) / (s['allot'] * scale))
            a['finds'] += bool(o.get('found'))
            g, n = o.get('generated'), o.get('new_behaviours')
            if g and n is not None:
                a['generated'] += g; a['new'] += n
            for k in ('rep_executed', 'rep_repeats', 'rep_prunable'):
                a[k] += o.get(k) or 0
            a['executed_counter'] += o.get('executed') or 0
            a['hook_seen'] += (o.get('rep_executed') or 0) > 0
            a['keys_seen'] += o.get('partial_cases') is not None or o.get('partial_full') is not None
            if o.get('lib_tried') is not None:
                tried[s['src']].append(o['lib_tried']); offered[s['src']].append(off_n)
            if o.get('stop') == 'exhausted' and o.get('fit_kept_at') == 'before':
                a['exhausted_fit_kept_before'] += 1
            if o.get('stop') == 'exhausted' and o.get('fit_kept_at') == 'crossing':
                a['exhausted_fit_at_crossing'] += 1
            if (o.get('partial_full') or 0) > 0 and not o.get('found') and not (rows.get(tid) or {}).get('found'):
                a['full_fit_not_returned'] += 1          # native keys included (partial_full sees them; fit_kept_at does not)
            if not solved(rows.get(tid)) and o.get('mask_pair_covers'):
                a['failed_mask_pair_covers'] += 1
    via = collections.defaultdict(lambda: collections.Counter())
    for tid, r in rows.items():
        v = r.get('via')
        if r.get('found') and r.get('fit'):
            via[v]['visible_fits'] += 1; via[v]['hidden_valid'] += solved(r)
            if solved(r) and not solved(oth.get(tid)):
                via[v]['unique_observed'] += 1
            if lib_used(r, run['eps'].get(tid, [])):
                via[v]['lib_used_tasks'] += 1
    out = {}
    for src in sorted(set(agg) | {v for v in via if v}):
        a = agg.get(src, collections.Counter()); v = via.get(src, collections.Counter()); rr = ratios.get(src, [])
        out[src] = {
            'runs': a['runs'], 'skipped': a['skipped'],
            'spent_over_allotted': round(a['spent_units'] / a['allot_units'], 3) if a['allot_units'] else None,
            'spent_over_allotted_median': round(statistics.median(rr), 3) if rr else None,
            'runs_over_1_5x': sum(x > 1.5 for x in rr), 'finds': a['finds'],
            'unique_finds_observed': v['unique_observed'], 'visible_fits': v['visible_fits'], 'hidden_valid': v['hidden_valid'],
            'survival': round(v['hidden_valid'] / v['visible_fits'], 3) if v['visible_fits'] else None,
            'repeated_share': round(1 - a['new'] / a['generated'], 4) if a['generated'] else None,
            'repeats_executed': a['rep_repeats'], 'repeats_prunable': a['rep_prunable'],
            'repeats_needed_execution': a['rep_repeats'] - a['rep_prunable'],
            'prunable_share_of_repeats': round(a['rep_prunable'] / a['rep_repeats'], 4) if a['rep_repeats'] else None,
            'hook_coverage': round(a['rep_executed'] / a['executed_counter'], 3) if a['executed_counter'] else None,
            'lib_offered_mean': round(statistics.mean(offered[src]), 2) if offered.get(src) else None,
            'lib_tried_mean': round(statistics.mean(tried[src]), 2) if tried.get(src) else None,
            'lib_used_tasks': v['lib_used_tasks'],
            'exhausted_fit_kept_before': a['exhausted_fit_kept_before'], 'exhausted_fit_at_crossing': a['exhausted_fit_at_crossing'],
            'failed_mask_pair_covers': a['failed_mask_pair_covers'],
            'full_fit_not_returned': a['full_fit_not_returned']}
        nv = NV_NATIVE if 'native' in str(run.get('backend')) else NV_NONE
        if not a['hook_seen']:                  # the per-candidate hook sees Python enumerators only
            out[src].update({k: nv for k in HOOK_FIELDS})
        if not a['keys_seen']:                  # held fits and masks need kept behaviour keys (native bidir keeps none)
            out[src].update({k: nv for k in KEY_FIELDS})
    return out


def task_table(before, after):
    rb, ra = before['rows'], after['rows']
    gained = [t for t in ra if solved(ra[t]) and not solved(rb.get(t))]
    lost = [t for t in rb if solved(rb[t]) and not solved(ra.get(t))]

    def crossing(run, tid):
        last = None
        for s in stage_runs(run['eps'].get(tid, [])):
            if s['o'].get('stop') == 'exhausted':
                last = s['src']
        return last
    g_by = collections.Counter(ra[t].get('via') for t in gained)
    l_by = collections.Counter((rb[t].get('via'), crossing(after, t)) for t in lost)
    wb, wa = sum(wrong(r) for r in rb.values()), sum(wrong(r) for r in ra.values())
    hb, ha = sum(solved(r) for r in rb.values()), sum(solved(r) for r in ra.values())
    return {'hidden_valid': [hb, ha], 'wrong_fits': [wb, wa], 'gained': len(gained), 'lost': len(lost),
            'gained_by_stage': dict(g_by), 'lost_by_stage_before_and_crossing_after': {f'{a} / {b}': n for (a, b), n in l_by.items()},
            'adoption_score': (ha - hb) - 2 * (wa - wb), 'gained_ids': sorted(gained), 'lost_ids': sorted(lost)}


def check(before, after, a):
    notes = []
    if set(before['rows']) != set(after['rows']):
        sys.exit('refused: the runs cover different tasks')
    if before['budget'] != after['budget']:
        sys.exit(f"refused: budgets differ ({before['budget']} vs {after['budget']})")
    if before['backend'] != after['backend']:
        sys.exit(f"refused: backends differ ({before['backend']} vs {after['backend']})")
    if before['accounting'] != after['accounting']:
        pair = (a.accounting_pair or '').split(',')
        if sorted(pair) != sorted([','.join(before['accounting']), ','.join(after['accounting'])]):
            sys.exit(f"refused: accounting differs ({before['accounting']} vs {after['accounting']}); "
                     f"pass --accounting-pair naming both labels")
        rel = a.relabeled or 'every stage'
        notes.append(f"accounting {before['accounting']} -> {after['accounting']}: spent/allotted of {rel} is not comparable across the two")
    if before['profile'] != after['profile']:
        if not a.profile_comparison:
            sys.exit(f"refused: profiles differ ({before['profile']} vs {after['profile']}); pass --profile-comparison")
        notes.append(f"profile comparison ({before['profile']} vs {after['profile']}): gained/lost is not a change of default")
    return notes


def screen(rep):
    L = []
    t = rep['tasks']
    L.append(f"TRACE REPORT  before {rep['before']['arm']} ({rep['before']['profile']})  after {rep['after']['arm']} ({rep['after']['profile']})")
    for n in rep['notes']:
        L.append(f'NOTE: {n}')
    L.append(f"hidden-valid {t['hidden_valid'][0]} -> {t['hidden_valid'][1]}   wrong fits {t['wrong_fits'][0]} -> {t['wrong_fits'][1]}   "
             f"gained {t['gained']} lost {t['lost']}   adoption score {t['adoption_score']:+d}")
    L.append(f"  gained by stage: {t['gained_by_stage']}   lost (stage before / crossing after): {t['lost_by_stage_before_and_crossing_after']}")
    L.append('stage            runs   sp/al  finds  via uniqO surv   rep%  prun%(cov)  lib off/try/used  lostfit heldfit')
    for side in ('before', 'after'):
        L.append(f'-- {side}')
        for src, s in rep['stages'][side].items():
            def f(x, w, d=2):
                if isinstance(x, str) and x.startswith('not visible'):
                    return f"{'n/v':>{w}}"
                return f'{x:>{w}.{d}f}' if isinstance(x, (int, float)) and x is not None and not isinstance(x, bool) else f"{'-':>{w}}"
            def pct(x):
                return x if isinstance(x, str) else (x and 100 * x)

            def iv(x, w):
                return f"{'n/v':>{w}}" if isinstance(x, str) else f'{x:>{w}}'
            pr = f"{f(pct(s['prunable_share_of_repeats']), 5, 1)}({f(s['hook_coverage'], 4)})"
            L.append(f"{str(src)[:16]:16s} {s['runs']:>5} {f(s['spent_over_allotted'], 6)} {s['finds']:>5} {s['visible_fits']:>4} {s['unique_finds_observed']:>5} "
                     f"{f(s['survival'], 5)} {f(s['repeated_share'] and 100 * s['repeated_share'], 5, 1)}  {pr:>10}  "
                     f"{f(s['lib_offered_mean'], 4, 1)}/{f(s['lib_tried_mean'], 4, 1)}/{s['lib_used_tasks']:<3}  {iv(s['exhausted_fit_kept_before'], 4)}"
                     f"  {iv(s['full_fit_not_returned'], 6)}")
    L.append("finds = stage runs that found a program, nested runs included (MH2 alternatives, component runs); via = final answers "
             "credited to the stage. Rows with 0 runs (multihyp:*, neuro_c2) have no stage events of their own: their answers come from "
             "runs counted under the inner stage")
    L.append("uniqO = unique finds, observed (solved here, not in the other run), not marginal; marginal needs tools/trace_loo.py")
    L.append("lostfit = exhausted after a Python enumerator kept the target; heldfit = stage reported a full visible fit (native keys "
             "included), did not return it, and the solve returned no program")
    L.append("n/v = not visible: the per-candidate hook sees Python enumerators only (native search: 'not visible (native)'); "
             "heldfit needs kept behaviour keys (native bidir keeps none). For these columns run a Python-backend sample")
    if rep.get('why_missed'):
        import why_report as WR
        y = rep['why_missed']; L += WR.lines([('before', y['before']), ('after', y['after'])]); L.append(f"moves: {y['moves']}")
    L.append(f'prediction error: {PREDICTION}')
    return '\n'.join(L)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('before'); ap.add_argument('after'); ap.add_argument('--io-dir'); ap.add_argument('--io-glob')
    ap.add_argument('--arm-before'); ap.add_argument('--arm-after'); ap.add_argument('--accounting-pair')
    ap.add_argument('--relabeled'); ap.add_argument('--profile-comparison', action='store_true'); ap.add_argument('--json')
    a = ap.parse_args(argv)
    from rei import work
    before, after = run_info(a.before, a.arm_before), run_info(a.after, a.arm_after)
    notes = check(before, after, a)
    rep = {'before': {k: before[k] for k in ('dir', 'arm', 'budget', 'backend', 'accounting', 'profile')},
           'after': {k: after[k] for k in ('dir', 'arm', 'budget', 'backend', 'accounting', 'profile')},
           'notes': notes, 'prediction_error': PREDICTION,
           'stages': {'before': stage_table(before, after, work.SCALE), 'after': stage_table(after, before, work.SCALE)},
           'tasks': task_table(before, after)}
    import why_report as WR                      # WHY-MISSED: one more table when both runs carry its records
    wb, wa = WR.load(a.before), WR.load(a.after)
    if wb and wa:
        rep['why_missed'] = {'before': WR.count(wb), 'after': WR.count(wa), 'moves': WR.moves(wb, wa)}
    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=1, default=str), encoding='utf-8')
    print(screen(rep))
    return rep


if __name__ == '__main__':
    main(sys.argv[1:])
