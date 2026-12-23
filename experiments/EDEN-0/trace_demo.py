"""EDEN-0 decision trace: run the unchanged demo (experiments/EDEN-0/demo.py) with rei/eden_trace.py recording, and
optionally verify that recording changes nothing (same action sequence, learned programs and charged work).

    py -3.12 -I experiments/EDEN-0/trace_demo.py OUT_DIR [--level DETAILED] [--verify] [demo options: --family 1 --layout 1
                                                  --transfer 2 --budget 80]
Writes OUT_DIR/trace.jsonl, OUT_DIR/run.json (the demo's own result) and OUT_DIR/viewer.html (trace_viewer.py).
"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE))


def fingerprint(res):
    acts = [(e['phase'], e.get('action')) for e in res['log'] if e['event'] == 'step']
    return {'actions': acts, 'rules': {k: v['program'] for k, v in res['rules_final'].items()},
            'competitors': {k: v['competitors'] for k, v in res['rules_final'].items()}, 'work_units': res['work_units']}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--level', default='DETAILED'); ap.add_argument('--verify', action='store_true')
    ap.add_argument('--family', type=int, default=1); ap.add_argument('--layout', type=int, default=1)
    ap.add_argument('--transfer', type=int, default=2); ap.add_argument('--budget', type=int, default=80)
    a = ap.parse_args()
    import demo
    from rei import eden_trace
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    kw = dict(family=a.family, layout=a.layout, transfer=a.transfer, budget=a.budget)
    report = {}
    if a.verify:
        t0 = time.perf_counter(); off = demo.run(**kw); report['wall_off_s'] = round(time.perf_counter() - t0, 3)
    t0 = time.perf_counter()
    with eden_trace.tracing(a.level, str(out / 'trace.jsonl')) as evs:
        res = demo.run(**kw)
        n = len(evs)
    report['wall_on_s'] = round(time.perf_counter() - t0, 3)
    report.update(events=n, trace_bytes=(out / 'trace.jsonl').stat().st_size, level=a.level)
    if a.verify:
        f_off, f_on = fingerprint(off), fingerprint(res)
        report['identical'] = {k: f_off[k] == f_on[k] for k in f_off}
        report['overhead_pct'] = round(100 * (report['wall_on_s'] / report['wall_off_s'] - 1), 1)
    (out / 'run.json').write_text(json.dumps(res, indent=1, default=str), encoding='utf-8')
    import trace_viewer
    trace_viewer.write(out / 'trace.jsonl', out / 'viewer.html')
    (out / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps(report))
    if a.verify and not all(report['identical'].values()):
        sys.exit(1)


if __name__ == '__main__':
    main()
