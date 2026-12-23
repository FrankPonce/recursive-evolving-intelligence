"""FAILURE-PROFILER step 3: rows identical with observation OFF and DETAILED (native3), and the recorder's overhead.

    python3 -I experiments/FAILURE-PROFILER/identity.py OFF_DIR DETAILED_DIR --json identity.json

Exit 1 on any row difference. Overhead is descriptive (one wall run each, same machine and workers; not a gate).
Prints counts only.
"""
import glob
import json
import os
import sys
from pathlib import Path

FIELDS = ('found', 'via', 'program', 'units', 'exhausted', 'fit', 'hidden_kernel', 'mh_oracle', 'error')


def rows(d):
    out = {}
    for f in sorted(glob.glob(str(Path(d) / 'rows-w*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l); out[(r['arm'], r['id'])] = r
    return out


def main(argv):
    off, det = rows(argv[0]), rows(argv[1])
    keys = sorted(set(off) | set(det))
    diff = [k for k in keys if k not in off or k not in det or any(off[k].get(f) != det[k].get(f) for f in FIELDS)]
    fields = {f: sum(1 for k in keys if k in off and k in det and off[k].get(f) != det[k].get(f)) for f in FIELDS}
    w_off = sum(off[k].get('wall_s') or 0 for k in off); w_det = sum(det[k].get('wall_s') or 0 for k in det)
    tb = sum(os.path.getsize(f) for f in glob.glob(str(Path(argv[1]) / 'trace-w*.jsonl')))
    rep = {'tasks_off': len(off), 'tasks_detailed': len(det), 'rows_differing': len(diff), 'fields_differing': fields,
           'identical': not diff, 'wall_s_off': round(w_off, 3), 'wall_s_detailed': round(w_det, 3),
           'wall_ratio_detailed_over_off': round(w_det / w_off, 4) if w_off else None,
           'trace_bytes': tb, 'trace_bytes_per_task': round(tb / max(1, len(det)), 1),
           'note': 'overhead: one wall run per arm on one machine, descriptive only'}
    print(json.dumps(rep, indent=1))
    if '--json' in argv:
        Path(argv[argv.index('--json') + 1]).write_text(json.dumps(rep, indent=1), encoding='utf-8')
    sys.exit(0 if not diff else 1)


if __name__ == '__main__':
    main(sys.argv[1:])
