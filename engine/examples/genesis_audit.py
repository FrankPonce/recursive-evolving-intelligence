"""Genesis resource and portability audit (Astra's request, 2026-12-01).

Measures, separately and without conflating them:
  cognitive state   every saved Genesis checkpoint in results/: raw, gzip -9 and xz sizes
  runtime           the exact module closure of exnihilo.genesis (modulefinder), and whether anything outside the
                    Python standard library is imported
  package           a minimal runnable folder: closure + a small driver + one learned checkpoint + task file, raw and zipped
  clean run         the package executed with `python -I -S` (isolated: no site-packages, no user paths, no PYTHONPATH),
                    from a fresh temp folder, with socket creation disabled inside the process; single process (workers=1)
  retention         the reloaded checkpoint re-solves the problems it had learned (re-derived from its own programs)
  continued learning  the reloaded organism learns problems solved by a different lineage, and its state changes
  memory            peak working set of the driver process (Windows GetProcessMemoryInfo via ctypes; stdlib only)

Not measured: the Python interpreter itself (reported as excluded), other operating systems, true network isolation
(socket creation is blocked in-process; the machine itself stays online).

    python examples/genesis_audit.py
"""
import gzip
import json
import lzma
import modulefinder
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results' / 'genesis-audit-2026-12-01'

DRIVER = r'''
import json, os, socket, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def _blocked(*a, **k): raise OSError('network disabled for this audit')
socket.socket = _blocked; socket.create_connection = _blocked
from exnihilo.genesis import Genesis
from exnihilo.cosmos import execute
t0 = time.perf_counter()
g = Genesis.load('checkpoint.json'); h0 = g.state_hash(); n0 = len(g.state['solved'])
tasks = json.load(open('tasks.json', encoding='utf-8'))
retained = 0
for task in tasks['retention']:
    p = g.reason(task, seconds=5)
    retained += bool(p)
t1 = time.perf_counter()
g.learn(tasks['new'], seconds=5, rounds=1, workers=1)
t2 = time.perf_counter()
peak = None
try:
    import ctypes
    from ctypes import wintypes
    class PMC(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t),
                    ('WorkingSetSize', ctypes.c_size_t), ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                    ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]
    c = PMC(); c.cb = ctypes.sizeof(PMC)
    k = ctypes.WinDLL('kernel32'); k.GetCurrentProcess.restype = wintypes.HANDLE
    f = k.K32GetProcessMemoryInfo; f.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]; f.restype = wintypes.BOOL
    f(k.GetCurrentProcess(), ctypes.byref(c), c.cb)
    peak = c.PeakWorkingSetSize
except Exception:
    pass
print(json.dumps({'state_hash_before': h0, 'solved_before': n0, 'retention_tasks': len(tasks['retention']), 'retained': retained,
                  'new_tasks': len(tasks['new']), 'solved_after': len(g.state['solved']), 'state_hash_after': g.state_hash(),
                  'library_after': len(g.state['library']), 'reason_seconds': round(t1 - t0, 2), 'learn_seconds': round(t2 - t1, 2),
                  'peak_working_set_bytes': peak, 'python': sys.version.split()[0], 'site_disabled': sys.flags.no_site == 1,
                  'isolated': sys.flags.isolated == 1}))
'''

import random as _r
_g = _r.Random(2026)
INPUTS = [[_g.randrange(100) for _ in range(_g.randint(3, 9))] for _ in range(8)]  # same distribution as the CA2 generator


def checkpoints():
    rows = []
    for f in sorted(ROOT.glob('results/m4*/**/*.json')):
        try:
            s = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue
        if not (isinstance(s, dict) and 'version' in s and 'library' in s and 'solved' in s):
            continue
        raw = f.read_bytes()
        rows.append({'file': f.relative_to(ROOT).as_posix(), 'raw': len(raw), 'gzip9': len(gzip.compress(raw, 9)),
                     'xz': len(lzma.compress(raw, preset=9)), 'compact_json': len(json.dumps(s, separators=(',', ':'), sort_keys=True).encode()),
                     'library': len(s['library']), 'solved': len(s['solved'])})
    return rows


def closure():
    driver = Path(tempfile.mkdtemp()) / 'probe.py'
    driver.write_text('import exnihilo.genesis\n', encoding='utf-8')
    mf = modulefinder.ModuleFinder(path=[str(ROOT)] + sys.path)
    mf.run_script(str(driver))
    own, external = [], []
    std = set(sys.stdlib_module_names)
    for name, mod in mf.modules.items():
        top = name.split('.')[0]
        if top == 'exnihilo' and mod.__file__:
            own.append(Path(mod.__file__).resolve())
        elif top not in std and top not in ('__main__', 'probe') and mod.__file__ and 'site-packages' in str(mod.__file__):
            external.append(name)
    return sorted(set(own)), sorted(set(external))


def tasks_from(state, n=None):
    """Problems re-derived from a checkpoint's own learned programs: run each program on fixed inputs."""
    from exnihilo.cosmos import execute
    from exnihilo.genesis import _ctx
    out = []
    with _ctx(state.get('substrate') or {'A3': True, 'higher': True}):
      for key, prog in list(state['solved'].items())[:n]:
        cases = []
        for x in INPUTS:
            try:
                y = execute(prog, x, {})
            except Exception:
                continue
            if y is not None:
                cases.append({'input': x, 'output': y})
        if len(cases) >= 4:
            out.append({'id': key, 'cases': cases})
    return out


def main():
    sys.path.insert(0, str(ROOT))
    OUT.mkdir(parents=True, exist_ok=True)
    cps = checkpoints()
    own, external = closure()
    # package: an EARLY checkpoint (start of a lineage), its own retention problems, and problems a later checkpoint
    # of the same lineage learned, so continued learning after reload has something real to acquire
    big = max(cps, key=lambda r: r['raw'])
    lineage_dir = big['file'].rsplit('/', 1)[0]
    early = min((r for r in cps if r['file'].startswith(lineage_dir)), key=lambda r: r['solved'])
    state = json.loads((ROOT / early['file']).read_text(encoding='utf-8'))
    later = json.loads((ROOT / big['file']).read_text(encoding='utf-8'))
    known = set(state['solved'])
    tasks = {'retention': tasks_from(state), 'new': tasks_from({'solved': {k: v for k, v in later['solved'].items() if k not in known}, 'substrate': later.get('substrate')}, 12)}
    big = early
    pkg = Path(tempfile.mkdtemp(prefix='genesis-pkg-'))
    (pkg / 'exnihilo').mkdir()
    for f in own:
        shutil.copy2(f, pkg / 'exnihilo' / f.name)
    if not (pkg / 'exnihilo' / '__init__.py').exists():
        (pkg / 'exnihilo' / '__init__.py').write_text('', encoding='utf-8')
    (pkg / 'run_genesis.py').write_text(DRIVER, encoding='utf-8')
    shutil.copy2(ROOT / big['file'], pkg / 'checkpoint.json')
    (pkg / 'tasks.json').write_text(json.dumps(tasks), encoding='utf-8')
    files = [p for p in pkg.rglob('*') if p.is_file()]
    src = sum(p.stat().st_size for p in (pkg / 'exnihilo').glob('*.py'))
    zpath = OUT / 'genesis-package.zip'
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            z.write(p, p.relative_to(pkg).as_posix())
    # clean run: isolated interpreter, no site, fresh folder, sockets blocked
    run = subprocess.run([sys.executable, '-I', '-S', 'run_genesis.py'], cwd=pkg, capture_output=True, text=True, timeout=900)
    try:
        clean = json.loads(run.stdout.strip().splitlines()[-1])
    except Exception:
        clean = {'error': run.stderr[-2000:]}
    report = {
        'checkpoints': cps,
        'checkpoint_raw_bytes': {'min': min(r['raw'] for r in cps), 'max': max(r['raw'] for r in cps), 'count': len(cps)},
        'checkpoint_xz_bytes': {'min': min(r['xz'] for r in cps), 'max': max(r['xz'] for r in cps)},
        'runtime_modules': [p.name for p in own], 'runtime_source_bytes': src,
        'third_party_imports': external,
        'package': {'checkpoint': big['file'], 'files': len(files), 'raw_bytes': sum(p.stat().st_size for p in files),
                    'zip_bytes': zpath.stat().st_size, 'floppy_bytes': 1474560},
        'clean_run': clean,
        'excluded': 'the Python interpreter (3.12 here) and the operating system',
    }
    (OUT / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    shutil.rmtree(pkg, ignore_errors=True)
    print(json.dumps({k: report[k] for k in ('checkpoint_raw_bytes', 'checkpoint_xz_bytes', 'runtime_modules', 'runtime_source_bytes', 'third_party_imports', 'package', 'clean_run')}, indent=1))


if __name__ == '__main__':
    main()
