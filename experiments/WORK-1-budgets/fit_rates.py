"""Fit non-negative work rates (seconds per unit) so that virtual seconds approximate real wall per solve.

    python fit_rates.py CAL.json [CAL.json ...]

Least squares with non-negativity (projected coordinate descent; no numpy needed), per-solve rows. Reports the rates,
R^2, and the distribution of virtual/wall per solve with the fitted rates.
"""
import json, statistics as S, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rei.work import COUNTERS, PROVISIONAL_RATES as RATES

# floors: no counter may become free (Astra: rejected candidates and structural work must consume budget); a quarter of
# the provisional rate, so a counter collinear with another keeps a non-zero price
FLOOR = {k: 0.25 * RATES[k] for k in COUNTERS}

rows = []
for f in sys.argv[1:]:
    for j in json.load(open(f))['jobs']:
        for c in j['calls']:
            rows.append(([c['delta'].get(k, 0) for k in COUNTERS], c['wall']))
X = [r[0] for r in rows]; y = [r[1] for r in rows]; n, p = len(X), len(COUNTERS)
w = [FLOOR[k] for k in COUNTERS]
col = [[X[i][j] for i in range(n)] for j in range(p)]
sq = [sum(v * v for v in col[j]) or 1.0 for j in range(p)]
res = [y[i] - sum(w[j] * X[i][j] for j in range(p)) for i in range(n)]
for it in range(5000):
    delta = 0.0
    for j in range(p):
        g = sum(col[j][i] * res[i] for i in range(n))
        nw = max(FLOOR[COUNTERS[j]], w[j] + g / sq[j]); d = nw - w[j]
        if d:
            for i in range(n): res[i] -= d * col[j][i]
            w[j] = nw; delta = max(delta, abs(d) * (sq[j] ** 0.5))
    if delta < 1e-12: break
ybar = S.mean(y); ss = sum((v - ybar) ** 2 for v in y); r2 = 1 - sum(v * v for v in res) / ss
pred = [sum(w[j] * X[i][j] for j in range(p)) for i in range(n)]
ratio = sorted(pr / yy for pr, yy in zip(pred, y) if yy > 0.05)
q = lambda a, t: a[int(t * (len(a) - 1))]
print(json.dumps({'solves': n, 'rates': dict(zip(COUNTERS, w)), 'R2': round(r2, 4),
                  'virtual/wall per solve (p10, median, p90)': [round(q(ratio, .1), 3), round(q(ratio, .5), 3), round(q(ratio, .9), 3)],
                  'total wall s': round(sum(y), 1), 'total virtual s': round(sum(pred), 1)}, indent=1))
