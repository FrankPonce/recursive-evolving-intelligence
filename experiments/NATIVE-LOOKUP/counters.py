"""Every work counter of every solve, single-shot default (NATIVE-LOOKUP; PLAN.md).

    python counters.py TREE OUT.jsonl TASKS.jsonl SECS WORKERS      tasks are dealt round-robin; each worker solves in file order"""
import json
import multiprocessing as mp
import sys
from pathlib import Path


def work(tree, tasks, secs, q):
    sys.path.insert(0, tree)
    from rei import backend, engine  # noqa: F401
    backend.apply('native3')
    from rei import solver, work as W
    assert Path(solver.__file__).resolve().is_relative_to(Path(tree).resolve())
    solver.warm_process(1.0); rei = solver.Rei(mode='single-shot')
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


def main():
    tree, out, tasks, secs, n = sys.argv[1], Path(sys.argv[2]), sys.argv[3], float(sys.argv[4]), int(sys.argv[5])
    T = [json.loads(x) for x in Path(tasks).read_text(encoding='utf-8').splitlines() if x.strip()]
    ctx = mp.get_context('spawn'); q = ctx.Queue(); ps = [ctx.Process(target=work, args=(tree, T[k::n], secs, q)) for k in range(n)]
    for p in ps: p.start()
    done = rows = 0
    with open(out, 'w', encoding='utf-8') as f:
        while done < n:
            try:
                r = q.get(timeout=60)
            except Exception:  # noqa: BLE001  (queue.Empty: a worker may have died)
                if any(p.exitcode not in (None, 0) for p in ps): break
                continue
            if r is None: done += 1
            else: f.write(json.dumps(r) + '\n'); f.flush(); rows += 1
    for p in ps: p.join(10)
    print(out.name, 'rows', rows, 'of', len(T)); return 0 if rows == len(T) and done == n else 1


if __name__ == '__main__': sys.exit(main())
