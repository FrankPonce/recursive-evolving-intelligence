"""Build EXT-2's material (docs/INVENTION_ENGINE.md 69) from Kimi's four modules, with SC-2's driver and drop rules.

  python examples/ext2_build.py ROUND        # reads data/ext2-kimi/raw/part{1..4}.py; writes data/ext2/{calibration,evaluation}/,
                                             # results/ext2-material/round<ROUND>/{hashes.json, build.json}

Each module runs twice (determinism) through examples/sc2_driver.py with `python -I` from an empty temporary directory.
Kept tasks are split with seed 6902 into 24 calibration and the rest evaluation; files hold only id, visible (8) and hidden
(24): no description, no family. Nothing is selected by solvability.
"""
import hashlib
import json
import random
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'examples'))
import sc2_build as B  # noqa: E402

B.N_HID = 24; RAW = ROOT / 'data' / 'ext2-kimi' / 'raw'; OUT = ROOT / 'data' / 'ext2'; SEED = 20261208


def main():
    rnd = sys.argv[1]; res = ROOT / 'results' / 'ext2-material' / f'round{rnd}'; res.mkdir(parents=True, exist_ok=True)
    parts = sorted(RAW.glob('part*.py'))
    if len(parts) != 4: sys.exit(f'expected 4 parts, found {len(parts)}')
    if OUT.exists(): shutil.rmtree(OUT)
    report = {'round': rnd, 'seed_base': SEED, 'parts': {}, 'dropped': {}}; kept = []; hashes = {}
    for i, p in enumerate(parts):
        hashes['raw/' + p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
        a, err = B.run(p, SEED + i); b, err2 = B.run(p, SEED + i)
        if a is None or b is None: report['parts'][p.name] = {'error': err or err2}; continue
        d = json.loads(a); det = a == b
        report['parts'][p.name] = {'module_errors': d['errors'], 'deterministic': det, 'tasks': len(d['tasks'])}
        for t in d['tasks']:
            why = B.validate(t)
            if not det: why.append('nondeterministic generator')
            if any(k['id'] == t['id'] for k in kept): why.append('duplicate id')
            if why: report['dropped'][t['id']] = why; continue
            kept.append({'id': t['id'], 'family': t['family'], 'visible': t['visible'][:B.N_VIS], 'hidden': t['hidden'][:B.N_HID]})
    ids = sorted(k['id'] for k in kept); random.Random(6902).shuffle(ids); cal = set(ids[:24])
    for k in kept:
        part = 'calibration' if k['id'] in cal else 'evaluation'; (OUT / part).mkdir(parents=True, exist_ok=True)
        f = OUT / part / f"{k['id']}.json"; f.write_text(json.dumps({'id': k['id'], 'visible': k['visible'], 'hidden': k['hidden']}))
        hashes[f'{part}/{f.name}'] = hashlib.sha256(f.read_bytes()).hexdigest()
    report['kept'] = len(kept); report['calibration'] = len(cal); report['evaluation'] = len(kept) - len(cal)
    report['by_family'] = {fam: sum(k['family'] == fam for k in kept) for fam in B.FAMILIES}
    (res / 'hashes.json').write_text(json.dumps(hashes, indent=1, sort_keys=True)); (res / 'build.json').write_text(json.dumps(report, indent=1))
    print(json.dumps({k: report[k] for k in ('kept', 'calibration', 'evaluation', 'by_family')}, indent=1), 'dropped', len(report['dropped']))


if __name__ == '__main__':
    main()
