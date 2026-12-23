"""Legacy-256 identity for Gate 0.

    python compare_gate0.py SUMMARY_REF.json SUMMARY_NEW.json [RESULTS_A.json RESULTS_B.json]

1. Summaries: every field except 'wall s' must be equal (e.g. experiments/GATE-0-determinism/results/gate0-v7n3/
   full-summary.json against this tree's legacy-256 run).
2. Optional: two results.json files (e.g. origin/main and this tree, same material and settings): every session's
   deterministic fields (rows: phase, task, via, fit, hidden_ok, prog and the per-solve units; activation; logical work;
   end fingerprint) must be equal, session by session.
Prints 'IDENTITY: PASSED' or 'IDENTITY: FAILED' with the first differences.
"""
import json, sys

PER_SOLVE = ('allowance_units', 'units', 'overshoot_units', 'accepted', 'exhausted', 'exhausted_at')


def det(it):
    return {'rows': [{k: r.get(k) for k in ('phase', 'task', 'via', 'fit', 'hidden_ok', 'prog') + PER_SOLVE} for r in it['rows']],
            'activation': it['activation'], 'logical': it['logical'], 'fp': it['fingerprint_end_det']}


def sessions(path):
    out = {}
    for res in json.load(open(path)):
        if 'error' in res:
            out[(res['name'], 'error')] = res['error'][-300:]
        for it in res.get('items', []):
            out[(res['name'], it['cond'], it['arm'], it['stream'], it['si'])] = det(it)
    return out


def main():
    a = sys.argv[1:]; bad = []
    ref, new = json.load(open(a[0])), json.load(open(a[1]))
    for k in sorted(set(ref) | set(new)):
        if k != 'wall s' and ref.get(k) != new.get(k):
            bad.append(('summary', k, ref.get(k), new.get(k)))
    if len(a) >= 4:
        A, B = sessions(a[2]), sessions(a[3])
        for k in sorted(set(A) | set(B), key=str):
            if A.get(k) != B.get(k):
                d = A.get(k) or {}; e = B.get(k) or {}
                bad.append(('session', k, [f for f in set(d) | set(e) if d.get(f) != e.get(f)]))
        print(f'sessions compared: {len(A)} vs {len(B)}')
    for b in bad[:10]: print('DIFF', json.dumps(b, default=str)[:600])
    print('IDENTITY:', 'PASSED' if not bad else f'FAILED ({len(bad)} differences)')


if __name__ == '__main__':
    main()
