"""Query and check the shared capability registry (research/capabilities.json). See AGENTS.md section 5.

  python tools/capabilities.py list [--status S] [--kind K]   one line per capability
  python tools/capabilities.py find TEXT                      search names, kinds, contracts, limitations (do this BEFORE building)
  python tools/capabilities.py show ID                        full record
  python tools/capabilities.py check [--no-branches]          validate the registry (CI): ids, statuses, dependencies,
                                                              implementation paths on main, branches exist, tests/evidence exist
Programmatic: `from tools.capabilities import load, find` (plain JSON; Cosmos/Genesis can read the same file later).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / 'research' / 'capabilities.json'
STATUSES = ('adopted', 'validated', 'experimental', 'pending', 'rejected', 'diagnostic')
REQUIRED = ('id', 'version', 'name', 'origin', 'kind', 'status', 'implementation', 'contract', 'dependencies', 'consumers',
            'evidence', 'tests', 'measured', 'limitations', 'fallback', 'ex0_kind')


def load(): return json.loads(REG.read_text(encoding='utf-8'))['capabilities']


def find(text, caps=None):
    t = text.lower(); caps = caps or load()
    return [c for c in caps if t in json.dumps({k: c[k] for k in ('id', 'name', 'kind', 'contract', 'limitations', 'measured', 'origin')}).lower()]


def _branch_exists(b):
    name = b.split(' ')[0]
    return subprocess.run(['git', 'rev-parse', '--verify', '--quiet', name], cwd=ROOT, capture_output=True).returncode == 0


def check(branches=True):
    caps = load(); ids = [c.get('id') for c in caps]; problems = []
    if len(ids) != len(set(ids)): problems.append('duplicate ids')
    for c in caps:
        cid = c.get('id', '?')
        for k in REQUIRED:
            if k not in c: problems.append(f'{cid}: missing field {k}')
        if c.get('status') not in STATUSES: problems.append(f'{cid}: bad status {c.get("status")}')
        for d in c.get('dependencies', []):
            if d not in ids: problems.append(f'{cid}: unknown dependency {d}')
        impl = c.get('implementation', {}); branch = impl.get('branch', 'main')
        on_main = branch == 'main'
        if on_main:
            for f in (impl.get('path') or '').split(','):
                f = f.strip()
                if f and '*' not in f and not (ROOT / f).exists(): problems.append(f'{cid}: implementation {f} missing on main')
            for f in c.get('tests', []) + c.get('evidence', []):
                f = f.split(' ')[0]
                if f and not (ROOT / f).exists(): problems.append(f'{cid}: {f} missing')
        elif branches and not _branch_exists(branch): problems.append(f'{cid}: branch {branch} not found')
        if c.get('status') == 'adopted' and not on_main: problems.append(f'{cid}: adopted but not on main')
    return problems


def main(argv):
    cmd = argv[1] if len(argv) > 1 else 'list'
    if cmd == 'list':
        opt = lambda k: argv[argv.index(k) + 1] if k in argv else None
        for c in load():
            if opt('--status') and c['status'] != opt('--status'): continue
            if opt('--kind') and c['kind'] != opt('--kind'): continue
            print(f"{c['status']:<12} {c['id']:<36} {c['name'][:80]}")
    elif cmd == 'find':
        for c in find(' '.join(argv[2:])): print(f"{c['status']:<12} {c['id']:<36} {c['name'][:80]}")
    elif cmd == 'show':
        c = next((x for x in load() if x['id'] == argv[2]), None); print(json.dumps(c, indent=1) if c else 'not found')
    elif cmd == 'check':
        p = check(branches='--no-branches' not in argv)  # CI checks out main only
        for x in p: print(x)
        print('registry ok' if not p else f'{len(p)} problem(s)'); sys.exit(1 if p else 0)
    else: print(__doc__); sys.exit(2)


if __name__ == '__main__':
    main(sys.argv)
