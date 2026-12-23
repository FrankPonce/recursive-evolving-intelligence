"""ARGCOMP-1: export one successful TAUGHT+AC solution that calls the acquired procedure through a TRANSFORMED argument
(adapted from experiments/CS-1/export.py) to standalone
Python (rei/to_python.py, the library entry compiled as a dependency, seqtypes boundary wrapper) and run it on the same
hidden cases in the EXT-3 sandbox.

    python -I experiments/ARGCOMP-1/export.py OUT [TASKS]
Writes OUT/export.py (the module) and OUT/export.json (verdicts).
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'CS-1')); sys.path.insert(0, str(HERE.parent / 'EXT-3'))
import common  # noqa: E402


def main():
    out = Path(sys.argv[1])
    from rei import engine  # noqa: F401
    from rei import solver  # noqa: F401  (applies REI's defaults: the seq-8192 limits the solves ran under)
    from rei import to_python as TP, seqtypes as ST, limits
    import sandbox
    rows = [json.loads(l) for f in sorted(out.glob('rows-w*.jsonl')) for l in open(f, encoding='utf-8') if l.strip()]
    lesson = json.loads((out / 'lesson.json').read_text())
    name, body = lesson['name'], lesson['program']
    tasks = {t['id']: t for t in common.load_jsonl(sys.argv[2] if len(sys.argv) > 2 else HERE / 'tasks' / 'eval.jsonl')}
    cand = [r for r in rows if r['arm'] == 'TAUGHT+AC' and r.get('hidden') and r.get('transformed_argument')]
    if not cand:
        (out / 'export.json').write_text(json.dumps({'exported': None, 'reason': 'no TAUGHT+AC solution with a transformed argument'})); print('none'); return
    r = sorted(cand, key=lambda r: (-len(r['program']), r['id']))[0]          # the most composed one
    t = tasks[r['id']]; ti, to = ST.task_types(t)
    prog = json.loads(r['program'])
    code = TP.compile_program(prog, TP.profile_for(r['via']), {name: body}, limits=TP.active_limits()) + '\n' + TP.boundary_wrapper(ti, to)
    (out / 'export.py').write_text(code, encoding='utf-8')
    pk = isinstance(ti, ST.Tup) and ti.pack
    tests = [{'args': list(c['input']) if pk else [c['input']], 'expected': c['output']} for c in t['hidden'] + t['scaling']]
    sb = sandbox.run_tests(code, 'rei_entry', tests, timeout=60)
    res = {'limits': limits.active(), 'exported': r['id'], 'program': prog, 'via': r['via'], 'library_dependency': name,
           'hidden_passed': sum(x.get('ok', False) for x in sb['results'][:len(t['hidden'])]), 'hidden_total': len(t['hidden']),
           'scaling_passed': sum(x.get('ok', False) for x in sb['results'][len(t['hidden']):]), 'scaling_total': len(t['scaling']),
           'load_error': sb['load_error'], 'isolation': sb['isolation'], 'module_bytes': len(code)}
    (out / 'export.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res))


if __name__ == '__main__':
    main()
