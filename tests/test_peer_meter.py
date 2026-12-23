"""PEER-METER (reasoning.PEER_SHARE, off by default): macfac-v1 and conceptgraph-v1 held to their share.

- off: neither share path nor the graph cache runs; an unknown value is refused
- arms A and B: each peer stops at its share plus at most one step, and a recalled program survives a share it exceeds
- the same programs, records and work counters with the Python and the native backend
- arm C: conceptgraph-v1 leaves both plans, its share goes to deduce and bidir, the other peers keep theirs
- arm B: a process that already built the graph gives the same rows as a fresh one; the build is uncharged on every use, the
  cached graph equals a new one, and a new memory gives a new graph
"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

try: from tests.native_build import needs_native
except ImportError: from native_build import needs_native

ROOT = Path(__file__).resolve().parents[1]
HEAD = r'''
import json, sys
sys.path.insert(0, ROOT)
from rei import solver, backend, work as W, graph_cache as GC
from rei.solver import Rei, language, _reasoning as RS
from exnihilo import concept_graph as KG, semantic_memory as SM
backend.apply(BACKEND)
solver.warm_process(0.2)
rei = Rei(mode='single-shot'); rei._load_memory()
X = [[3, 1, 2, 9], [5, 4, 9, 1, 0], [7, 7, 0], [2, 8, 6, 6, 1], [4, 0, 5, 12]]
mk = lambda f: {'cases': [{'input': x, 'output': f(x)} for x in X]}
MEM = SM.memories(rei.g)[0][1]                 # a filter with a learned bound
with language(), rei._named(), RS._context('macfac-v1', rei.g): RECALLED = [SM._run(MEM, x)[1] for x in X]
assert None not in RECALLED
TASKS = {'recall': mk(lambda x: RECALLED[X.index(x)]), 'easy': mk(lambda x: sorted(x)[::-1]), 'hard': mk(lambda x: [(v * v + 3 * i) % 7 for i, v in enumerate(x)])}

def peers(arm, peer, name, share):
    RS.PEER_SHARE[0] = arm; m = W.Meter()
    with W.work_mode(m):
        a = RS.run(peer, rei.g, TASKS[name], share)
    c = {k: v for k, v in m.c.items() if k in W.COUNTERS}
    return {'arm': arm, 'peer': peer, 'task': name, 'share': share, 'spent': m.seconds(), 'program': a['program'], 'info': a['info'], 'counters': c}

def natively():
    import contextlib
    if BACKEND == 'python': return contextlib.nullcontext()
    from rei import native_factorial as NF
    return NF.installed()
'''
ROWS = r'''
with language(), rei._named(), natively():
    rows = [peers(arm, p, t, s) for arm in ARMS for p in ('macfac-v1', 'conceptgraph-v1') for t in TASKS for s in (0.02, 0.35, 0.8)]
print('ROWS ' + json.dumps(rows, default=str))
'''


def script(body, backend='python', share='', **names):
    head = ''.join(f'{k} = {v!r}\n' for k, v in dict(names, ROOT=str(ROOT), BACKEND=backend).items())
    env = {k: v for k, v in os.environ.items() if not k.startswith('REI_')} | {'REI_PEER_SHARE': share}
    p = subprocess.run([sys.executable, '-c', head + HEAD + body], capture_output=True, text=True, timeout=600, env=env, cwd=ROOT)
    if p.returncode: raise AssertionError(p.stderr[-3000:])
    return json.loads(p.stdout.split('ROWS ', 1)[1].splitlines()[0])


class PeerShare(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = script(ROWS, ARMS=('A', 'B'))

    def test_peers_stop_at_their_share(self):
        for r in self.rows:
            fixed = 0.03 if r['peer'] == 'macfac-v1' else 0.0            # direct recall always completes
            self.assertLessEqual(r['spent'], max(r['share'], fixed) + 0.01, r)
        full = [r for r in self.rows if r['task'] == 'hard' and not r['program']]
        self.assertTrue(full)
        for r in full: self.assertGreaterEqual(r['spent'], r['share'], r)   # and use all of it when nothing is found

    def test_a_recalled_program_is_kept(self):
        for r in self.rows:
            if r['peer'] == 'macfac-v1' and r['task'] == 'recall': self.assertIsNotNone(r['program'], r)

    def test_the_composed_search_runs(self):
        for r in self.rows:
            if r['peer'] == 'macfac-v1' and r['task'] == 'hard' and r['share'] > 0.1: self.assertGreater(r['info']['composed'], 100, r)

    def test_only_arm_a_pays_for_the_graph(self):
        a, b = ([r for r in self.rows if r['peer'] == 'conceptgraph-v1' and r['arm'] == x and r['share'] == 0.02 and r['task'] == 'hard'][0] for x in 'AB')
        self.assertEqual(a['info'].get('share_spent'), 'graph'); self.assertGreater(b['info']['chains'], 0)

    @needs_native
    def test_native_and_python_stop_at_the_same_step(self):
        self.assertEqual(self.rows, script(ROWS, 'native3', ARMS=('A', 'B')))


class Off(unittest.TestCase):
    def test_default_is_off_and_unknown_values_are_refused(self):
        r = script(r'''
default = RS.PEER_SHARE[0]
def refuse(*a, **k): raise AssertionError('a share path ran with the switch off')
SM.search_share = KG.search_share = KG.SHARED[0] = refuse
with language(), rei._named():
    a = peers('', 'macfac-v1', 'recall', 0.05); b = peers('', 'conceptgraph-v1', 'easy', 0.05)
    try: peers('D', 'macfac-v1', 'easy', 0.05); bad = False
    except ValueError: bad = True
RS.PEER_SHARE[0] = ''; off = GC.accounting_label(); RS.PEER_SHARE[0] = 'B'; on = GC.accounting_label()
print('ROWS ' + json.dumps([default, a['spent'] > 0.05, b['spent'] > 0.05, bad, off, on]))
''')
        self.assertEqual(r, ['', True, True, True, 'v8', 'v8+graph0'])


class NoConceptGraph(unittest.TestCase):
    def test_the_share_moves_to_deduce_and_bidir(self):
        sys.path.insert(0, str(ROOT))
        from rei import defaults as D
        for base in (D.DECOMPOSE_R_SCHEDULE, D.NEW_SCHEDULE):
            d, b, f, plan = base; d2, b2, f2, plan2 = D.without_conceptgraph(base); old, new = dict(plan), dict(plan2)
            self.assertNotIn('conceptgraph-v1', new); self.assertAlmostEqual(sum(new.values()), 1); self.assertEqual(f, f2)
            self.assertAlmostEqual(d2 / b2, d / b)
            self.assertAlmostEqual(d2 + b2, d + b + (1 - d - b) * old['conceptgraph-v1'])
            for p in new: self.assertAlmostEqual(new[p] * (1 - d2 - b2), old[p] * (1 - d - b))

    def test_solves_use_the_plan(self):
        body = r'''
from rei import solver, work as W
ran = []; real = RS.run
def run(peer, g, task, seconds, *a): ran.append((peer, round(seconds, 2))); return real(peer, g, task, seconds, *a)
RS.run = run
def go(mode):
    r = Rei(mode=mode); ran.clear()
    with language(), W.work_mode(W.Meter()), r.exam(): r.solve(TASKS['hard'], 4.0)
    return list(ran)
print('ROWS ' + json.dumps([[p for p, _ in go(m)] for m in ('single-shot', 'lifelong')] + [solver.DEDUCE, solver.BIDIR]))
'''
        for share, there in (('', True), ('C', False)):
            single, life, d, b = script(body, share=share)
            for ran in (single, life):
                self.assertIn('macfac-v1', ran); self.assertIn('decompose-v1', ran); self.assertEqual('conceptgraph-v1' in ran, there)
            self.assertAlmostEqual(d + b, 0.3 if there else 0.37)


class GraphReuse(unittest.TestCase):
    def test_fresh_and_warm_rows_and_the_cached_graph(self):
        r = script(r'''
from exnihilo import strict
one = lambda t: peers('B', 'conceptgraph-v1', t, 0.5)
view = lambda gr: json.dumps([[k, c] for k, c in gr.concepts.items()], default=lambda s: sorted(s), sort_keys=True)
with language(), rei._named():
    fresh = one('hard'); built = dict(GC.STATS); warm = one('hard'); reused = dict(GC.STATS)
    one('easy'); again = one('hard')
    GC._GRAPHS.clear(); cold = one('hard')
    with RS._context('conceptgraph-v1', rei.g):
        c0 = dict(strict.COUNTS); cached = GC.shared(rei.g); same_counts = c0 == strict.COUNTS
        new = KG.Graph(); new.add_base_ops(); new.add_memories(rei.g); equal = view(cached) == view(new) and cached.spent == new.spent
        m = W.Meter()
        with W.work_mode(m): GC._GRAPHS.clear(); GC.shared(rei.g); GC.shared(rei.g)
        charged = m.units()
        p = ['reverse', ['sort', ['unique', ['sort', ['input']]]]]; assert SM.remember(rei.g, p, [{'input': x, 'output': SM._run(p, x)[1]} for x in X])
        grown = GC.shared(rei.g); more = len(grown.concepts) - len(cached.concepts)
print('ROWS ' + json.dumps([fresh == warm == again == cold, built, reused, same_counts, equal, charged, more]))
''')
        same, built, reused, counts, equal, charged, more = r
        self.assertTrue(same); self.assertEqual((built, reused), ({'built': 1, 'reused': 0}, {'built': 1, 'reused': 1}))
        self.assertTrue(counts); self.assertTrue(equal); self.assertEqual(charged, 0); self.assertEqual(more, 1)


if __name__ == '__main__':
    unittest.main()
