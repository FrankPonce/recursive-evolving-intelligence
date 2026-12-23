"""OBSERVATORY-1 Verda summary: identity across recording levels, wall overhead (median of the repetitions), verifier
ablation tops and the MH2V.1 audit (counts only).    python -I experiments/OBSERVATORY/summary.py results/observatory REPS"""
import glob
import json
import statistics
import subprocess
import sys
from pathlib import Path

LEVELS = ('OFF', 'SUMMARY', 'DETAILED', 'DEEP')


def rows(d):
    return sorted((json.loads(l) for f in glob.glob(str(d / 'rows-w*.jsonl')) for l in open(f, encoding='utf-8') if l.strip()), key=lambda r: r['id'])


def main():
    out, reps = Path(sys.argv[1]), int(sys.argv[2])
    key = lambda r: (r['id'], r.get('program'), r.get('fit'), r.get('units'), r.get('exhausted'), r.get('via'))
    base = [key(r) for r in rows(out / 'ovh_OFF_r1')]
    res = {'identity': {}, 'wall_median_s': {}}
    for L in LEVELS:
        walls, same = [], True
        for r in range(1, reps + 1):
            rs = rows(out / f'ovh_{L}_r{r}')
            same &= [key(x) for x in rs] == base
            walls.append(sum(x.get('wall_s') or 0 for x in rs))
        res['identity'][L] = same; res['wall_median_s'][L] = round(statistics.median(walls), 2)
    off = res['wall_median_s']['OFF']
    res['overhead_pct'] = {L: round(100 * (res['wall_median_s'][L] / off - 1), 2) for L in LEVELS if off}
    traces = glob.glob(str(out / 'trace_dev*' / 'trace-w*.jsonl'))
    py = [sys.executable, '-I']
    if traces:
        a = subprocess.run(py + ['experiments/OBSERVATORY/verifier_ablation.py'] + traces, capture_output=True, text=True)
        m = subprocess.run(py + ['experiments/OBSERVATORY/mh2v1_audit.py'] + traces, capture_output=True, text=True)
        res['ablation'] = a.stdout[-4000:]; res['mh2v1'] = json.loads(m.stdout) if m.stdout.strip() else m.stderr[-1000:]
    (out / 'OBSERVATORY_SUMMARY.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'ablation'}, indent=1)); print(res.get('ablation', '')[:3000])


if __name__ == '__main__':
    main()
