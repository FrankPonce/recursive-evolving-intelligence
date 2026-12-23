"""What produced a run (audit D7): written into every bench config.json.

  static()   the code: git commit and dirty flag (or the commit git archive wrote into .git_archival.txt, or the one passed
             in REI_COMMIT / EXN_SOURCE_COMMIT), the native build (hash of the Rust sources it was built from, baked in by
             native/rei_native/build.rs, and whether they are this tree's), hashes of the model files and the taught store
  applied()  this process: the backend really in force with every switch's value (a runner that sets switches itself is
             'runner-configured'), why native is missing if it is, and the fallback counters (searches that left the
             native path, by reason)
"""
from __future__ import annotations

import hashlib
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CRATE = ROOT / 'native' / 'rei_native'
CODE = ('rei', 'engine', 'native', 'experiments', 'eden')      # where an untracked source file could change a run


def _git(*args):
    try:
        p = subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, text=True, timeout=30)
        return p.stdout if p.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def code():
    """{'commit', 'dirty', 'source'}; dirty None = unknown (an archive has no git to compare with)"""
    top = _git('rev-parse', '--show-toplevel')
    if top and Path(top.strip()).resolve() == ROOT:              # not an unrelated repository around an unpacked archive
        status = (_git('status', '--porcelain', '--untracked-files=all') or '').splitlines()
        changed = [l[3:] for l in status if l[:2] != '??']
        new = [l[3:] for l in status if l[:2] == '??' and l[3:].split('/')[0] in CODE and l.endswith(('.py', '.rs', '.toml', '.json'))
               and '/results' not in l]
        return {'commit': _git('rev-parse', 'HEAD').strip(), 'dirty': bool(changed or new), 'source': 'git',
                **({'changed': (changed + new)[:20]} if changed or new else {})}
    f = ROOT / '.git_archival.txt'
    m = re.search(r'commit: ([0-9a-f]{40})', f.read_text(encoding='utf-8')) if f.exists() else None
    if m:
        return {'commit': m.group(1), 'dirty': None, 'source': 'git archive'}
    env = os.environ.get('REI_COMMIT') or os.environ.get('EXN_SOURCE_COMMIT')
    return {'commit': env or None, 'dirty': None, 'source': 'environment' if env else 'unknown'}


def native_source_hash():
    """hash of the Rust sources in this tree, as build.rs computes it"""
    files = [p for p in (CRATE / 'src').rglob('*') if p.is_file()] + [CRATE / f for f in ('Cargo.toml', 'Cargo.lock', 'build.rs')]
    h = hashlib.sha256()
    for name, p in sorted((p.relative_to(CRATE).as_posix(), p) for p in files):
        h.update(name.encode() + b'\0' + p.read_bytes().replace(b'\r', b'') + b'\0')
    return h.hexdigest()


def native():
    """the extension this process would run and the sources it was built from"""
    out = {'tree_sources': native_source_hash(), 'built_from': None, 'matches_tree': None}
    try:
        build = str(CRATE / 'target' / 'pyimport')               # where rei/native_enum.py loads it from
        if build not in sys.path: sys.path.insert(0, build)
        import rei_native
    except ImportError as e:
        return dict(out, available=False, error=f'{type(e).__name__}: {e}')
    built = rei_native.source_hash() if hasattr(rei_native, 'source_hash') else None
    f = Path(getattr(sys.modules.get('rei_native.rei_native'), '__file__', None) or rei_native.__file__)
    return dict(out, available=True, built_from=built or 'unknown (built before source hashes)', matches_tree=built == out['tree_sources'],
                binary_sha256=hashlib.sha256(f.read_bytes()).hexdigest())


def models():
    """SHA-256 of every learned file REI reads: rei/*.json and the taught store"""
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted([*(ROOT / 'rei').glob('*.json'), *(ROOT / 'rei' / 'knowledge').glob('*.json')])}


def static():
    return {'code': code(), 'native': native(), 'models': models(), 'python': sys.version.split()[0], 'platform': platform.platform(),
            'environment': {k: v for k, v in sorted(os.environ.items()) if k.startswith('REI_') or k == 'PYTHONHASHSEED'}}


def _core():
    """NATIVE-CORE: the mode of each step, whether Rust is installed for it in this process, and the calls its check mode compared"""
    out = {}
    for name, inside in (('native_text', lambda m: m.PROP_BYTES is not None), ('native_run', lambda m: m.RN is not None),
                         ('native_meter', lambda m: sys.modules['rei.work'].NEW_METER[0] is not None)):
        m = sys.modules.get(f'rei.{name}')
        if m is not None: out[name] = {'mode': m.MODE, 'installed': inside(m), **({'checked': dict(m.COUNTS)} if m.MODE == 'check' else {})}
    return out


def applied():
    from rei import backend
    fall = {n.split('.')[-1]: dict(m.FALLBACKS) for n, m in sorted(sys.modules.items())
            if n.startswith('rei.native_') and getattr(m, 'FALLBACKS', None)}
    rn = sys.modules.get('rei_native')
    return {'backend': backend.APPLIED[0], 'switches': {k: getattr(v, '__name__', v) for k, v in backend._switches().items()}, 'native_missing': backend.MISSING[0], 'fallbacks': fall,
            'str_hash': hash('rei'),                             # shows whether PYTHONHASHSEED took effect (python -I ignores it)
            'core': _core(),
            'native_built_from': rn.source_hash() if rn is not None and hasattr(rn, 'source_hash') else None}
