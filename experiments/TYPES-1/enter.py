"""TYPES-1: which tasks of a file would the front door take? Writes the ids to OUT, prints counts.  python -I enter.py TASKS.jsonl OUT.json"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rei import engine, types1  # noqa: E402,F401

types1.SWITCH[0] = True
ts = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8') if l.strip()]; ids = [t['id'] for t in ts if types1.enter(t) is not None]
Path(sys.argv[2]).write_text(json.dumps(ids), encoding='utf-8'); print(f'{len(ids)} of {len(ts)} tasks enter the front door')
