"""EFFORT-1 inventory: which saved bench_mode runs (rei-build/*/out, read-only) hold PAIRED alternatives for a solver
decision. Reads config.json and counts rows only; runs on spent / sealed material are skipped by path, unopened.

    python -I experiments/EFFORT-1/inventory.py D:/Repos/rei-build OUT.json
"""
import json
import sys
from pathlib import Path

SKIP = ('automata-eval', 'sealed', '/F/', '-F', '_F', 'spent')


def material(cfg, path):
    s = json.dumps({k: cfg.get(k) for k in ('tasks', 'io_dir', 'io_glob', 'sessions', 'material', 'src')}) + str(path)
    if any(k in s for k in SKIP):
        return None
    if 'dev_native_all' in s or 'ext3' in s:
        return 'dev83'
    if 'SM0' in s or 'SM-0' in s:
        return 'sm55'
    if 'S[0-3]' in s or 'dev9io' in s or 'data/dev' in s or 'S0A' in s:
        return 'dev592'
    if 'tasks.jsonl' in s or 'generated' in s or 'meta1' in s.lower():
        return 'generated'
    return 'other'


def main():
    root = Path(sys.argv[1]); out = []
    for cfgp in root.glob('*/out/**/config.json'):
        if any(k in str(cfgp).replace('\\', '/') for k in SKIP):
            continue
        try:
            cfg = json.loads(cfgp.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if 'arms' not in cfg or 'budget' not in cfg:
            continue
        mat = material(cfg, cfgp.parent)
        first = None
        for f in sorted(cfgp.parent.glob('rows-*.jsonl')):
            for l in open(f, encoding='utf-8', errors='replace'):
                if l.strip():
                    first = json.loads(l); break
            if first:
                break
        src = str((first or {}).get('src', '')) + ' ' + str((first or {}).get('id', ''))
        if mat in ('other', 'generated') and first:
            mat = ('dev83' if 'dev_native_all' in src else 'sm55' if src.startswith('SM0') else
                   'dev592' if src[:3] in ('S0A', 'S0B', 'S1A', 'S1B', 'S2A', 'S2B', 'S3A', 'S3B') else
                   'generated' if any(k in src for k in ('teach', 'nc2gen', 'tasks.jsonl', 'GEN', 'dream')) else 'other:' + src[:30])
        if mat is None:
            continue
        n = sum(1 for f in cfgp.parent.glob('rows-*.jsonl') for l in open(f, encoding='utf-8', errors='replace') if l.strip())
        out.append({'dir': str(cfgp.parent).replace('\\', '/'), 'arms': cfg['arms'], 'budget': cfg['budget'], 'material': mat,
                    'rows': n, 'pool': bool(cfg.get('pool')), 'arm_order': cfg.get('arm_order')})
    Path(sys.argv[2]).write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(len(out), 'runs')


if __name__ == '__main__':
    main()
