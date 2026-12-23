"""The textbook as part of REI (rei/textbook.py, rei/defaults.py textbook_ctx). Made-up tasks. REI_BACKEND picks the backend (python by default)."""
import copy
import json
import os
import pickle
import random
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)] + [str(ROOT / 'experiments' / d) for d in ('TEXTBOOK-1', 'EXT-3')]
import offer as T  # noqa: E402  (the arm that was measured)
from rei import defaults, onerei, scheduler, textbook as B, to_python as TP, work as W  # noqa: E402
from rei.solver import Rei, calls, lib_name  # noqa: E402
from exnihilo import cosmos, reasoning  # noqa: E402

XS = [[4, 9, 2, 7, 5], [1, 8, 3, 3, 6, 2], [12, 5, 7], [3, 1, 4, 1, 5, 9, 2], [10, 20, 6, 8], [7, 7, 1, 0, 2, 5]]
HID = [[2, 11, 5, 3, 8, 8], [9, 4, 16, 1], [6, 0, 13, 2, 7, 1, 5]]
F = {e['name']: e for e in B.book()}
INTS = [e for e in B.book() if not e['kinds']]             # the operators on integer lists; the others: tests/test_textbook_kinds.py
SECS = 6.0


def task(g): return {'cases': [{'input': x, 'output': g(x)} for x in XS], 'hidden': [{'input': x, 'output': g(x)} for x in HID]}


def woven(xs): return F['interleave_halves']['fn'](xs)


def nothing_fits(xs): return [(x * 7919 + 31 * i * i + len(xs) ** 5) % 1009 for i, x in enumerate(xs)]


def env(place): return mock.patch.dict(os.environ, {'REI_TEXTBOOK': place})


def mine(): return [n for n in cosmos.OPS if n.startswith('d_tb_')]


class TestTheBook(unittest.TestCase):
    def test_same_book_same_picker(self):
        _, name, v = B.VOLUMES[0]; self.assertEqual((v['sha256'], (B.SHELF / name).read_bytes()), (T.SHA256, (T.HERE / 'textbook.py').read_bytes()))
        self.assertEqual([(e['name'], e['fn'].__name__) for e in INTS[:100]], [(e['name'], e['name']) for e in T.book()])
        r = random.Random(3); mk = lambda: [r.randint(-5, 20) for _ in range(r.randint(0, 9))]  # noqa: E731
        for j in range(12):
            e = r.choice(INTS[:50]); xs = [mk() for _ in range(5)]; cases = []
            for x in xs:
                y = e['fn'](list(x), 2) if e['param'] else e['fn'](list(x))
                cases.append({'input': x, 'output': y[::-1] if j % 2 and isinstance(y, list) else y})
            self.assertEqual(B.pick(cases, list(enumerate(B.book()))[:50], 6), (*T.pick(cases, list(enumerate(T.book()))[:50], 6), False))

    def test_volumes(self):
        """a volume is a file, its hash and a number in the manifest; what REI cannot hold is left out"""
        self.assertEqual({e['volume'] for e in B.book()}, {v for v, _, _ in B.VOLUMES}); e = F['each_power']
        self.assertEqual((e['param'], e['returns'], e['fn']([2, 3], 3)), (True, 'list', [8, 27])); self.assertEqual(F['each_prime_factors']['fn']([12, 5]), [2, 2, 3, 5])
        for name in ('each_factorial', 'each_fibonacci', 'each_power', 'each_list_divisors'):       # never hangs on large numbers
            with self.assertRaises(ValueError): B.apply(F[name], [10 ** 12] * 9, 10 ** 12, lambda v: None)
        text = '''import math
from itertools import accumulate
FUNCTIONS, STEP = [], 2
def entry(args, returns, doc):
    def register(fn):
        FUNCTIONS.append({'name': fn.__name__, 'fn': fn, 'args': args, 'returns': returns, 'doc': doc}); return fn
    return register
def helper(x): return x * STEP
STEP = 3
@entry(['list[int]', 'int'], 'list[int]',
       'two lines')
def new_one(xs, k):
    return [helper(x) + k for x in accumulate(xs)]
@entry(['str'], 'str', '')
def of_text(s): return s
@entry(['dict[str,int]'], 'int', '')
def of_a_kind_nobody_holds(d): return len(d)
@entry(['int'], 'int', '')
def new_two(x): return math.gcd(x, 12)
'''
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'v9.py'; p.write_text(text, encoding='utf-8'); v = {'volume': 9, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'picker': 50}
            with mock.patch.object(B, 'SHELF', Path(d)), mock.patch.object(B, 'VOLUMES', [(9, 'v9.py', v)]), mock.patch.object(B, '_BOOK', []), \
                 mock.patch.object(B, '_SPECS', {}), mock.patch.object(B, '_CALLS', {}), mock.patch.object(B, '_SHELF', []):
                self.assertEqual([e['name'] for e in B.book()], ['new_one', 'of_text', 'new_two', 'each_new_two'])
                for n, want in (('d_tb_new_one_k1', [4, 10, 22]), ('d_tb_each_new_two', [1, 2, 4])):
                    ns = {}; exec('\n'.join(TP._per_task(n)[1]), ns); self.assertEqual((ns['_' + n]([1, 2, 4]), B.known(n)[2]([1, 2, 4])), (want, want))  # noqa: S102
                self.assertEqual(B.shelf(), [{'volume': 9, 'functions': 4, 'usable': 3, 'skipped': 1, 'integer_lists': 2, 'picker': 3}]); B._BOOK.clear(); v['sha256'] = '0'
                with self.assertRaises(ValueError): B.book()

    def test_worked_examples(self):
        """the author's own example of every function REI holds, from volume 3 on"""
        import importlib.util
        for number, file, _ in B.VOLUMES[2:]:
            s = importlib.util.spec_from_file_location(f'examples_{number}', B.SHELF / file); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); n = 0
            for e in INTS:
                if e['volume'] != number: continue
                (x, *k), y = m.EXAMPLES[e['base']]; n += 1
                self.assertEqual(B.apply(e, [x] if e['each'] else x, *(k or [None]), lambda v: None), [y] if e['each'] == 'one' else y, e['name'])
            self.assertGreater(n, 10)

    def test_every_volume_gets_its_turn(self):
        with mock.patch.dict(os.environ, {'REI_TEXTBOOK_VOLUMES': '1-4', 'REI_TEXTBOOK_PROBE': '0'}):
            got = [e['volume'] for _, e in B.integer_form(B.looked_at())]; self.assertEqual(got[:8], [1, 2, 3, 4] * 2); n = len(B.looked_at())
            with mock.patch.dict(os.environ, {'REI_TEXTBOOK_PROBE': '1'}): self.assertEqual(len(B.looked_at()), n + 50)
        with mock.patch.dict(os.environ, {'REI_TEXTBOOK_VOLUMES': '1', 'REI_TEXTBOOK_PROBE': '0'}): self.assertEqual(B.looked_at(), list(enumerate(B.book()))[:50])
        t = task(woven)
        with mock.patch.dict(os.environ, {'REI_TEXTBOOK_VOLUMES': '1-4', 'REI_TEXTBOOK_PROBE': '0'}): picks = B.pick(t['cases'], B.integer_form(B.looked_at()), 6, 60_000); _, _, r = B.chosen(picks)          # stopped early
        self.assertTrue(picks[2]); self.assertEqual(sorted(r['reached']), ['1', '2', '3', '4']); self.assertEqual(sum(r['volumes'].values()), r['offered'])

    def test_which_volumes(self):
        for s, want in (('', {1, 2, 3, 4}), ('1', {1}), ('1-3', {1, 2, 3}), ('1,4', {1, 4})):
            with mock.patch.dict(os.environ, {'REI_TEXTBOOK_VOLUMES': s}): self.assertEqual(B.volumes_on(), want)

    def test_compiled_functions(self):
        r = random.Random(5); inputs = [[], [0], [True], ['a'], [3, [1]], 5, list(range(400)), [10 ** 7] * 9] + [[r.randint(-9, 30) for _ in range(r.randint(1, 12))] for _ in range(25)]

        def value(f, *a):
            try: return f(*a)
            except Exception: return 'error'  # noqa: BLE001
        for e in INTS:
            if e['volume'] == 1: self.assertEqual([B.steps(e, x, 3) for x in inputs[8:]], [T.steps(e['name'], x, 3) for x in inputs[8:]])
            for k in (None, 0, 3) if e['param'] else (None,):
                n, op = B.spec(e, k); (ins, out), lines = TP._per_task(n); self.assertEqual((ins, out), op[:2]); ns = {}
                exec('\n'.join(lines), ns)  # noqa: S102  (REI's own shipped file)
                for x in inputs:
                    for a in ([(x, j) for j in (-1, 0, 2, 50)] if len(ins) == 2 else [(x,)]): self.assertEqual(value(ns['_' + n], *a), value(op[2], *a), (n, a))
        self.assertIsNone(B.parse('d_tb_unique_k3')); self.assertIsNone(B.parse('d_tail')); self.assertIsNone(TP._per_task('d_tb_none'))


class TestSolves(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import bench_mode
        from rei import solver
        bench_mode.configure(os.environ.get('REI_BACKEND') or 'python')
        cls.language = staticmethod(solver.language); solver.warm_process(0.2); cls.none = Rei(memory=False)

    def rei(self, **k): r = Rei(memory=False, **k); r.mode = 'single-shot'; return r

    def clean(self, rei, lib):
        self.assertEqual((mine(), scheduler.SPECIALISTS), ([], [])); self.assertEqual(rei.library[:len(lib)], lib)
        self.assertFalse(any(B.operators(b) for b in rei.library))

    def solve(self, t, place, secs=SECS, rei=None):
        rei = rei or self.rei(); lib = list(rei.library); m = W.Meter(); hooks = reasoning.TAIL_RESERVE[0], scheduler.first_baseline
        with env(place), self.language():
            with W.work_mode(m), rei.exam(): r = rei.solve({'cases': t['cases']}, secs)
            if not any(B.operators(b) for b in lib): self.clean(rei, lib)
            self.assertEqual((reasoning.TAIL_RESERVE[0], scheduler.first_baseline), hooks)
            right = r['program'] is not None and bool(r['ok'](t['hidden'])); self.assertEqual(mine(), [])
        return r, right, m.solves[-1]['units'], copy.deepcopy(B.LAST)

    def test_first_is_the_measured_arm(self):
        for g in (woven, lambda x: woven(x)[::-1], lambda x: [a + 5 for a in x], lambda x: woven(x[1:])):
            t = task(g); rei = self.rei(); m = W.Meter()
            for e in B.book():                              # the arm knew volume 1 only
                p = mock.patch.dict(e, picker=e['picker'] and e['volume'] == 1); p.start(); self.addCleanup(p.stop)
            with mock.patch.dict(os.environ, {'REI_TEXTBOOK': 'PICK6'}), self.language(), T.ctx(rei, t) as info:
                self.assertEqual(defaults.textbook_place(rei), '')
                with W.work_mode(m), rei.exam(): r = rei.solve({'cases': t['cases']}, SECS)
                right = r['program'] is not None and bool(r['ok'](t['hidden']))
            with mock.patch.dict(os.environ, {'REI_TEXTBOOK_PROBE': '0'}), mock.patch.object(B, 'ADDED', [0]), mock.patch.object(B, 'SECOND', [0]):  # the arm: 6 places, no probe pass
                new, right2, units, last = self.solve(t, 'first')
            self.assertEqual((right2, new['via'], units, last['names'], last['picker_visits']), (right, r['via'], m.solves[-1]['units'], info['names'], info['picker_visits']))
            entries = {lib_name([n, ['input']]): n for n in {B.spec(e, k)[0] for e in B.book() for k in ((None, *B.KS) if e['param'] else (None,))}}
            self.assertEqual(new['program'], B.rename(r['program'], entries)); self.assertFalse(calls(new['program'] or ['input']) & set(entries))

    def test_last_takes_what_compose1_finds(self):
        """TEXTBOOK-3's build refused every program with an operator that exists only inside ab_ctx (d_tail here)"""
        for g in (lambda x: woven(x)[::-1], lambda x: woven(x[1:]), lambda x: woven(x)[1:]):
            r, right, units, last = self.solve(task(g), 'last')
            self.assertTrue(right, (r, last)); self.assertEqual((r['via'], last['refused']), ('textbook', False)); self.assertTrue(B.operators(r['program']))
            self.assertLessEqual(units, SECS * W.SCALE)

    def test_last_leaves_ordinary_answers_alone(self):
        for g in (lambda x: [a + 5 for a in x], lambda x: x[1:3]):
            t = task(g); a, b = self.solve(t, '0'), self.solve(t, 'last')
            self.assertEqual((a[0]['program'], a[1:3]), (b[0]['program'], b[1:3])); self.assertFalse(b[3]['ran'])

    def test_switches(self):
        t = task(woven); r = self.rei()
        with env(''):
            self.assertEqual(defaults.textbook_place(r), defaults.TEXTBOOK_DEFAULT['single-shot'])
            with mock.patch.object(defaults, 'TEXTBOOK_DEFAULT', {'single-shot': 'first', 'lifelong': 'last'}):
                self.assertEqual(defaults.textbook_place(r), 'first'); r._one_inside = True; self.assertEqual(defaults.textbook_place(r), 'last'); r._one_inside = False
                driven = self.rei(); onerei.Learner(driven); self.assertEqual(defaults.textbook_place(driven), 'last')
                for off in ('0', 'PICK6'):
                    with env(off): self.assertEqual(defaults.textbook_place(r), '')
        with env('first'):
            self.assertEqual(defaults.textbook_place(self.rei(taught=False)), ''); old = Rei(memory=False); self.assertEqual(defaults.textbook_place(old), '')
            with mock.patch.object(defaults, 'LEGACY', True): self.assertEqual(defaults.textbook_place(r), '')
        off = self.solve(t, '0'); self.assertIsNone(off[3])
        with mock.patch.object(defaults, 'textbook_ctx', lambda *a: B.Off()): never = self.solve(t, '0')
        self.assertEqual((off[0]['program'], off[1:]), (never[0]['program'], never[1:]))

    def test_compiled_answer(self):
        for place in B.PLACES:
            t = task(lambda x: woven(x)[::-1]); r, right, *_ = self.solve(t, place); self.assertTrue(right and B.operators(r['program']))
            f = TP.load(TP.compile_result(self.rei(), r))
            self.assertEqual([f(c['input']) for c in t['hidden']], [c['output'] for c in t['hidden']])

    def test_the_allowance_holds(self):
        """small allowances and long lists: the picker stops at a fifth of the allowance, before the work that would exceed it. Without that
        limit it took 0.57 s of a 0.5 s allowance on lists of 6, and 31 s of a 10 s one on lists of 250"""
        r = random.Random(1)
        for n, secs in ((6, 0.1), (6, 0.5), (60, 3.0), (250, 3.0)):
            for g in (nothing_fits, lambda x: x[::-1]):
                cases = [{'input': x, 'output': g(x)} for x in ([r.randrange(50) for _ in range(n)] for _ in range(5))]; t = {'cases': cases, 'hidden': cases}; plain = self.solve(t, '0', secs)
                for place in B.PLACES:
                    _, right, units, last = self.solve(t, place, secs); cost = last['picker_visits'] * W.RATES['visits_logical']
                    self.assertLessEqual(units, max((secs + 0.05) * W.SCALE, plain[2]), (n, secs, place)); self.assertLessEqual(cost, 0.2 * secs + 1e-9)
                    if place == 'first' or last['ran']: self.assertTrue(last['picker_stopped'], last); self.assertLessEqual(last['offered'], B.OFFERED + B.ADDED[0])
                    if n > 6: self.assertEqual(right, plain[1])
        with env('first'), self.language():                 # real time: the same limit
            x = [[r.randrange(50) for _ in range(3000)] for _ in range(5)]; f = B.First(self.none, {'cases': [{'input': v, 'output': v[::-1]} for v in x]}, 1.0); t0 = time.monotonic()
            with f: self.assertTrue(B.LAST['picker_stopped'])
            self.assertLess(time.monotonic() - t0, 5.0)

    def test_probe_pass(self):
        """with every volume on, all functions of the task's kind are compared and the picker finishes"""
        with mock.patch.dict(os.environ, {'REI_TEXTBOOK_VOLUMES': '1-4', 'REI_TEXTBOOK_PROBE': '1'}):
            for place in B.PLACES:
                r, right, units, last = self.solve(task(woven), place, 10.0); self.assertTrue(right); self.assertEqual((last['compared'], last['picker_stopped']), (len(INTS), False)); self.assertLessEqual(units, 10 * W.SCALE)

    def test_the_measured_defaults(self):
        """build 2 without any switch, and each switch alone turns its part off"""
        show = ("from rei import engine, defaults as D, textbook as T, types1 as Y; from rei.solver import Rei; "
                "print(sorted(T.volumes_on()), T.probing(), T.ADDED[0], T.SECOND[0], Y.enabled(), Y.DECIMALS[0], repr(D.textbook_place(Rei(mode='single-shot'))), repr(D.textbook_place(Rei())))")
        clean = {k: v for k, v in os.environ.items() if not k.startswith(('REI_TEXTBOOK', 'REI_TYPES', 'REI_LEGACY'))}
        on = "[1, 2, 3, 4] True 2 2 True True 'last' ''"
        for e, want in (({}, on), ({'REI_TEXTBOOK_VOLUMES': '1'}, on.replace('[1, 2, 3, 4]', '[1]')), ({'REI_TEXTBOOK_PROBE': '0'}, on.replace('True 2 2', 'False 2 2')),
                        ({'REI_TEXTBOOK_ADDED': '0'}, on.replace('2 2 True', '0 2 True')), ({'REI_TEXTBOOK_SECOND': '0'}, on.replace('2 2 True', '2 0 True')),
                        ({'REI_TYPES': '0'}, on.replace('2 2 True True', '2 2 False True')), ({'REI_TYPES_DECIMALS': '0'}, on.replace('2 2 True True', '2 2 True False')),
                        ({'REI_TEXTBOOK': '0'}, on.replace("'last'", "''")), ({'REI_LEGACY_DEFAULTS': '1'}, on.replace('2 2 True True', '2 2 False True').replace("'last'", "''"))):
            out = subprocess.run([sys.executable, '-c', show], cwd=ROOT, env={**clean, **e}, capture_output=True, text=True, check=True, timeout=600).stdout
            self.assertEqual(out.strip(), want, e)

    def test_the_limit_changes_nothing_below_it(self):
        t = task(woven); b = list(enumerate(B.book()))[:50]; offer, v, stopped = B.pick(t['cases'], b, 6); self.assertFalse(stopped)
        self.assertEqual(B.pick(t['cases'], b, 6, v), (offer, v, False))
        less = B.pick(t['cases'], b, 6, v - 1); self.assertEqual(less[1:], (v - 1, True)); self.assertTrue(less[0])   # stopped: the best so far
        self.assertEqual(B.pick(t['cases'], b, 6, 1), ([], 1, True))
        self.assertEqual(B.pick(t['cases'], b, 6, v, time.perf_counter() + 600), (offer, v, False))
        got = B.pick(t['cases'], b, 6, v, time.perf_counter()); self.assertEqual((got[0], got[2]), ([], True))       # real time: the clock stops it too
        m = W.Meter()
        with W.work_mode(m), mock.patch.object(B, 'pick', return_value=([], 0, False)) as p:             # under a work budget only the work counts
            m.limit = 10 * W.SCALE; B.picked(t, 2.0); self.assertIsNone(p.call_args.args[4])
            m.limit = None; B.picked(t, 2.0); self.assertIsNotNone(p.call_args.args[4])

    def test_a_worker_takes_the_parents_pick(self):
        t = task(woven); her = self.rei(); f = B.First(her, t, 10.0)
        with f: offered, names, given = f.offer, [q[0] for q in her.library], B.picks()
        self.assertIsNone(B.picks())
        with mock.patch.object(B, 'GIVEN', [pickle.loads(pickle.dumps(given))]), mock.patch.object(B, 'pick', side_effect=AssertionError):
            g = B.First(her, t, 10.0)
            with g: self.assertEqual(([n for n, _, _ in g.offer], g.visits, [q[0] for q in her.library]), ([n for n, _, _ in offered], f.visits, names))
        self.assertTrue(names)

    def test_real_time(self):
        """without a work meter: the picker's own time comes off the allowance, and nothing stays installed"""
        for place in B.PLACES:
            her = self.rei(); t = task(woven); t0 = time.monotonic()
            with env(place), self.language():
                r = her.solve({'cases': t['cases']}, 4.0); self.assertLess(time.monotonic() - t0, 12.0); self.assertEqual(B.LAST['place'], place)
                if r['program'] is not None: self.assertTrue(r['ok'](t['cases']))
            self.clean(her, [])
        b = B.First(None, None, 4.0); b.elapsed, b.visits = 0.5, 9; self.assertEqual((b.pay(4.0), b.pay(0.2)), (3.5, 0.0))

    def test_a_program_she_keeps(self):
        """ONE REI's loop: a solution that calls a textbook function is stored, becomes a library entry, runs and is offered later, in a
        copy of her too, with the textbook switched off by then as well"""
        t = task(lambda x: woven(x)[::-1]); rei = self.rei(); L = onerei.Learner(rei); m = W.Meter()
        with env('first'), self.language():
            with W.work_mode(m), rei.exam(): r, _ = L.solve({'cases': t['cases']}, SECS)
            self.assertTrue(r['ok'](t['hidden'])); L.learn({'cases': t['cases']}, r['program']); new = L.consolidate(0); self.assertTrue(new)
            self.assertTrue(any(B.operators(b) for n, b in rei.names().items() if n in new)); self.assertEqual(mine(), [])
        rei._multihyp_last = None                           # the last solve's alternatives are closures; no part of her
        for place in ('first', '0', 'last'):
            her = pickle.loads(pickle.dumps(rei)); L2 = onerei.Learner(her); L2.items = copy.deepcopy(L.items); L2._archive_all(); lib = list(her.library)
            u = task(lambda x: [a + 100 for a in woven(x)[::-1]])
            with env(place), self.language():
                self.assertTrue(L2.evidence({'cases': u['cases']}))
                with W.work_mode(W.Meter()), her.exam(): r, rec = L2.solve({'cases': u['cases']}, SECS)
                self.assertTrue(set(rec['offered']) & set(new)); self.assertTrue(r['program'] is not None and r['ok'](u['hidden']), (place, r))
                if place == '0': self.assertTrue(rec['used'], rec)
            self.assertEqual((mine(), her.library[:len(lib)]), ([], lib)); self.assertEqual(her.archived, sorted(L2.items))

    def test_a_kept_program_is_remembered(self):
        """the lifelong default's memory (rei/onerei_memory.py) runs whole programs outside a solve's tables: one that calls a textbook
        function, directly, through a library entry or through another memory, is stored, recalled and usable with the textbook off"""
        from rei import onerei_memory as OM
        rei = self.rei(); L = onerei.Learner(rei); L.memory = True; t = task(woven); book = ['d_tb_interleave_halves', ['input']]
        with self.language(), env('0'):
            L.learn({'cases': t['cases']}, book); (n,) = L.consolidate(0); self.assertEqual(len(L.memories), 1)
            twice = task(lambda x: woven(woven(x))); self.assertIsNotNone(OM.store(L, twice, [n, [n, ['input']]]))
            u = task(lambda x: woven(x)[::-1]); self.assertIsNotNone(OM.store(L, u, ['reverse', [OM.op_name(L.memories[0]), ['input']]]))
            rei._multihyp_last = None; L = pickle.loads(pickle.dumps(L)); self.assertEqual(mine(), [])
            for x in (t, twice, u):
                with W.work_mode(W.Meter()), L.rei.exam(): r, rec = L.solve({'cases': x['cases']}, SECS)
                self.assertEqual((r['via'], rec['exact_recall'], r['ok'](x['hidden'])), ('recall', True, True)); self.assertEqual(mine(), [])
            v = task(lambda x: [a + 100 for a in woven(x)[::-1]])
            with W.work_mode(W.Meter()), L.rei.exam(): r, rec = L.solve({'cases': v['cases']}, SECS)
            self.assertTrue(rec['activated']); self.assertTrue(r['program'] is not None and r['ok'](v['hidden'])); self.assertEqual(mine(), [])

    def test_a_taught_step_is_kept(self):
        """lessons (rei/lessons.py): a step whose program calls a textbook function is kept and runs, as a library entry (list -> list) or
        as a procedure (anything else), also in a process that has not used the function"""
        from rei import lessons as LS, taught
        rei, her = self.rei(), self.rei(); body = ['d_tb_interleave_halves', ['input']]; n = ['d_last', body]
        with self.language(), env('0'):
            for p, g, label in ((body, woven, 'library'), (n, lambda x: woven(x)[-1], 'procedure')):
                t = task(g); got, name = LS.keep_step(rei, p, t['cases']); self.assertEqual(got, label)
                with rei._named(): self.assertEqual([cosmos.execute([name, ['input']], c['input'], {}) for c in t['hidden']], [c['output'] for c in t['hidden']])
                self.assertEqual(mine(), [])
            saved = taught.dump_state(rei); taught.tables()[0].pop(body[0]); taught.load_state(her, saved)
            self.assertEqual(taught.run(saved[name]['program'], XS[0], saved[name]['helpers']), woven(XS[0])[-1])

    def test_a_function_she_already_has_as_an_entry(self):
        """a kept whole solution can BE a textbook function: offered again it must not remove her entry"""
        rei = self.rei(); L = onerei.Learner(rei); t = task(woven)
        with self.language():
            L.learn({'cases': t['cases']}, ['d_tb_interleave_halves', ['input']]); (n,) = L.consolidate(0)
            with env('first'), W.work_mode(W.Meter()), rei.exam(): r, _ = L.solve({'cases': t['cases']}, SECS)
            self.assertTrue(r['ok'](t['hidden']))
        self.assertIn(n, rei.names()); self.assertEqual((rei.archived, mine()), ([n], []))

    def test_not_a_semantic_memory(self):
        rei = self.rei(); rei.memory = True; rei._loaded = True; before = len(json.dumps(rei.g.state, default=str))
        with self.language(): rei.learn({'cases': task(woven)['cases']}, ['d_tb_interleave_halves', ['input']], 'bidir')
        self.assertEqual(len(json.dumps(rei.g.state, default=str)), before); self.assertEqual(len(rei.solutions), 1)


if __name__ == '__main__':
    unittest.main()
