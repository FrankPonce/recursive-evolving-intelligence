"""SEQ-MEM summary: memory under seq-8192 and the compact-storage decision (rule frozen with this script).

    python -I experiments/SEQ-MEM/mem_summary.py results/seq-mem

DECISION RULE: compact typed storage is NEEDED now if either
  (a) dev runs (bench_mode, work 10 s, profile arm): the largest worker peak RSS under seq-8192 exceeds legacy-256's by
      more than 25 %, or
  (b) stress (mem_seq.py, 10 s per run, one process): any native run's peak RSS exceeds 4 GB (64 GB / 16 workers);
otherwise DEFER (seq-8192 does not change memory pressure enough to justify it). Timing (legacy vs seq, short inputs) is
reported alongside.
"""
import json, sys
from pathlib import Path


def peak(d):
    s = json.loads((d / 'summary.json').read_text())
    return max((w.get('rss_peak_mb') or 0) for w in s.get('workers', [])), s['arms']


def main():
    out = Path(sys.argv[1]); res = {'dev': {}, 'stress': [], 'timing': []}
    for st in ('dev592', 'dev83'):
        for prof in ('legacy-256', 'seq-8192'):
            d = out / f'dev_{st}_{prof}'
            if (d / 'summary.json').exists():
                p, arms = peak(d); a = next(iter(arms.values()))
                res['dev'][f'{st}/{prof}'] = {'peak_rss_mb': p, 'hidden_valid': a['hidden_valid'], 'wrong_fit': a['wrong_fit']}
    f = out / 'stress.jsonl'
    if f.exists(): res['stress'] = [json.loads(l) for l in open(f) if l.strip()]
    t = out / 'timing.jsonl'
    if t.exists(): res['timing'] = [json.loads(l) for l in open(t) if l.strip()]
    rise = {}
    for st in ('dev592', 'dev83'):
        a, b = res['dev'].get(f'{st}/legacy-256'), res['dev'].get(f'{st}/seq-8192')
        if a and b and a['peak_rss_mb']: rise[st] = round(b['peak_rss_mb'] / a['peak_rss_mb'] - 1, 3)
    stress_max = max([r.get('rss_peak_mb') or 0 for r in res['stress'] if r.get('engine') == 'native'] or [0])
    need = any(v > 0.25 for v in rise.values()) or stress_max > 4096
    def best(p, k): return min((r['runs'][0][k] for r in res['timing'] if r['profile'] == p), default=None)
    res['summary'] = {'dev_peak_rss_rise': rise, 'stress_native_peak_rss_mb_max': stress_max,
                      'timing_best': {p: {'enum': best(p, 'enum_wall'), 'exec': best(p, 'exec_wall')} for p in ('legacy-256', 'seq-8192')},
                      'decision': 'COMPACT NEEDED' if need else 'DEFER'}
    (out / 'SEQ_MEM_SUMMARY.json').write_text(json.dumps(res, indent=1))
    for r in res['stress']:
        print({k: r.get(k) for k in ('engine', 'length', 'kept', 'generated', 'cache_mb', 'bytes_per_entry', 'bytes_per_element', 'rss_peak_mb', 'error')})
    print(json.dumps(res['dev'], indent=1)); print(json.dumps(res['summary'], indent=1))
    print('SEQ-MEM DECISION:', res['summary']['decision'])


if __name__ == '__main__':
    main()
