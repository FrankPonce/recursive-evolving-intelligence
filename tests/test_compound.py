"""COMPOUND-1 (experiments/COMPOUND-1/): the lesson cuts, the placebo pairing, the paired test, that the loop with nothing held is
LESSONS-2's chain, and that a kept piece runs only with the pieces it calls. Made-up concepts only."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / 'experiments' / 'COMPOUND-1', ROOT): sys.path.insert(0, str(p))
import material as M  # noqa: E402
X = ['input']
KT = M.KT


class CutTest(unittest.TestCase):
    WITS = {'A': ['reverse', ['h_map', ['add', X, ['lit', 1]], ['d_tail', X]]]}

    def test_expansion_and_cuts(self):
        w = ['concat', ['use', 'A', ['d_nsort', X]], X]
        p, full, uses = M.lesson(w, self.WITS, {'h_map'}, 'full'); _, short, _ = M.lesson(w, self.WITS, {'h_map'}, 'short')
        self.assertEqual(p, ['concat', ['reverse', ['h_map', ['add', X, ['lit', 1]], ['d_tail', ['d_nsort', X]]]], X])        # the body's own input is not touched
        self.assertEqual(uses, {(1,): 'A'}); at = lambda ss: [KT.at(p, s['path'])[0] for s in ss]  # noqa: E731
        self.assertEqual(at(full), ['add', 'd_nsort', 'd_tail', 'h_map', 'reverse', 'concat'])
        self.assertEqual(at(short), ['d_nsort', 'reverse', 'concat'])                                                       # the argument's step stays, A's inner steps go
        self.assertEqual(M.lesson(self.WITS['A'], self.WITS, {'h_map'}, 'short')[1], M.lesson(self.WITS['A'], self.WITS, {'h_map'}, 'full')[1])
        with self.assertRaises(ValueError): M.lesson(['use', 'B', X], {'B': ['use', 'A', X]}, set(), 'full')

    def test_pairing(self):
        for n in range(2, 12):
            o = M.others({f'D{i}': (i * 7) % 5 for i in range(n)}); self.assertEqual(sorted(o.values()), sorted(o)); self.assertTrue(all(k != v for k, v in o.items()))
        self.assertEqual(M.others({'a': 1, 'b': 9, 'c': 2, 'd': 8}), {'a': 'c', 'c': 'a', 'd': 'b', 'b': 'd'})
        with self.assertRaises(ValueError): M.others({'a': 1})

    def test_paired_and_holm(self):
        self.assertEqual(M.paired({'a': 2, 'b': 1, 'c': 0, 'd': -1}, {'a': 0, 'b': 0, 'c': 0, 'd': 0}), {'domains': 4, 'net': 2, 'domains_up': 2, 'domains_down': 1, 'p_one_sided': 0.5})
        self.assertAlmostEqual(M.sign_p(5, 0), 1 / 32); self.assertEqual(M.sign_p(0, 0), 1.0)
        self.assertEqual(M.holm(0.03, 0.03), {'learning': False, 'solving': False}); self.assertEqual(M.holm(0.02, 0.04), {'learning': True, 'solving': True}); self.assertEqual(M.holm(0.02, 0.06), {'learning': True, 'solving': False})


class PieceTest(unittest.TestCase):
    def test_a_list_piece_needs_the_helper_it_calls(self):
        import procedure as P
        from exnihilo import cosmos
        from rei import solver, taught
        rei = solver.Rei(mode='single-shot'); f = lambda v: 3 * v * v + v  # noqa: E731
        with solver.language():
            _, h = KT.keep_step(rei, KT.expand(['add', ['d_mul', ['lit', 3], ['d_mul', X, X]], X]), [{'input': v, 'output': f(v)} for v in (1, 2, 3, 4)])
            with taught.visible({h}): _, n = KT.keep_step(rei, ['h_map', [h, X], X], [{'input': x, 'output': [f(v) for v in x]} for x in ([1, 2], [3, 4, 5])])
            self.assertEqual(P.called(rei, [n]), {n, h}); old = taught.HIDDEN[0]; taught.HIDDEN[0] = True                  # as during a lesson step

            def value(see):
                with P.only(rei, {n, h}, see), solver.ab_ctx(), rei._named(): return cosmos.execute([n, X], [1, 2, 3], {})
            try:
                self.assertEqual(value(P.called(rei, [n])), [4, 14, 30])
                self.assertEqual(value({n}), [4, 14, 30])                                                                   # rei/taught.py's default since LESSONS-3
                with taught.helpers_visible(False), self.assertRaises(ValueError): value({n})                               # what LESSONS-2's chain did one step later
            finally: taught.HIDDEN[0] = old
            self.assertEqual(set(rei.learned_procedures), {h}); self.assertEqual(taught.VISIBLE[0], frozenset())


class RecognizedEntryTest(unittest.TestCase):
    def test_the_native_path_still_recognizes_an_ordinary_library_entry(self):
        """rei.work finds library entries by the code of one lambda in Rei._named; 82a1505 put a second one before it"""
        from exnihilo import cosmos
        from rei import native_factorial as NF, solver, work
        plain, special = ['reverse', ['d_tail', X]], ['e_zscan', ['d_head', X], ['d_k0', X], ['zip', X, X]]
        rei = solver.Rei(mode='single-shot'); rei.library += [plain, special]
        with solver.language(), solver.ab_ctx(), rei._named():
            f = lambda e: work._named_parts(NF._unwrap(cosmos.OPS[solver.lib_name(e)][2])[1])  # noqa: E731
            self.assertEqual(f(plain)[0], plain); self.assertIsNone(f(special))                  # the special one stays opaque: native code cannot run its body
            self.assertEqual(cosmos.execute([solver.lib_name(special), X], [3, 1, 2], {}), [0, 0, 0, 0])


class OtherProcessTest(unittest.TestCase):
    SAVE = '''
import contextlib, json, sys
from rei import scanz, taught
from exnihilo import cosmos
import procedure as P
rei, _ = P.fresh([]); X = ['input']
prog = ['sum', ['e_zscan', ['d_head', X], ['d_k0', X], ['zip', X, X]]]
cosmos.HIGHER['e_zscan'] = scanz.SPECS['e_zscan']                      # as a stage installs it during a solve
n = taught.store(rei, {'program': prog, 'helpers': {}, 'kind': 'number', 'types': {'scheme': 'v1', 'in': 'Seq[Int]', 'out': 'Int'}})
print(json.dumps(P.save(rei, {n: {'label': 'procedure', 'final': True, 'exact': True, 'of': {'c': True}}})))
'''
    LOAD = '''
import json, sys
import procedure as P
from rei import taught
if sys.argv[1] == 'off': taught.restore_ops = lambda r: None
rei, held = P.fresh([json.loads(sys.stdin.read())]); (n, r), = rei.learned_procedures.items()
try: print(taught.run(r['program'], [1, 2, 3], r['helpers']))
except Exception as e: print(type(e).__name__)
'''

    def test_a_procedure_with_a_solve_only_operator_runs_in_another_process(self):
        import os
        import subprocess
        env = {**os.environ, 'PYTHONPATH': os.pathsep.join([str(ROOT), str(ROOT / 'experiments' / 'COMPOUND-1'), str(ROOT / 'experiments' / 'SMALLER-LESSONS'), str(ROOT / 'experiments' / 'STEPPING-STONES')]), 'PYTHONIOENCODING': 'utf-8'}
        go = lambda code, text='', *a: subprocess.run([sys.executable, '-c', 'import material\n' + code, *a], input=text, capture_output=True, text=True, env=env, cwd=str(ROOT))  # noqa: E731
        s = go(self.SAVE); self.assertEqual(s.returncode, 0, s.stderr[-800:]); s = s.stdout.strip().splitlines()[-1]; self.assertIn('ops_captured', s)
        self.assertEqual(go(self.LOAD, s, 'on').stdout.strip(), '0'); self.assertEqual(go(self.LOAD, s, 'off').stdout.strip(), 'ValueError')


class SameChainTest(unittest.TestCase):
    """with nothing held, the loop is the lesson chain it was copied from, charged work included"""
    def ours(self, spec, cid, procedure):
        import procedure as P
        from exnihilo import cosmos
        from rei import solver
        c = next(x for x in KT.load(spec)[0] if x['id'] == cid); w = c['witnesses'][0]; S = KT._stones(); rei, _ = P.fresh([])
        with solver.language():
            with solver.ab_ctx():
                ex = lambda p, x: cosmos.execute(KT.expand(p), x, {}); hr = lambda n: cosmos.HIGHER[n][4]; hi = set(cosmos.HIGHER); steps = KT.cut(w, hi)  # noqa: E731
                cases = KT.concept_cases(spec, c); xs = [[x['input'] for x in s] for s in cases]; prepared = [KT.step_cases(w, st, xs, ex, hr, hi, (cid, 0, st['path'])) for st in steps]
            return P.teach(rei, {}, w, steps, {}, cases, prepared, procedure, 2.0, 1.0, S, 6)[0]

    def same(self, got, want):
        self.assertNotIn('error', want); f = lambda r, *k: sum(r.get(x, 0) for x in k)  # noqa: E731
        self.assertEqual((got['acquired'], got['kept_wrong_concept'], got['work'], got.get('kept', 0), got['asked']),
                         (want['acquired'], want['kept_wrong_concept'], want['work'], f(want, 'kept_outer', 'kept_element'), f(want, 'taught_outer', 'taught_element')))
        self.assertGreater(got['kept'], 0)

    def test_lessons_2(self):
        sys.path.insert(0, str(ROOT / 'experiments' / 'LESSONS-2'))
        import lessons2 as L2
        from rei import taught
        with taught.helpers_visible(False): want = L2.chain(('toys', 'K3', 'SEEDED', 2.0, 1.0))
        self.same(self.ours('toys', 'K3', 'seeded-ls2'), want)

    def test_lessons_3s_chosen_arm_where_the_helper_matters(self):
        """Without the textbook, as it was measured: ordinary search finds this step after 1.85 of the toy's 2 s, inside the last 20 % that
        placement 'last' keeps for itself. At the lessons' real 10 s the lesson is acquired with it too. test_lessons_2 runs with the default."""
        import os
        from unittest import mock
        self.enterContext(mock.patch.dict(os.environ, {'REI_TEXTBOOK': '0'}))
        for x in ('LESSONS-2', 'LESSONS-3'): sys.path.insert(0, str(ROOT / 'experiments' / x))
        import lessons3 as L3
        spec = str(ROOT / 'experiments' / 'LESSONS-3' / 'toys'); want = L3.chain((spec, 'T4', 'SEEDED+H', 2.0, 1.0))
        self.assertGreater(want.get('lib_calls_proc', 0), 0); self.same(self.ours(spec, 'T4', 'seeded-h'), want)


class MaterialTest(unittest.TestCase):
    def test_what_breaks_the_brief_is_refused(self):
        import compound as C
        t = {'tasks AB': 6, 'tasks A': 2, 'tasks control': 2, 'B': 4}; three = {**t, 'A': 3, 'A returning a list': 2, 'B using a batch A concept': 3}; two = {**t, 'A': 2, 'A returning a list': 1, 'B using a batch A concept': 2}
        good = {f'D{i}': three if i % 2 else two for i in range(24)}; self.assertEqual(C.problems(good), {}); self.assertEqual(len(C.problems({k: v for k, v in good.items() if k != 'D0'})), 1)
        self.assertEqual(C.problems({**good, 'D0': {**two, 'B': 3, 'B using a batch A concept': 3}, 'D1': {**three, 'B': 3}}), {})          # version 5: no comparison concept
        for bad in ({**three, 'B': 3, 'B using a batch A concept': 2}, {**two, 'B': 3, 'B using a batch A concept': 2}, {**three, 'B': 5}, {**three, 'A returning a list': 1}, {**three, 'B using a batch A concept': 2}, {**two, 'B using a batch A concept': 4}, {**two, 'A': 1}, {**two, 'tasks A': 1}, {**two, 'error ValueError': 1}, {**two, 'A with more than 4 asked': 1}):
            self.assertEqual(sum(C.problems({**good, 'D0': bad}).values()), 1, bad)


class VerdictTest(unittest.TestCase):
    def test_results_are_split_by_the_number_of_a_concepts(self):
        import contextlib
        import io
        import json
        import tempfile
        import compound as C
        rows = [{'kind': 'A', 'arm': 'A', 'id': f'{d}-A{i}', 'domain': d, 'acquired': True, 'kept_wrong_concept': False, 'asked': 2} for d, n in (('D1', 3), ('D2', 2)) for i in range(n)]
        for d in ('D1', 'D2'):
            rows += [{'kind': 'B', 'arm': x, 'id': f'{d}-B', 'domain': d, 'acquired': x == 'SAME' and d == 'D1', 'kept_wrong_concept': False, 'asked': 2, 'uses': 1, 'work': 1.0} for x in C.LEARN]
            rows += [{'kind': 'T', 'arm': x, 'id': f'{d}-T', 'domain': d, 'right': x == 'SAME' and d == 'D2', 'wrong': False, 'concepts': 1, 'concepts_held': 1, 'needed_picked': 1} for x in C.SOLVE]
        rows += [{'kind': 'B', 'arm': x, 'id': 'D2-C', 'domain': 'D2', 'acquired': True, 'kept_wrong_concept': False, 'asked': 2, 'uses': 0, 'work': 1.0} for x in C.LEARN]        # only D2 has a comparison concept
        on = {'helpers': True, 'capture': True, 'lib_restore': True}; [r.update(switches=on) for r in rows]
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            write = lambda: (Path(t) / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')  # noqa: E731
            write(); self.assertIsInstance(C.verdict(t, 1)['next_to_the_verdict_without_the_corrected_domain'], str); old, C.CORRECTED = C.CORRECTED, 'D1'
            try: v = C.verdict(t, 1)
            finally: C.CORRECTED = old
            s = v['by_number_of_a_concepts']; self.assertEqual(v['switches']['jobs without, by arm'], {})
            next(r for r in rows if r['arm'] == 'OTHER' and r['kind'] == 'B')['switches'] = {**on, 'capture': False}; write(); bad = C.verdict(t, 1)      # one job in one arm is enough
        only = v['next_to_the_verdict_only_domains_with_a_comparison_concept']; self.assertEqual((v['verdict'], only['domains'], only['verdict']), ({'learning': 'PROMISING', 'solving': 'PROMISING'}, 1, {'learning': 'NO', 'solving': 'PROMISING'}))
        self.assertEqual(v['next_to_the_verdict_without_the_corrected_domain'], only)                                              # here both leave D2 alone
        by = v['batch_b_by_use']; self.assertEqual((by['True']['concepts'], by['True']['SAME'], by['False']['concepts'], by['False']['SAME']), (1, 0, 1, 1))                        # D1's win is not in it
        self.assertEqual((bad['verdict'], bad['switches']['jobs without, by arm']), ('INVALID', {'B OTHER': 1}))
        self.assertEqual([(s[k]['domains'], s[k]['learning, SAME vs NONE']['net'], s[k]['solving, SAME vs OTHER']['net']) for k in ('3', '2')], [(1, 1, 0), (1, 0, 1)])


class EarlierPieceTest(unittest.TestCase):
    def test_the_mark_for_earlier_sets_reaches_what_builds_on_it(self):
        import compound as C
        cs = {'A1': {'witness': ['reverse', X], 'earlier': True}, 'A2': {'witness': ['d_tail', X]}, 'B1': {'witness': ['sum', ['use', 'A1', X]]}, 'B2': {'witness': ['sum', ['use', 'A2', X]]}}
        self.assertEqual([C._known(cs, x) for x in (['A1'], ['A2'], ['B1'], ['B2'], ['A2', 'B1'], [])], [True, False, True, False, True, False])

    def test_the_screen_prints_counts_only(self):
        import argparse
        import contextlib
        import io
        import tempfile
        import compound as C
        with tempfile.TemporaryDirectory() as d:
            a = argparse.Namespace(material='toys', out=d, workers=1, secs=1.0, relearn=0.5); s = io.StringIO()
            with contextlib.redirect_stdout(s): r = C.screen(a)
            self.assertEqual((r['batch A concepts'], r['errors']), (2, {})); self.assertNotIn('Q-A1', s.getvalue())
            with self.assertRaises(SystemExit): C.screen(a)

    def test_a_win_through_the_concept_the_lesson_asks_for_is_counted_as_arranged(self):
        import tempfile
        import compound as C
        import procedure as P
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'store').mkdir(); o = {'material': 'toys', 'out': d, 'procedure': 'seeded-h', 'secs': 2.0, 'relearn': 1.0, 'places': 6, 'pair': {}}
            self.assertNotIn('error', C.job(('H', 'Q-A1', 'A', o))); C.pool(d, 'H-A', 'H-Q', ['Q-A1']); (a, ra), = C._store(d, 'H-Q')['pieces'].items()
            self.assertEqual(ra['of'], {'Q-A1': True})
            from rei import solver, taught
            old = taught.HELPERS[0], taught.CAPTURE[0], solver.LIB_RESTORE[0]; taught.HELPERS[0] = taught.CAPTURE[0] = solver.LIB_RESTORE[0] = False                                    # as if the environment had turned them off
            try: r = C.job(('B', 'Q-B1', 'HANDED', o)); self.assertEqual((taught.HELPERS[0], taught.CAPTURE[0], solver.LIB_RESTORE[0]), (False, False, False))
            finally: taught.HELPERS[0], taught.CAPTURE[0], solver.LIB_RESTORE[0] = old
            self.assertEqual(r['switches'], {'helpers': True, 'capture': True, 'lib_restore': True}); self.assertNotIn('error', r); self.assertNotIn('step_errors', r)
            self.assertEqual((r['acquired'], r['final_rests_on_earlier'], r['final_rests_on_earlier_elsewhere'], r['earlier_piece_again']), (True, 1, 0, 1))
            st = C._store(d, 'B-HANDED-Q-B1'); self.assertNotIn([a, X], st['library']); self.assertIn(a, st['pieces'])            # the earlier piece itself, no wrapper
        self.assertEqual(P.fresh([{'library': [], 'procedures': {}, 'pieces': {'p': {'final': False, 'of': {'A1': False}}}}, {'library': [], 'procedures': {}, 'pieces': {'p': {'final': True, 'of': {'A2': True}}}}])[1]['p']['of'],
                         {'A1': False, 'A2': True})                                                                                  # one piece, two concepts


if __name__ == '__main__':
    unittest.main()
