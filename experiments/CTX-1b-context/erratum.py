"""CTX-1b erratum (2026-12-19): recompute the per-arm descriptive totals that the frozen summary computed over ALL records,
including the determinism replicate (rep = reps), over the primary replicates only. The original summary and records are
untouched; this writes a separate file. Counts only; no task content is read beyond the stored result rows.

    python -I erratum.py OUT_DIR results/ctx1b-erratum.json
"""
import glob, importlib.util, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ctx1b_run', HERE / 'run.py'); R = importlib.util.module_from_spec(spec)
sys.argv, argv = [sys.argv[0]], sys.argv; spec.loader.exec_module(R); sys.argv = argv

out_dir, dest = Path(sys.argv[1]), Path(sys.argv[2])
recs = [json.load(open(f)) for f in glob.glob(str(out_dir / 'shard-*' / 'sessions' / '*' / '*.json'))]
reps = 1
cur = {}
for r in recs:                                   # current run per session key (as the frozen merge does)
    k = (r['arm'], r['stream'], r['rep'], r['si'])
    if k not in cur or r['run'] > cur[k]['run']: cur[k] = r
allv = list(cur.values()); prim = [r for r in allv if r['rep'] < reps]
arms = [a for a in R.ARMS if any(r['arm'] == a for r in allv)]


def totals(rs):
    return {a: {'sessions': sum(r['arm'] == a for r in rs),
                'cold starts (total)': sum(R.score(r, ('cold',)) for r in rs if r['arm'] == a),
                'controls (total)': sum(R.score(r, ('eval',), ('control',)) for r in rs if r['arm'] == a),
                'task CPU s': round(sum(x['cpu'] for r in rs if r['arm'] == a for x in r['rows']), 1),
                'candidates tried': sum(x['cands'] for r in rs if r['arm'] == a for x in r['rows']),
                'solutions using an activated memory': sum(x['used_activated'] and x['fit'] for r in rs if r['arm'] == a for x in r['rows'])}
            for a in arms}


res = {'note': 'Frozen summary per-arm cold-start, control, realized-computation and mechanism totals included the '
               'determinism replicate. Corrected values below use the primary replicate only. Paired analyses, the rule '
               'evaluation and the manipulation check were already primary-only and are unchanged.',
       'primary only (corrected)': totals(prim), 'as reported (all records incl. determinism replicate)': totals(allv),
       'L1-L3 sessions 2-8 per stream (primary)': {a: {st: sum(R.score(cur[(a, st, 0, i)]) for i in range(1, 8))
                                                       for st in sorted({r['stream'] for r in prim})} for a in arms}}
dest.write_text(json.dumps(res, indent=1)); print(json.dumps(res['primary only (corrected)']))
