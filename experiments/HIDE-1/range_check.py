"""HIDE-1 RANGE-CHECK.md: quantiles of the near-miss features on HIDE-1's unseen items against FAILURE-PROFILER's near_miss on
ORACLE-2's 409 dev592 failures (saved rows only; counts and quantiles printed, nothing else).
    py -3.12 range_check.py HIDE1_ROWS.jsonl FPR_DEV592_DIR ORACLE2_IDS.json OFFLINE_CHECK.py"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
rows = [json.loads(x) for x in Path(sys.argv[1]).read_text(encoding='utf-8').splitlines() if x.strip()]
un = [it for r in rows if r['split'] == 'unseen' for it in r.get('items', []) if it['cond'] in ('F', 'G')]
s = importlib.util.spec_from_file_location('oc', sys.argv[4]); oc = importlib.util.module_from_spec(s); s.loader.exec_module(oc)
fr, eps = oc.load(sys.argv[2]); feats = oc.features(fr, eps)
ids = json.loads(Path(sys.argv[3]).read_text(encoding='utf-8'))
fail = [i.split('|', 1)[1] for i in ids['solved_with_own_concepts'] + ids['not_solved']]
real = [feats[i]['near_miss'] for i in fail if i in feats]
q = lambda v: {p: round(float(np.percentile(v, p)), 4) for p in (10, 25, 50, 75, 90)}  # noqa: E731
ex = [it['x'].get('s:near_exact', 0.0) for it in un]; sim = [it['x'].get('s:near_sim', 0.0) for it in un]
lo, hi = np.percentile(ex, 10), np.percentile(ex, 90)
have = [v for v in real if v is not None]
out = {'hide1_unseen_items': len(un), 'hide1_near_exact': q(ex), 'hide1_near_sim': q(sim),
       'hide1_near_exact_share_zero': round(sum(v == 0 for v in ex) / len(ex), 4),
       'real_failures': len(fail), 'real_with_near_miss': len(have), 'real_near_miss': q(have) if have else None,
       'real_share_zero': round(sum(v == 0 for v in have) / len(have), 4) if have else None,
       'hide1_middle80_near_exact': [round(float(lo), 4), round(float(hi), 4)],
       'real_inside_middle80': round(sum(lo <= v <= hi for v in have) / len(fail), 4),
       'real_inside_middle80_of_those_with_a_value': round(sum(lo <= v <= hi for v in have) / len(have), 4) if have else None}
print(json.dumps(out, indent=1))
