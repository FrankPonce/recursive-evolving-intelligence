"""Integrity under deterministic work budgets. For every (arm, stream, session) present in more than one replicate, the
replicates must be identical in: every row (task outcome, route AND program hash), the budget counters, and the
end-of-session learned-state fingerprint (5 components, wall-clock audit stamps removed: fingerprint_end_det). With --stream S --arms a,b,... --sessions N, also verifies exact
coverage: every arm x session of S present in both replicates. Prints counts only.

    python determinism_check.py OUT_DIR [--stream NAME --arms A,B --sessions N]
"""
import collections, glob, json, os, sys

BUDGET = ('generated', 'executed', 'visits_logical', 'executions', 'witness_ops', 'structural', 'retrieval', 'exhausted')
a = sys.argv[1:]; out = a[0]
opt = lambda k: a[a.index(k) + 1] if k in a else None
recs = collections.defaultdict(dict)
for f in glob.glob(os.path.join(out, 'shard-*', 'sessions', '*', '*.json')):
    d = json.load(open(f))
    rows = [(r['session'], r['phase'], r['task'], r['via'], r['fit'], r['hidden_ok'], r.get('prog')) for r in d['rows']]
    work = {k: (d.get('work') or {}).get(k) for k in BUDGET}
    recs[(d['arm'], d['stream'], d['si'])][d['rep']] = (rows, work, d.get('fingerprint_end_det'))
groups = {k: v for k, v in recs.items() if len(v) >= 2}
fields = {'rows (incl. program hashes)': 0, 'budget counters': 0, 'state fingerprints': 0}
differing = []
for k, v in groups.items():
    vals = list(v.values()); bad = False
    for idx, name in enumerate(fields):
        if len({json.dumps(x[idx], sort_keys=True) for x in vals}) > 1 or (idx == 2 and any(x[2] is None for x in vals)):
            fields[name] += 1; bad = True
    if bad: differing.append(list(k))
res = {'replicate groups': len(groups), 'identical': len(groups) - len(differing), 'differing': len(differing),
       'differing by field': fields, 'differing (first 10)': differing[:10]}
ok = bool(groups) and not differing
if opt('--stream'):
    arms, n = opt('--arms').split(','), int(opt('--sessions'))
    missing = [[arm, i] for arm in arms for i in range(n) if len(recs.get((arm, opt('--stream'), i), {})) < 2]
    res['coverage'] = {'expected groups': len(arms) * n, 'missing': len(missing), 'missing (first 10)': missing[:10]}
    ok = ok and not missing
print(json.dumps(res))
sys.exit(0 if ok else 1)
