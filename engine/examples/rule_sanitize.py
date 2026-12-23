"""Sanitized copies of Rule et al.'s tasks (docs/INVENTION_ENGINE.md 36.2): examples only, parsed to integer lists, no
description, no canary, no name text. Development and evaluation subsets go to separate folders, so development
runners never open evaluation material. Usage: python examples/rule_sanitize.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; SRC = ROOT / 'data' / 'rule-list-functions'; OUT = ROOT / 'data' / 'rule-sanitized'
SPLIT = ROOT / 'results' / 'rule-list-functions-manifest-2026-12-05' / 'split.json'


def main():
    split = json.loads(SPLIT.read_text()); hashes = {}
    for part in ('development', 'evaluation'):
        d = OUT / part; d.mkdir(parents=True, exist_ok=True)
        for cid in split[part]:
            ex = json.loads((SRC / cid / 'task.json').read_text(encoding='utf-8'))['examples']
            cases = [{'input': json.loads(e['input']), 'output': json.loads(e['target'])} for e in ex]
            assert all(isinstance(c['input'], list) and isinstance(c['output'], list) for c in cases)
            s = json.dumps({'id': cid, 'visible': cases[:8], 'hidden': cases[8:]}, sort_keys=True)
            (d / f'{cid}.json').write_text(s, encoding='utf-8'); hashes[f'{part}/{cid}'] = hashlib.sha256(s.encode()).hexdigest()
    (ROOT / 'results' / 'rule-list-functions-manifest-2026-12-05' / 'sanitized_hashes.json').write_text(json.dumps(hashes, indent=1))
    print('sanitized', len(hashes))


if __name__ == '__main__':
    main()
