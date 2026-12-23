"""counters.py in the full language (check after adoption; NOTE-COUNTERS-LANGUAGE.md). Same arguments, same rows.

    python counters_language.py TREE OUT.jsonl TASKS.jsonl SECS WORKERS
    python counters_language.py compare IDENTITY.jsonl CHECK.jsonl CHECK.log TASKS.jsonl        exit 1 at any difference"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import counters  # noqa: E402


def work(tree, tasks, secs, q):
    sys.path.insert(0, tree)
    from rei import backend, engine  # noqa: F401
    backend.apply('native3')
    from rei import solver, work as W
    solver.warm_process(1.0); rei = solver.Rei(mode='single-shot')      # built outside language(), as bench_mode does
    with solver.language():
        from exnihilo import cosmos
        assert 'd_nsort' in cosmos.OPS and 'e_mapi' in cosmos.HIGHER and not set(solver.EXTRAS) - set(cosmos.OPS), 'not the full language'
        for t in tasks:
            m = W.Meter()
            try:
                with W.work_mode(m), rei.exam(): r = rei.solve({'cases': t['cases']}, secs)
                row = {'via': r.get('via'), 'program': r.get('program')}
            except Exception as e:  # noqa: BLE001
                row = {'error': f'{type(e).__name__}: {e}'}
            s = m.solves[-1] if m.solves else {}
            q.put({'id': t['id'], **row, 'units': s.get('units'), 'exhausted': s.get('exhausted'), 'counters': dict(m.c)})
    q.put(None)


def compare(a, b, log, tasks):
    rows = [{r['id']: r for r in map(json.loads, open(f, encoding='utf-8'))} for f in (a, b)]
    ids = {json.loads(x)['id'] for x in open(tasks, encoding='utf-8') if x.strip()}
    text = Path(log).read_text(encoding='utf-8') if Path(log).exists() else ''
    n = {k: sum(map(int, re.findall(rf'\b{k}=(\d+)', text))) for k in ('hit', 'miss', 'plain')}
    diff = sorted(i for i in ids if rows[0].get(i) != rows[1].get(i)); broken = [x for x in text.splitlines() if x.startswith('CHANGED')]
    ok = set(rows[0]) == set(rows[1]) == ids and not diff and not broken and n['hit'] > 0 and not any('error' in r for x in rows for r in x.values())
    print(f'# NATIVE-LOOKUP after adoption, full language\n\n{len(ids)} tasks, old lookup against the debug mode of the new one: {len(diff)} rows or counters differ {diff[:3]}; '
          f'{n["hit"]} fast answers compared, {n["miss"]} rebuilt after a change, {n["plain"]} on plain tables; changes without a version: {len(broken)} {broken[:2]}\n\n**{"PASS" if ok else "FAIL: the default goes back"}**')
    return 0 if ok else 1


if __name__ == '__main__':
    if sys.argv[1] == 'compare': sys.exit(compare(*sys.argv[2:6]))
    counters.work = work; sys.exit(counters.main())
