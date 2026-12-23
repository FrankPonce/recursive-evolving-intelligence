"""ONE-REI-2 verdict under the frozen rule (PLAN.md). Scores LL (cascade.py arm FIXED rows), ONE and ONE-OFF (run.py rows)
with cascade.py's own _metrics, exactly as PEER-METER scored its lifelong part:
  right = learn hidden-valid + cold + L3 + controls hidden-valid;  wrong = found but not hidden-valid (learn + exams).
Adoption score of ONE against LL = (right_ONE - right_LL) - 2 x (wrong_ONE - wrong_LL).

    python -I experiments/ONE-REI-2/verdict.py --ll LL_DIR --one ONE_DIR --ll-det LL_DET_DIR --one-det ONE_DET_DIR
                                               [--ref PEER_METER_life_B_DIR] [--out verdict.json]
LL_DIR holds FIXED__<stream>.jsonl; ONE_DIR holds ONE__<stream>.jsonl and ONE-OFF__<stream>.jsonl; the *_DET dirs hold
the determinism reruns of one stream (same names). --ref (optional, reported only): PEER-METER's arm B lifelong rows.
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCALE = 10 ** 11
BOUND = round(0.05 * SCALE)                       # CTX-1b: allowance + one enumeration batch
MIN_TOTAL, MIN_POSITIVE, N_STREAMS, N_SESSIONS = 20, 6, 8, 8
GUARD_SESSIONS = (6, 7)
DET_KEYS = ('kind', 'si', 'phase', 'task_id', 'units', 'fit', 'via', 'prog', 'hidden_ok', 'library_new')
REF_KEYS = ('kind', 'phase', 'task_id', 'units', 'fit', 'via', 'prog', 'hidden_ok', 'offered', 'library', 'memories', 'library_new', 'store')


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
    ap.add_argument('--ll', required=True); ap.add_argument('--one', required=True)
    ap.add_argument('--ll-det', required=True); ap.add_argument('--one-det', required=True)
    ap.add_argument('--ref'); ap.add_argument('--out'); ap.add_argument('--unit-ok', default='1')
    ap.add_argument('--n-streams', type=int, default=N_STREAMS); ap.add_argument('--n-sessions', type=int, default=N_SESSIONS)
    a = ap.parse_args(argv)
    n_streams, n_sessions = a.n_streams, a.n_sessions
    C = module(HERE.parent / 'MBX-A0-S0-diagnostics' / 'cascade.py')
    A = {'LL': streams_of(a.ll, 'FIXED'), 'ONE': streams_of(a.one, 'ONE'), 'ONE-OFF': streams_of(a.one, 'ONE-OFF')}
    names = sorted(A['LL'])

    def score(rs):
        m = C._metrics(rs); return m['learn_hidden'] + m['cold'] + m['l3'] + m['controls'], m['learn_wrong'] + m['exam_wrong']

    # ---- gates --------------------------------------------------------------------------------------------------
    gates = {'unit tests (full suite inside the Verda script)': a.unit_ok == '1'}
    gates[f'{n_streams} streams in every arm, same names'] = all(sorted(A[x]) == names for x in A) and len(names) == n_streams
    gates[f'{n_sessions} sessions in every stream'] = all(sum(r['kind'] == 'session' for r in rs) == n_sessions
                                                         for x in A for rs in A[x].values())
    key = lambda r: (r['si'], r['phase'], r['task_id'])
    gates['the same solves in every arm'] = all(
        [key(r) for r in A[x][s] if r['kind'] == 'solve'] == [key(r) for r in A['LL'][s] if r['kind'] == 'solve']
        for x in ('ONE', 'ONE-OFF') for s in names if s in A[x] and s in A['LL'])
    gates['no solve ended in an error'] = all(not str(r.get('via') or '').startswith('error:')
                                              for x in A for rs in A[x].values() for r in rs if r['kind'] == 'solve')
    viol = {x: sum(1 for rs in A[x].values() for r in rs if r['kind'] == 'solve' and r['units'] is not None
                   and r['units'] > r['effective_allowance_units'] + BOUND) for x in A}
    gates['charged work: no solve above its allowance + 0.05 s'] = all(v == 0 for v in viol.values())
    det = {}
    for x, d, arm in (('LL', a.ll_det, 'FIXED'), ('ONE', a.one_det, 'ONE'), ('ONE-OFF', a.one_det, 'ONE-OFF')):
        rer = streams_of(d, arm)
        det[x] = {s: [{k: r.get(k) for k in DET_KEYS} for r in rs] == [{k: r.get(k) for k in DET_KEYS} for r in A[x].get(s, [])]
                  for s, rs in rer.items()}
    gates['determinism: reruns identical in every arm'] = all(det[x] and all(det[x].values()) for x in det)

    # ---- the rule -----------------------------------------------------------------------------------------------
    per = {x: {s: score(A[x][s]) for s in names if s in A[x]} for x in A}
    tot = {x: score([r for rs in A[x].values() for r in rs]) for x in A}
    adopt = lambda x, y, s=None: ((per[x][s][0] - per[y][s][0]) - 2 * (per[x][s][1] - per[y][s][1])) if s else \
        ((tot[x][0] - tot[y][0]) - 2 * (tot[x][1] - tot[y][1]))
    sc_streams = {s: adopt('ONE', 'LL', s) for s in names if s in per['ONE'] and s in per['LL']}
    sc_total = adopt('ONE', 'LL'); positive = sum(v > 0 for v in sc_streams.values())

    def controls_by_session(x):
        out = [0] * N_SESSIONS
        for rs in A[x].values():
            for r in rs:
                if r['kind'] == 'solve' and r['phase'] == 'eval' and r['level'] == 'control' and r['si'] < N_SESSIONS:
                    out[r['si']] += bool(r['hidden_ok'])
        return out
    ctrl = {x: controls_by_session(x) for x in A}
    guard = sum(ctrl['ONE'][i] for i in GUARD_SESSIONS) >= sum(ctrl['LL'][i] for i in GUARD_SESSIONS)
    rule = {f'score against LL >= +{MIN_TOTAL} over the {N_STREAMS} streams': sc_total >= MIN_TOTAL,
            f'positive in >= {MIN_POSITIVE} of {N_STREAMS} streams': positive >= MIN_POSITIVE,
            'guard: ONE end-of-session controls in sessions 6-7 (summed) not below LL': guard}
    if not all(gates.values()):
        verdict = 'NO VERDICT (gate failed: ' + '; '.join(k for k, v in gates.items() if not v) + ')'
    elif all(rule.values()):
        verdict = 'ADOPT: ONE becomes the lifelong default'
    elif rule[f'score against LL >= +{MIN_TOTAL} over the {N_STREAMS} streams'] and rule[f'positive in >= {MIN_POSITIVE} of {N_STREAMS} streams']:
        verdict = 'NOT ADOPTED (only the controls guard failed): to the main session with the per-session table'
    else:
        verdict = 'NOT ADOPTED: LL stays the lifelong default'

    # ---- reports ------------------------------------------------------------------------------------------------
    def transitions(x, y):
        rows, tasks = {}, {}
        for s in names:
            ox = {key(r): outcome(r) for r in A[x].get(s, []) if r['kind'] == 'solve'}
            for r in A[y].get(s, []):
                if r['kind'] != 'solve' or key(r) not in ox:
                    continue
                t = f'{ox[key(r)]} -> {outcome(r)}'
                if ox[key(r)] != outcome(r):
                    rows[t] = rows.get(t, 0) + 1; tasks.setdefault(t, set()).add(r['task_id'])
        return {t: {'rows': rows[t], 'distinct tasks': len(tasks[t])} for t in sorted(rows)}

    def by_phase(x):
        out = {}
        for rs in A[x].values():
            for r in rs:
                if r['kind'] != 'solve':
                    continue
                ph = r['phase'] if r['phase'] != 'eval' else ('L3' if r['level'] == 3 else 'control')
                o = out.setdefault(ph, {'right': 0, 'wrong': 0, 'rows': 0})
                o['rows'] += 1; o['right'] += bool(r['hidden_ok']); o['wrong'] += bool(r['fit'] and not r['hidden_ok'])
        return out

    def library_by_session(x):
        lib = [[] for _ in range(N_SESSIONS)]
        for rs in A[x].values():
            for r in rs:
                if r['kind'] == 'session' and r['si'] < N_SESSIONS:
                    lib[r['si']].append(r['library'] if isinstance(r['library'], int) else len(r['library']))
        return [round(sum(v) / len(v), 2) if v else None for v in lib]

    def knowledge(x):
        rs = [r for v in A[x].values() for r in v if r['kind'] == 'solve']
        k = {'rows using library entries (right)': sum(bool(r.get('library')) and r['hidden_ok'] for r in rs),
             'rows using library entries (wrong)': sum(bool(r.get('library')) and r['fit'] and not r['hidden_ok'] for r in rs),
             'rows using stored memories (right)': sum(bool(r.get('memories')) and r['hidden_ok'] for r in rs),
             'rows using stored memories (wrong)': sum(bool(r.get('memories')) and r['fit'] and not r['hidden_ok'] for r in rs)}
        if x != 'LL':
            k['rows using learned entries (right)'] = sum((r.get('used_learned') or 0) > 0 and r['hidden_ok'] for r in rs)
            k['rows using learned entries (wrong)'] = sum((r.get('used_learned') or 0) > 0 and r['fit'] and not r['hidden_ok'] for r in rs)
            last = [s for v in A[x].values() for s in v if s['kind'] == 'session' and s['si'] == N_SESSIONS - 1]
            k['learned entries at the end (mean per stream)'] = round(sum(s.get('learned_items', 0) for s in last) / len(last), 2) if last else None
            k['learned entries ever used (mean per stream)'] = round(sum(s.get('learned_used_entries', 0) for s in last) / len(last), 2) if last else None
        else:
            last = [s for v in A[x].values() for s in v if s['kind'] == 'session' and s['si'] == N_SESSIONS - 1]
            k['stored memories at the end (mean per stream)'] = round(sum(s.get('store', 0) for s in last) / len(last), 2) if last else None
        return k

    def libbound_cuts():
        """LL only (LIB-BOUND runs in lifelong / CTX solves): what the bound cut, and how those solves ended. Reported
        only; the cut ranking is today's (rei.select's set sorted by name), unchanged in every arm."""
        out = {'solves with a LIB-BOUND record': 0, 'solves where entries were cut': 0, 'solves where a proven entry was cut': 0,
               'outcomes where entries were cut': {'right': 0, 'wrong': 0, 'none': 0},
               'outcomes where a proven entry was cut': {'right': 0, 'wrong': 0, 'none': 0}, 'entries cut (total)': 0}
        for rs in A['LL'].values():
            for r in rs:
                c = ((r.get('libbound') or {}).get('cut')) if r['kind'] == 'solve' else None
                if not c:
                    continue
                out['solves with a LIB-BOUND record'] += 1
                if c.get('cut'):
                    out['solves where entries were cut'] += 1; out['entries cut (total)'] += len(c['cut'])
                    out['outcomes where entries were cut'][outcome(r)] += 1
                if c.get('cut_proven'):
                    out['solves where a proven entry was cut'] += 1; out['outcomes where a proven entry was cut'][outcome(r)] += 1
        return out

    ref = None
    if a.ref:
        B = streams_of(a.ref, 'FIXED')
        pick = lambda rs: [{k: r.get(k) for k in REF_KEYS} for r in rs]
        ref = {s: pick(B[s]) == pick(A['LL'].get(s, [])) for s in B}
    rep = {
        'verdict': verdict, 'gates': gates, 'rule': rule,
        'score ONE vs LL': {'total': sc_total, 'per stream': sc_streams, 'positive streams': positive},
        'score ONE vs ONE-OFF (what learning adds)': {'total': adopt('ONE', 'ONE-OFF'),
                                                     'per stream': {s: adopt('ONE', 'ONE-OFF', s) for s in names if s in per['ONE-OFF'] and s in per['ONE']}},
        'score ONE-OFF vs LL (the search alone)': {'total': adopt('ONE-OFF', 'LL'),
                                                  'per stream': {s: adopt('ONE-OFF', 'LL', s) for s in names if s in per['ONE-OFF'] and s in per['LL']}},
        'right / wrong (rows)': {x: {'total': tot[x], 'per stream': per[x]} for x in A},
        'by phase': {x: by_phase(x) for x in A},
        'end-of-session controls by session index (summed over streams)': ctrl,
        'library size by session index (mean per stream)': {x: library_by_session(x) for x in A},
        'transitions LL -> ONE': transitions('LL', 'ONE'), 'transitions ONE-OFF -> ONE': transitions('ONE-OFF', 'ONE'),
        'transitions LL -> ONE-OFF': transitions('LL', 'ONE-OFF'),
        'knowledge kept and used': {x: knowledge(x) for x in A},
        'LIB-BOUND cuts in LL (reported only)': libbound_cuts(),
        'charged-work violations': viol, 'determinism per stream': det,
        'LL equals PEER-METER arm B rows (reported only)': ref,
    }
    if all(gates.values()) and adopt('ONE-OFF', 'LL') >= sc_total:
        rep['reading'] = ('ONE-OFF scores at least as well as ONE against LL: learning from her own solutions adds nothing '
                          'yet on these streams; the gain, if any, is the better search.')
    print(json.dumps(rep, indent=1, default=str))
    if (n_streams, n_sessions) != (N_STREAMS, N_SESSIONS):
        rep['verdict'] = verdict = f'NOT A VERDICT (smoke: {n_streams} streams x {n_sessions} sessions): ' + verdict
    print(f'\nVERDICT: {verdict}')
    if a.out:
        Path(a.out).write_text(json.dumps(rep, indent=1, default=str), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
