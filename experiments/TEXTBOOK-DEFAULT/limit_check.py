"""AMENDMENT-1.md: did a run made before the picker had a limit contain a task the limit would have touched? Counts only.

    python limit_check.py ROWS...      rows-w*.jsonl folders or stripped .jsonl files of the arms first / last (or PICK6 / LAST), work 10 s
The limit: a fifth of the allowance, and for `last` never more than is left of the specialist's allowance, whose end is 0.01 s before the
solve's. Below it nothing changes: the picker does the same work and the charge is the same. Exit 1 if a row reaches it."""
import json
import sys
from pathlib import Path

RATE, S0, SHARE, SAFETY = 3.42128e-6, 10.0, 0.2, 0.01


def main(paths):
    bad = 0
    for p in map(Path, paths):
        rows = [json.loads(l) for f in (sorted(p.glob('rows-w*.jsonl')) if p.is_dir() else [p]) for l in f.read_text(encoding='utf-8').splitlines() if l.strip()]
        t = [dict(r, **(r.get('textbook') or {})) for r in rows]; ran = [r for r in t if r.get('picker_visits')]
        room = lambda r: min(SHARE * S0, S0 - SAFETY - (r.get('start_s') or 0.0))  # noqa: E731
        near = [room(r) - r['picker_visits'] * RATE for r in ran]; over = sum(x <= 1e-5 for x in near); bad += over or not ran
        print(json.dumps({'rows': p.name, 'n': len(rows), 'picker ran': len(ran), 'largest_s': round(max((r['picker_visits'] * RATE for r in ran), default=0), 3), 'least room left_s': round(min(near, default=0), 3), 'at the limit': over}))
    return 1 if bad or not paths else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
