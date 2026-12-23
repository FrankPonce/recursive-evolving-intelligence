"""Validate a sealed panel before freezing: reachable, deep, varied, and unseen.
Usage: python examples/check_panel.py MODULE   (e.g. sealed_panel_dc)
"""
import importlib
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples')); sys.path.insert(0, str(ROOT / 'tests'))
from test_search import programs, solves
from exnihilo.cosmos import digest, dump, new_state, initial_cases, conditions
from exnihilo.evaluation import suites, panels, deep_panels
from confirm_panel import tasks as confirm_tasks
from heaps import held_out


def main(name):
    tasks = importlib.import_module(name).tasks()
    seen = {digest(x) for c in suites().values() for v in c.values() for x in v['train'] + v['probe']}
    seen |= {digest(e['input']) for t in panels() + deep_panels() + confirm_tasks() for e in t['cases']}
    seen |= {digest(x) for xs in held_out().values() for x in xs}
    s = new_state(0, initial_cases()); seen |= {digest(x) for r in s['worlds'] for x in conditions(s, r)}
    old = {dump(t['reference']) for t in deep_panels() + confirm_tasks()}
    kinds = {'text': 'text', 'list': 'list', 'records': 'list'}; short = {}; ok = True
    for t in tasks:
        ref = solves(t['reference'], t); distinct = len({dump(e['output']) for e in t['cases']})
        hits = [p for p in short.setdefault(t['root'], programs(kinds[t['root']], 3)) if solves(p, t)]
        overlap = any(digest(e['input']) in seen for e in t['cases']); dup = dump(t['reference']) in old
        good = ref and distinct >= 3 and not hits and not overlap and not dup; ok &= good
        print(f"{t['id']:38s} reachable={ref} distinct={distinct} short={len(hits)} overlap={overlap} duplicate={dup} {'OK' if good else 'BAD'} {hits[:1]}")
    print('ALL OK' if ok else 'FIX NEEDED'); return ok


if __name__ == '__main__':
    sys.exit(0 if main(sys.argv[1]) else 1)
