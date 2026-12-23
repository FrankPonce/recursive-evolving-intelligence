"""BUILDERS-AT-STEPS: today's failures on dev592 as two files OUTSIDE the repository.

    python -I prepare.py IO_DIR ROWS_DIR OUT_DIR      IO_DIR: S0A..S3B-io.json     ROWS_DIR: rows-w*.jsonl of today's default (rei-build/sw1 ss_DEFAULT)

failed_ids.jsonl   {id, cases, hidden} for measurement 1 (it needs the id to find the reference)
failed_blind.jsonl {cases, hidden}     for measurement 2: no id, no level, no 'uses' (which names the author's concepts)
Opens only the eight S files and, in the rows, only lines of S tasks. Prints counts and SHA-256.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

COUNTS = (592, 184, 2, 406)                                 # tasks, right, wrong, no program


def main(io_dir, rows, out):
    out = Path(out).resolve(); root = Path(__file__).resolve().parents[2]
    if out == root or root in out.parents: sys.exit('OUT_DIR must be outside the repository')
    tasks = {}
    for f in sorted(Path(io_dir).glob('S[0-3][AB]-io.json')):
        for t in json.loads(f.read_text(encoding='utf-8'))['tasks']: tasks[f"{f.name[:3]}:{t['id']}"] = t
    row = {}
    for p in sorted(Path(rows).glob('rows-w*.jsonl')):
        for l in p.read_text(encoding='utf-8').splitlines():
            if re.search(r'"id": "S[0-3][AB]:', l): r = json.loads(l); row[r['id']] = (bool(r.get('fit')), bool(r.get('hidden_kernel')))
    if set(row) != set(tasks): sys.exit('integrity: the rows and the tasks are not the same set')
    n = (len(row), sum(h for f, h in row.values() if f), sum(f and not h for f, h in row.values()), sum(not f for f, _ in row.values()))
    if n != COUNTS: sys.exit(f'integrity: (tasks, right, wrong, no program) = {n}, the plan says {COUNTS}')
    out.mkdir(parents=True, exist_ok=True); failed = [i for i in sorted(tasks) if not row[i][0]]
    for name, keys in (('failed_ids.jsonl', True), ('failed_blind.jsonl', False)):
        b = ''.join(json.dumps({**({'id': i} if keys else {}), 'cases': [{'input': c['input'], 'output': c['output']} for c in tasks[i]['cases']],
                                'hidden': [{'input': c['input'], 'output': c['output']} for c in tasks[i]['hidden']]}) + '\n' for i in failed).encode()
        (out / name).write_bytes(b); print(name, len(failed), hashlib.sha256(b).hexdigest())


if __name__ == '__main__': main(*sys.argv[1:])
