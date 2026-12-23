"""AFTER THE RESULT (not part of the frozen experiment, changes no verdict): why did the solution check of replay.py report 18 calls lost?

`Lookup.memo` remembers, for (operator, example, argument values), whether the result equals THE TARGET. replay() builds a new Lookup for
every target; pieces() builds one Lookup and calls it for every operator call of the solution, and each call has its own target.
Ablation: the frozen pieces() on the solution programs of the run, as it is ("shared") and with the memo emptied before each call
("fresh"). Nothing else differs. The solver is not run: each task gets one plain enumerator over its inputs, finished to --level, with the learned
operators its solution uses installed by name and body from the shipped store (rei/knowledge/teach_store_v1.json), as rei/solver.py does.

  py -3.12 experiments/FILTER-1b/diagnose_lost.py --results <folder with rows/ and tasks/> [--all] [--level 2]
Prints counts and program shapes; task inputs are never printed."""
import argparse
import collections
import glob
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1])]
spec = importlib.util.spec_from_file_location('filter1b_replay', HERE / 'replay.py')
F1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(F1)

from rei import backend  # noqa: E402
from rei.solver import Rei, ab_ctx, language  # noqa: E402


def taught(program):
    """The learned operators (d_l...) a program uses, transitively, as rei/solver.py installs them."""
    from exnihilo import cosmos
    from rei import teach
    lib = {e['name']: e['body'] for e in teach.default_store()['entries']}; need, todo = {}, [program]
    while todo:
        q = todo.pop()
        if not isinstance(q, list) or not q: continue
        if isinstance(q[0], str) and q[0] in lib and q[0] not in need: need[q[0]] = lib[q[0]]; todo.append(lib[q[0]])
        todo += q[1:]
    return {n: (('list',), 'list', lambda x, b=b: cosmos.execute(b, x, {})) for n, b in need.items()}


def check(xs, program, level, fresh):
    """The frozen pieces() on one finished enumerator; fresh: every call starts with an empty memo."""
    from exnihilo import cosmos
    ops = taught(program); cosmos.OPS.update(ops)
    try: return _check(xs, program, level, fresh)
    finally:
        for n in ops: del cosmos.OPS[n]


def _check(xs, program, level, fresh):
    from exnihilo import search
    e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.run(1e9, max_level=level)
    s = F1.Search_(e, 'diagnosis'); s.snap = F1.snapshot(); state = {}; real = F1.Lookup.find

    def find(self, *a): self.memo = {}; return real(self, *a)
    if fresh: F1.Lookup.find = find
    try: F1.pieces(s, program, xs, state)
    finally: F1.Lookup.find = real
    return {k: v for k, v in state.items() if v != 'deferred'}


def main():
    a = argparse.ArgumentParser(); a.add_argument('--results', required=True); a.add_argument('--all', action='store_true')
    a.add_argument('--level', type=int, default=2); a = a.parse_args(); base = Path(a.results)
    rows = [json.loads(l) for f in sorted(glob.glob(str(base / 'rows' / 'rows-w*.jsonl'))) for l in open(f, encoding='utf-8')]
    tasks = {t['id']: t for t in map(json.loads, open(base / 'tasks' / 'all.jsonl', encoding='utf-8'))}
    backend.apply('python'); Rei(); n = collections.Counter()
    for r in rows:
        run = {k: v for k, v in r['pieces'].items() if v in ('found', 'lost')}; lost = {k for k, v in run.items() if v == 'lost'}
        if not (lost or (a.all and run)): continue
        xs = [c['input'] for c in tasks[r['id']]['cases']]; program = json.loads(r['program'])
        with language(), ab_ctx():
            shared, fresh = (check(xs, program, a.level, f) for f in (False, True))
        n['tasks'] += 1
        for k in set(run) | set(shared):
            n['run %s / shared %s / fresh %s' % (run.get(k, '-'), shared.get(k, '-'), fresh.get(k, '-'))] += 1
        for k in sorted(lost): print('%-18s run lost, shared %s, fresh %s  %s' % (r['id'], shared.get(k, '-'), fresh.get(k, '-'), k), flush=True)
    for k, v in sorted(n.items()): print(v, k)


if __name__ == '__main__': main()
