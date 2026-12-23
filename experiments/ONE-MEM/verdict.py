"""ONE-MEM verdict under the frozen rule (PLAN.md): the owner's net-gain rule (docs/methodology.md, "Net gain instead of a
fixed minimum"). Scores ONE-MEM (this job's 8 streams) against ONE (lr1's rows on 77db0c3, the lifelong default's record,
same runner and code path) with cascade.py's _metrics: right = learn hidden-valid + cold + L3 + controls; wrong = found but
not hidden-valid. Score = extra right - 2 x extra wrong.

    python -I experiments/ONE-MEM/verdict.py --runs RUN_DIR --det DET_DIR --ref LR1_ONE_DIR [--unit-ok 1] [--out v.json]
                                             [--n-streams 8] [--n-sessions 8]
RUN_DIR: ONE-MEM__<stream>.jsonl (8 streams) and ONE__S0-S3_XYZW.jsonl (the identity stream); DET_DIR: ONE-MEM__S0-S3_XYZW
rerun; LR1_ONE_DIR: lr1's ONE__<stream>.jsonl (the ONE arm).
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCALE = 10 ** 11
BOUND = round(0.05 * SCALE)
N_STREAMS = N_SESSIONS = 8
ALPHA = 0.05                  # one-sided, one candidate
DET_KEYS = ('kind', 'si', 'phase', 'task_id', 'units', 'fit', 'via', 'prog', 'hidden_ok', 'library_new')
STAGES = ('deduce', 'bidir', 'decompose-v1', 'conceptgraph-v1', 'macfac-v1')


def module(path):
    spec = importlib.util.spec_from_file_location(path.stem + '_v', path); m = importlib.util.module_from_spec(spec)
    argv = sys.argv; sys.argv = [argv[0]]; spec.loader.exec_module(m); sys.argv = argv
    return m


def load(p):
    with open(p, encoding='utf-8') as fh:
        return [json.loads(l) for l in fh if l.strip()]


def streams_of(d, arm):
    return {p.name.split('__', 1)[1][:-6]: load(p) for p in sorted(Path(d).glob(f'{arm}__*.jsonl'))}


def outcome(r):
    return 'right' if r['hidden_ok'] else 'wrong' if r['fit'] else 'none'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', required=True); ap.add_argument('--det', required=True); ap.add_argument('--ref', required=True)
    ap.add_argument('--unit-ok', default='1'); ap.add_argument('--out')
    ap.add_argument('--same-tree', action='store_true', help='RERUN: the ONE reference was run on this tree (8 streams); no identity gate')
    ap.add_argument('--n-streams', type=int, default=N_STREAMS); ap.add_argument('--n-sessions', type=int, default=N_SESSIONS)
    a = ap.parse_args(argv)
    C = module(HERE.parent / 'MBX-A0-S0-diagnostics' / 'cascade.py')
    A = {'ONE': streams_of(a.ref, 'ONE'), 'ONE-MEM': streams_of(a.runs, 'ONE-MEM')}
    names = sorted(A['ONE-MEM']); key = lambda r: (r['si'], r['phase'], r['task_id'])
    if a.n_streams != N_STREAMS:                      # smoke: compare only the streams this job ran
        A['ONE'] = {s: v for s, v in A['ONE'].items() if s in names}

    def score(rs):
        m = C._metrics(rs); return m['learn_hidden'] + m['cold'] + m['l3'] + m['controls'], m['learn_wrong'] + m['exam_wrong']
    adopt = lambda x, y: (x[0] - y[0]) - 2 * (x[1] - y[1])

    # ---- gates -----------------------------------------------------------------------------------------------------------
    pick = lambda rs: [{k: r.get(k) for k in DET_KEYS} for r in rs]
    gates = {'unit suite (run alone, before the arms)': a.unit_ok == '1',
             f'{a.n_streams} ONE-MEM streams, all present in the ONE reference': len(names) == a.n_streams and all(s in A['ONE'] for s in names),
             f'{a.n_sessions} sessions in every stream': all(sum(r['kind'] == 'session' for r in rs) == a.n_sessions for x in A for rs in A[x].values()),
             'the same solves in both arms': all([key(r) for r in A['ONE-MEM'].get(s, []) if r['kind'] == 'solve'] ==
                                                 [key(r) for r in A['ONE'][s] if r['kind'] == 'solve'] for s in names),
             'no solve ended in an error': all(not str(r.get('via') or '').startswith('error:') for x in A for rs in A[x].values() for r in rs
                                               if r['kind'] == 'solve')}
    viol = {x: sum(1 for rs in A[x].values() for r in rs if r['kind'] == 'solve' and r['units'] > r['effective_allowance_units'] + BOUND) for x in A}
    gates['charged work: no solve above its allowance + 0.05 s (ONE-MEM: search + recall)'] = all(v == 0 for v in viol.values())
    det = {s: pick(rs) == pick(A['ONE-MEM'].get(s, [])) for s, rs in streams_of(a.det, 'ONE-MEM').items()}
    gates['determinism: the ONE-MEM rerun is identical'] = bool(det) and all(det.values())
    ref_all = streams_of(a.ref, 'ONE')
    ident = {s: pick(rs) == pick(ref_all.get(s, [])) for s, rs in streams_of(a.runs, 'ONE').items()}
    if not a.same_tree:
        gates["identity: this job's ONE stream equals lr1's ONE rows (the reference is valid)"] = bool(ident) and all(ident.values())

    # ---- the rule -----------------------------------------------------------------------------------------------------------
    per = {x: {s: score(A[x][s]) for s in names if s in A[x]} for x in A}
    tot = {x: score([r for rs in A[x].values() for r in rs]) for x in A}
    sc_streams = {s: adopt(per['ONE-MEM'][s], per['ONE'][s]) for s in names if s in per['ONE-MEM']}
    sc = adopt(tot['ONE-MEM'], tot['ONE']); positive = sum(v > 0 for v in sc_streams.values())
    # without exact recall: every ONE-MEM row answered by exact recall takes ONE's outcome on that row
    def no_recall(s):
        one = {key(r): r for r in A['ONE'][s] if r['kind'] == 'solve'}
        return [one[key(r)] if r['kind'] == 'solve' and r.get('via') == 'recall' else r for r in A['ONE-MEM'][s]]
    sc_norecall = adopt(score([r for s in names if s in A['ONE-MEM'] for r in no_recall(s)]), tot['ONE'])

    def count(x, pred):
        return sum(1 for rs in A[x].values() for r in rs if r['kind'] == 'solve' and pred(r))
    ctrl = {x: [sum(1 for rs in A[x].values() for r in rs if r['kind'] == 'solve' and r['phase'] == 'eval' and r['level'] == 'control'
                    and r['si'] == i and r['hidden_ok']) for i in range(a.n_sessions)] for x in A}
    # paired items: DISTINCT TASKS (each task's net over all its rows in all streams; repeats are one item)
    from math import comb
    task_net = {}
    groups_net = {}
    for s in names:
        one = {key(r): r for r in A['ONE'][s] if r['kind'] == 'solve'}
        for r in A['ONE-MEM'][s]:
            if r['kind'] != 'solve' or key(r) not in one:
                continue
            o = one[key(r)]
            d = (int(r['hidden_ok']) - int(o['hidden_ok'])) - 2 * (int(r['fit'] and not r['hidden_ok']) - int(o['fit'] and not o['hidden_ok']))
            task_net[r['task_id']] = task_net.get(r['task_id'], 0) + d
            g = f"{r['phase'] if r['phase'] != 'eval' else 'eval'} L{r['level']}"
            groups_net[g] = groups_net.get(g, 0) + d
    pos = sum(v > 0 for v in task_net.values()); neg = sum(v < 0 for v in task_net.values()); n = pos + neg
    p_task = sum(comb(n, k) for k in range(pos, n + 1)) / 2 ** n if n else 1.0
    spos = sum(v > 0 for v in sc_streams.values()); sneg = sum(v < 0 for v in sc_streams.values()); sn = spos + sneg
    p_stream = sum(comb(sn, k) for k in range(spos, sn + 1)) / 2 ** sn if sn else 1.0
    rule = {'net score against ONE above 0': sc > 0,
            f'one-sided paired sign test over distinct tasks that change, p < {ALPHA}': p_task < ALPHA}
    if not all(gates.values()):
        verdict = 'NO VERDICT (gate failed: ' + '; '.join(k for k, v in gates.items() if not v) + ')'
    elif all(rule.values()):
        verdict = 'GOES FORWARD: ONE+MEMORY to stage 2 (spent F0-F7, custodian-run)'
    elif sc > 0:
        verdict = 'PROMISING (net above 0, sign test not significant): collect more items or improve once'
    else:
        verdict = 'DROPPED (net not above 0)'
    worse = sorted(g for g, v in groups_net.items() if v < 0)
    verdict += f' | score without exact recall: {sc_norecall:+d}' + (f' | sets that get worse: {", ".join(worse)}' if worse else '')
    if (a.n_streams, a.n_sessions) != (N_STREAMS, N_SESSIONS):
        verdict = f'NOT A VERDICT (smoke: {a.n_streams} streams x {a.n_sessions} sessions): ' + verdict
    l3 = {x: count(x, lambda r: r['phase'] == 'eval' and r['level'] == 3 and r['hidden_ok']) for x in A}

    # ---- reports -----------------------------------------------------------------------------------------------------------
    groups = {'gains': {}, 'losses': {}}; gtasks = {'gains': {}, 'losses': {}}; trans = {}; ttasks = {}
    for s in names:
        one = {key(r): r for r in A['ONE'][s] if r['kind'] == 'solve'}
        for r in A['ONE-MEM'].get(s, []):
            if r['kind'] != 'solve':
                continue
            o = one[key(r)]; t = f'{outcome(o)} -> {outcome(r)}'
            if outcome(o) != outcome(r):
                trans[t] = trans.get(t, 0) + 1; ttasks.setdefault(t, set()).add(r['task_id'])
            if r['hidden_ok'] and not o['hidden_ok']:
                g = ('same task seen before (exact recall)' if r.get('exact_recall') and r.get('exact_same_task') else
                     'memory of a related task' if r.get('exact_recall') or (r.get('used_memories') or 0) > 0 else 'neither')
                groups['gains'][g] = groups['gains'].get(g, 0) + 1; gtasks['gains'].setdefault(g, set()).add(r['task_id'])
            if o['hidden_ok'] and not r['hidden_ok']:
                g = ('memories were activated' if (r.get('activated') or 0) > 0 or r.get('fit') and (r.get('used_memories') or 0) > 0 else
                     'recall work only' if (r.get('recall_units') or 0) > 0 else 'neither')
                groups['losses'][g] = groups['losses'].get(g, 0) + 1; gtasks['losses'].setdefault(g, set()).add(r['task_id'])
    mem_rows = [r for rs in A['ONE-MEM'].values() for r in rs if r['kind'] == 'solve']
    wrong_mem = [r for r in mem_rows if r['fit'] and not r['hidden_ok'] and ((r.get('used_memories') or 0) > 0 or r.get('via') == 'recall')]
    last = [r for r in mem_rows if r['si'] == a.n_sessions - 1]
    act = [r for r in mem_rows if (r.get('activated') or 0) > 0]; noact = [r for r in mem_rows if not (r.get('activated') or 0)]
    stage_mean = lambda rs: {st: round(sum((r.get('stage_units') or {}).get(st, 0) for r in rs) / len(rs) / SCALE, 4) if rs else None for st in STAGES}
    rep = {
        'verdict': verdict, 'gates': gates, 'rule': rule,
        'score ONE-MEM vs ONE': {'total': sc, 'per stream': sc_streams, 'positive streams': positive, 'without exact recall': sc_norecall},
        'paired sign test, distinct tasks (the rule)': {'tasks better': pos, 'tasks worse': neg, 'p one-sided': round(p_task, 6)},
        'paired sign test, streams (reading)': {'streams better': spos, 'streams worse': sneg, 'p one-sided': round(p_stream, 6)},
        'target readings, net by set (no cutoff)': {k: groups_net.get(k, 0) for k in ('eval L3', 'learn L2', 'cold L3')},
        'net by set (phase, level)': dict(sorted(groups_net.items())),
        'right / wrong (rows)': {x: {'total': tot[x], 'per stream': per[x]} for x in A},
        'L3 right': l3, 'end-of-session controls by session index': ctrl,
        'gains by group (rows, distinct tasks)': {g: [v, len(gtasks['gains'][g])] for g, v in groups['gains'].items()},
        'losses by group (rows, distinct tasks)': {g: [v, len(gtasks['losses'][g])] for g, v in groups['losses'].items()},
        'transitions ONE -> ONE-MEM (rows, distinct tasks)': {t: [v, len(ttasks[t])] for t, v in sorted(trans.items())},
        'wrong rows that used a memory': {'rows': len(wrong_mem), 'of which the memory itself was wrong on hidden cases':
                                          sum(1 for r in wrong_mem if (r.get('memory_source_wrong') or 0) > 0)},
        'exact recall': {'rows': sum(1 for r in mem_rows if r.get('exact_recall')),
                         'same task': sum(1 for r in mem_rows if r.get('exact_same_task')),
                         'right': sum(1 for r in mem_rows if r.get('via') == 'recall' and r['hidden_ok']),
                         'wrong': sum(1 for r in mem_rows if r.get('via') == 'recall' and r['fit'] and not r['hidden_ok'])},
        'recall cap (1 of 10 s)': {'solves where it was hit': sum(1 for r in mem_rows if r.get('recall_cap_hit')),
                                   'last session: mean recall s': round(sum(r.get('recall_units') or 0 for r in last) / len(last) / SCALE, 4) if last else None,
                                   'last session: max recall s': round(max((r.get('recall_units') or 0) for r in last) / SCALE, 4) if last else None,
                                   'last session: mean store size': round(sum(r.get('store') or 0 for r in last) / len(last), 1) if last else None},
        'work per stage, mean reference s per solve': {'solves with memories activated': stage_mean(act), 'solves without': stage_mean(noact),
                                                      'solves with activation': len(act)},
        'work outside the allowance, by session (mean reference s per solve; metered, not charged against the task)': {
            x: {'evidence check (running learned entries)': [round(sum(max(0, (r.get('units_outside_solves') or 0) - (r.get('recall_units') or 0))
                                                                for r in rows_si) / len(rows_si) / SCALE, 4) if rows_si else None
                                                          for rows_si in [[r for rs in A[x].values() for r in rs if r['kind'] == 'solve' and r['si'] == i]
                                                                          for i in range(a.n_sessions)]]} for x in A},
        'recall work inside the allowance, by session (mean reference s per solve, ONE-MEM)': [
            round(sum(r.get('recall_units') or 0 for r in rows_si) / len(rows_si) / SCALE, 4) if rows_si else None
            for rows_si in [[r for rs in A['ONE-MEM'].values() for r in rs if r['kind'] == 'solve' and r['si'] == i] for i in range(a.n_sessions)]],
        'charged-work violations': viol, 'determinism per stream': det, 'identity per stream': ident,
    }
    print(json.dumps(rep, indent=1, default=str)); print(f'\nVERDICT: {verdict}')
    if a.out:
        Path(a.out).write_text(json.dumps(rep, indent=1, default=str), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
