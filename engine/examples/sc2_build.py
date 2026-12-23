"""Build the SC-2 material from the externally authored modules (PREREG_SC2.md, "Material").

  python examples/sc2_build.py            # reads data/sc2-kimi/raw/part{1..4}.py, writes data/sc2-kimi/tasks/, index.json,
                                          # and results/sc2-material-2026-12-07/{hashes.json, build.json}

Each module runs twice through examples/sc2_driver.py with `python -I`, from an empty temporary directory, with a time
limit. The drop rules are fixed in PREREG_SC2.md and applied mechanically; nothing is edited by hand.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / 'data' / 'sc2-kimi' / 'raw', ROOT / 'data' / 'sc2-kimi'
RES = ROOT / 'results' / 'sc2-material-2026-12-07'
SEED = 20261207
N_VIS, N_HID = 8, 32
FAMILIES = ('Sequence transformations', 'Arithmetic and numerical relationships', 'Aggregation', 'Conditional behavior',
            'Multi-step transformations', 'State-dependent computations', 'Mathematical patterns', 'Combinatorial reasoning')


def _int(v): return isinstance(v, int) and not isinstance(v, bool)


def _out_ok(y): return isinstance(y, bool) or _int(y) or (isinstance(y, list) and all(_int(v) for v in y))


def run(path, seed):
    with tempfile.TemporaryDirectory() as cwd:
        r = subprocess.run([sys.executable, '-I', str(ROOT / 'examples' / 'sc2_driver.py'), str(path), str(seed)], cwd=cwd,
                           capture_output=True, text=True, timeout=600)
    if r.returncode != 0: return None, r.stderr[-2000:]
    return r.stdout, None


def validate(t):
    """The drop rules (PREREG_SC2.md): returns a list of reasons, empty if the task is kept."""
    why = []
    if t['family'] not in FAMILIES: why.append('unknown family')
    if t['reference_errors']: why.append('reference disagreement: ' + '; '.join(t['reference_errors']))
    if len(t['visible']) < N_VIS or len(t['hidden']) < N_HID: why.append('too few examples')
    cases = t['visible'][:N_VIS] + t['hidden'][:N_HID]
    for c in cases:
        if not (isinstance(c['input'], list) and all(_int(v) for v in c['input'])): why.append('input not a list of int'); break
        if not _out_ok(c['output']): why.append('output not int, bool or list of int'); break
    vin = {json.dumps(c['input']) for c in t['visible'][:N_VIS]}; hin = {json.dumps(c['input']) for c in t['hidden'][:N_HID]}
    if len(vin) < N_VIS or len(hin) < N_HID: why.append('repeated inputs')
    if vin & hin: why.append('visible and hidden inputs overlap')
    if len({json.dumps(c['output']) for c in t['visible'][:N_VIS]}) == 1: why.append('all visible outputs identical')
    return why


def main():
    parts = sorted(RAW.glob('part*.py'))
    if len(parts) != 4: sys.exit(f'expected 4 parts, found {len(parts)}')
    (OUT / 'tasks').mkdir(parents=True, exist_ok=True); RES.mkdir(parents=True, exist_ok=True)
    report = {'seed_base': SEED, 'parts': {}, 'dropped': {}, 'kept': 0}; index = {}; hashes = {}
    for i, p in enumerate(parts):
        hashes['raw/' + p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
        a, err = run(p, SEED + i); b, err2 = run(p, SEED + i)
        if a is None or b is None: report['parts'][p.name] = {'error': err or err2}; continue
        d = json.loads(a); det = a == b
        report['parts'][p.name] = {'module_errors': d['errors'], 'deterministic': det, 'tasks': len(d['tasks'])}
        for t in d['tasks']:
            why = validate(t)
            if not det: why.append('nondeterministic generator')
            if t['id'] in index: why.append('duplicate id')
            if why: report['dropped'][t['id']] = why; continue
            rec = {'id': t['id'], 'family': t['family'], 'description': t['description'], 'visible': t['visible'][:N_VIS],
                   'hidden': t['hidden'][:N_HID], 'source': f'Kimi (kimi-k3-1-pro via Verda), {p.name}, seed {SEED + i}'}
            f = OUT / 'tasks' / f"{t['id']}.json"; f.write_text(json.dumps(rec)); index[t['id']] = t['family']
            hashes['tasks/' + f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
    (OUT / 'index.json').write_text(json.dumps(index, indent=1, sort_keys=True))
    hashes['index.json'] = hashlib.sha256((OUT / 'index.json').read_bytes()).hexdigest()
    report['kept'] = len(index); report['by_family'] = {f: sum(v == f for v in index.values()) for f in FAMILIES}
    (RES / 'hashes.json').write_text(json.dumps(hashes, indent=1, sort_keys=True)); (RES / 'build.json').write_text(json.dumps(report, indent=1))
    print(json.dumps({k: report[k] for k in ('kept', 'by_family')}, indent=1), 'dropped', len(report['dropped']))


if __name__ == '__main__':
    main()
