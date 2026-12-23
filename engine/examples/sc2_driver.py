"""Run one externally authored SC-2 task module and print its dataset as JSON (docs/SEMANTIC_COGNITION.md 9; PREREG_SC2.md).

  python -I examples/sc2_driver.py MODULE_PATH SEED

The module is untrusted generated code: run with -I from an empty working directory, as examples/sc2_build.py does.
It is imported by path; `generate(seed)` and `test(dataset)` are called; every example is then rechecked here against the
module's own reference functions. Output: {"tasks": [{id, family, description, visible, hidden}], "errors": [...]}.
"""
import importlib.util
import json
import sys


def main():
    path, seed = sys.argv[1], int(sys.argv[2])
    spec = importlib.util.spec_from_file_location('sc2_part', path); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    errors = []; ds = mod.generate(seed)
    try: mod.test(ds)
    except AssertionError as e: errors.append(f'module test failed: {e}')
    out = []
    for t in mod.TASKS:
        tid = t['id']; d = ds.get(tid)
        if d is None: errors.append(f'{tid}: missing from dataset'); continue
        bad = []
        for split in ('visible', 'hidden'):
            for c in d[split]:
                try: ref = t['reference'](list(c['input']))
                except Exception as e: bad.append(f'{split} reference raised {type(e).__name__}'); continue
                if ref != c['output'] or type(ref) is not type(c['output']): bad.append(f'{split} disagrees')
        out.append({'id': tid, 'family': t['family'], 'description': t.get('description', ''), 'visible': d['visible'], 'hidden': d['hidden'],
                    'reference_errors': sorted(set(bad))})
    print(json.dumps({'tasks': out, 'errors': errors}))


if __name__ == '__main__':
    main()
