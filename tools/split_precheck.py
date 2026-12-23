"""Pre-run split check (lesson of GUIDE-2b's void test part): right after a records step, before any training, compute
replay.overlap between the train targets and the val and test targets of the ACTUAL records, and stop if any share is
not 0. Reads guide2b-style records (OUT/records/w*.pkl.gz). Prints counts only.

    python tools/split_precheck.py OUT
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / 'experiments' / 'SMALL-GUIDE', ROOT / 'experiments' / 'GUIDE-2b'):
    sys.path.insert(0, str(p))


def main(out):
    import guide2b as G
    import replay as RP
    parts = {}
    for w in G.worlds_in(out):
        d = G.load(out, w)
        for t in d['targets']:
            parts.setdefault(t['part'], []).append(d['rec'].programs[t['value']])
    res = {part: RP.overlap(parts.get('train', []), parts.get(part, [])) for part in ('val', 'test')}
    print(json.dumps(res))
    bad = [p for p, ov in res.items() if ov['same_program'] or ov['same_up_to_constants'] or ov['same_family']]
    if bad:
        sys.exit(f'split check failed before the run: overlap on {bad}')


if __name__ == '__main__':
    main(sys.argv[1])
