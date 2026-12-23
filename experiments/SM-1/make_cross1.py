"""Writes data/cross1/state_dev.jsonl for the CROSS-1 shared development benchmark (experiments/EXT-3/cross1.py):
the 55 SM-0 development tasks of generator v2 (formats T, P, O, C1, C2 over 13 machines), one task per line
{id, level, cases, hidden, tags}. Development material, generated; rebuilt byte-identically by this script.
In static mode (exam, nothing learned) the C2 planning tasks can only be solved by planning over ACQUIRED programs, so
they score 0 there by design; transfer mode (learn a source first) is where planning can act."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments' / 'SM-0'))
import tasks as TK  # noqa: E402

TK.GEN_VERSION = 2
out = ROOT / 'data' / 'cross1' / 'state_dev.jsonl'
out.parent.mkdir(parents=True, exist_ok=True)
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    for t in TK.dev_tasks()[0]:
        sm = t['sm']
        f.write(json.dumps({'id': t['id'], 'level': t['level'], 'cases': t['cases'], 'hidden': t['hidden'],
                            'tags': {k: sm[k] for k in ('format', 'ability', 'family', 'class', 'Q', 'A', 'machine')}},
                           sort_keys=True) + '\n')
print(out, sum(1 for _ in open(out)), 'tasks', file=sys.stderr)
