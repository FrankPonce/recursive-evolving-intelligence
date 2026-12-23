"""FAILURE-PROFILER unit gate: synthetic planted traces for every labelled cause (experiments/FAILURE-PROFILER/PLAN.md),
the REI view cannot reach hidden material, and the recorder's search statistics change no row (Python backend; the
native identity check is tests/test_observe.py, which runs the default backend)."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'FAILURE-PROFILER'))

from rei import solver  # noqa: E402,F401
import profiler as P  # noqa: E402

S = 1e11
C1, C2, C3, C4, C5, C6, C7, C8 = P.CAUSES


def ev(i, kind, source=None, inputs=None, outputs=None, units=0, deps=None):
    return {'event': i, 'episode': 'ep', 'kind': kind, 'source': source, 'inputs': inputs or {}, 'outputs': outputs or {},
            'work_units': units, 'deps': deps or [], 'provenance': {'tag': 't'}}


def stage(i, src, spent, stop, start_units=0, cap=None, seconds=1.0, **o):
    ins = {'seconds': seconds}
    if cap is not None:
        ins['cap_given_s'] = cap
    return [ev(i, 'STRATEGY_STARTED', src, inputs=ins, units=start_units),
            ev(i + 1, 'STRATEGY_FINISHED', src, outputs=dict(o, stop=stop, found=False), units=start_units + spent, deps=[i])]


def episode(*stages_, allowance=10.0, sig='abc', offer=None, extra=()):
    evs = [ev(1, 'TASK_RECEIVED', inputs={'allowance_s': allowance, 'signature': sig})]
    if offer is not None:
        evs.append(ev(2, 'MEMORY_RETRIEVED', 'library-offer', outputs=offer))
    for s in stages_:
        evs += s
    return evs + list(extra)


ROW = {'arm': 'A', 'id': 't', 'found': False, 'fit': None, 'via': None, 'units': 10 * S, 'exhausted': False}
TASK = {'id': 't', 'cases': [{'input': [3, 1, 2], 'output': [1, 2, 3]}, {'input': [9, 4], 'output': [4, 9]}],
        'hidden': [{'input': [5, 7, 6], 'output': [5, 6, 7]}]}


REF = {'bidir': 0.2, 'compose1': 0.2}


def labels(evs, row=ROW, task=TASK, libs=None, ref=REF):
    libs = libs or {}
    with P._entries(libs):
        return (P.dev_view(evs, row, task, libs, ref), P.rei_view(P.visible(evs, row, task, libs, ref)))


class TestCauses(unittest.TestCase):
    def test_c1_duplicates(self):
        d, r = labels(episode(stage(10, 'bidir', 9 * S, 'allowance', generated=5000, new_behaviours=500)))
        self.assertEqual((d[C1], r[C1]), ('present', 'present'))   # 0.10 <= 0.6 x median 0.2
        self.assertTrue(P.recoverable(C1, d))                 # duplicates cost when the work ran out
        d, _ = labels(episode(stage(10, 'bidir', 9 * S, 'allowance', generated=5000, new_behaviours=900)))
        self.assertEqual(d[C1], 'absent')                     # 0.18: the run's usual repetition
        d, _ = labels(episode(stage(10, 'bidir', 9 * S, 'allowance', generated=5000, new_behaviours=500)), ref={})
        self.assertEqual(d[C1], 'unknown')                    # no reference for the stage
        d, _ = labels(episode(stage(10, 'deduce', 9 * S, 'allowance', generated=0)))
        self.assertEqual(d[C1], 'unknown')

    def test_c2_work_bound_and_c6_visible(self):
        d, _ = labels(episode(stage(10, 'bidir', 9 * S, 'allowance', generated=10)))
        self.assertEqual((d[C2], d[C6]), ('present', 'search ran out'))
        d, _ = labels(episode(stage(10, 'bidir', 1 * S, 'space'), stage(20, 'compose1', 1 * S, 'space')),
                      row=dict(ROW, units=2 * S))
        self.assertEqual((d[C2], d[C6]), ('absent', 'space ended'))
        d, _ = labels(episode(stage(10, 'bidir', 1 * S, 'space')), row=dict(ROW, exhausted=True))
        self.assertEqual(d[C2], 'present')

    def test_c3_partial(self):
        d, r = labels(episode(stage(10, 'compose1', S, 'space', partial_best=3, partial_cases=4, partial_full=0)))
        self.assertEqual((d[C3], r[C3]), ('present', 'present'))
        d, _ = labels(episode(stage(10, 'compose1', S, 'space', partial_best=1, partial_cases=4, partial_full=0)))
        self.assertEqual(d[C3], 'absent')
        d, _ = labels(episode(stage(10, 'bidir', S, 'space')))
        self.assertEqual(d[C3], 'unknown')

    def test_c4_knowledge_not_offered(self):
        lib = {'d_lsort0001': ['sort', ['input']], 'd_lrev00001': ['reverse', ['input']]}
        off = {'offered_names': ['d_lrev00001'], 'offered_names_truncated': False, 'library_digest': 'L1', 'entries': 2}
        d, r = labels(episode(stage(10, 'bidir', S, 'space'), offer=off), libs={'L1': lib})
        self.assertEqual((d[C4], r[C4]), ('present', 'present'))
        off2 = dict(off, offered_names=['d_lsort0001', 'd_lrev00001'])
        d, r = labels(episode(stage(10, 'bidir', S, 'space'), offer=off2), libs={'L1': lib})
        self.assertEqual((d[C4], r[C4]), ('absent', 'absent'))
        self.assertEqual(d['entries_fit_all_offered'], 1)
        # an entry that fits the visible cases but not the hidden one: REI sees it, the developer report does not
        lib3 = {'d_lfirst0001': ['sort', ['input']]}
        task3 = dict(TASK, hidden=[{'input': [5, 7, 6], 'output': [7, 6, 5]}])
        off3 = dict(off, offered_names=[])
        d, r = labels(episode(stage(10, 'bidir', S, 'space'), offer=off3), task=task3, libs={'L1': lib3})
        self.assertEqual((d[C4], r[C4]), ('absent', 'present'))
        d, _ = labels(episode(stage(10, 'bidir', S, 'space')))
        self.assertEqual(d[C4], 'unknown')                    # no offer recorded

    def test_c5_discarded(self):
        row = dict(ROW, found=True, fit=True, hidden_kernel=False, mh_oracle={'groups': 2, 'hidden_valid_groups': 1, 'any': True})
        d, r = labels(episode(stage(10, 'bidir', S, 'found'), extra=[ev(90, 'HYPOTHESES_DISAGREE')]), row=row)
        self.assertEqual((d[C5], r[C5]), ('present', 'absent'))
        self.assertIn('alternatives disagreed', r['c5_kinds'])
        sel = ev(95, 'CANDIDATE_SELECTED', outputs={'found': True}); sel['mechanism'] = 'rei.solver'
        d, r = labels(episode(stage(10, 'bidir', S, 'found'), extra=[sel]), row=dict(ROW, exhausted=True))
        self.assertEqual((d[C5], r[C5]), ('present', 'present'))           # the acceptance guard refused REI's fit
        sel2 = dict(sel, outputs={'found': False})
        d, _ = labels(episode(stage(10, 'bidir', S, 'allowance'), extra=[sel2]), row=dict(ROW, exhausted=True))
        self.assertEqual(d[C5], 'absent')                                  # exhausted inside the search: nothing refused
        d, r = labels(episode(stage(10, 'compose1', S, 'space', partial_best=2, partial_cases=2, partial_full=1)))
        self.assertEqual((d[C5], r[C5]), ('present', 'present'))
        d, _ = labels(episode(stage(10, 'bidir', S, 'allowance')))
        self.assertEqual(d[C5], 'absent')

    def test_c4_lifelong_union_of_offers(self):
        # two solves of one lifelong task, the library grew between them: the union of offers and libraries is used
        lib1 = {'d_lrev00001': ['reverse', ['input']]}
        lib2 = dict(lib1, d_lsort0001=['sort', ['input']])
        o1 = {'offered_names': [], 'offered_names_truncated': False, 'library_digest': 'L1'}
        o2 = {'offered_names': ['d_lsort0001'], 'offered_names_truncated': False, 'library_digest': 'L2'}
        e = episode(stage(10, 'bidir', S, 'space'), offer=o1, extra=[ev(80, 'MEMORY_RETRIEVED', 'library-offer', outputs=o2)])
        d, r = labels(e, libs={'L1': lib1, 'L2': lib2})
        self.assertEqual((d[C4], r[C4]), ('absent', 'absent'))   # sort was offered in the second solve
        d, _ = labels(e, libs={'L1': lib1})                       # second library not recorded: unknown, not partial
        self.assertEqual(d[C4], 'unknown')

    def test_reference_medians(self):
        eps = {'a': episode(stage(10, 'bidir', S, 'space', generated=1000, new_behaviours=100)),
               'b': episode(stage(10, 'bidir', S, 'space', generated=1000, new_behaviours=200)),
               'c': episode(stage(10, 'bidir', S, 'space', generated=1000, new_behaviours=300)),
               'd': episode(stage(10, 'bidir', S, 'space', generated=50, new_behaviours=1))}   # too few candidates
        self.assertEqual(P.reference(eps), {'bidir': 0.2})
        self.assertEqual(P._repeated(eps, ['a', 'b']), round(1 - 300 / 2000, 4))

    def test_c7_cluster(self):
        labs = {f't{i}': {} for i in range(5)}
        sig = {'t0': 'a', 't1': 'a', 't2': 'a', 't3': 'b', 't4': None}
        P.cluster(labs, sig)
        self.assertEqual([labs[f't{i}'][C7] for i in range(5)], ['present'] * 3 + ['absent', 'unknown'])

    def test_primary_only_label_and_table(self):
        labs = {'a': {C2: 'present', C3: 'present', C6: 'search ran out', C1: 'present'},
                'b': {C2: 'present', C6: 'search ran out'},
                'c': {C2: 'absent', C6: 'space ended', C5: 'present'},
                'd': {C2: 'unknown', C6: 'unknown'},
                'e': {C1: 'present', C2: 'absent', C6: 'space ended'}}
        P.assign_primary(labs)
        self.assertEqual([labs[k]['primary'] for k in 'abcde'], [C3, C2, C5, P.NO_CAUSE, C6])
        self.assertEqual(labs['a']['present'], [C1, C2, C3])     # every label kept; C1 counts (with C2)
        self.assertEqual(labs['e']['present'], [C6])             # C1 without C2 does not count
        t = {r['cause']: r for r in P.table(labs)}
        self.assertEqual((t[C2]['tasks'], t[C2]['only_label'], t[C2]['primary']), (2, 1, 1))
        self.assertEqual((t[C6]['tasks'], t[C6]['only_label']), (2, 1))
        self.assertEqual(t[P.NO_CAUSE]['tasks'], 1)
        self.assertEqual(t[C6]['unknown'], 1)
        self.assertEqual(P.table(labs)[-1]['cause'], P.NO_CAUSE)


class TestLoading(unittest.TestCase):
    def test_episode_ids_shared_across_workers_and_recordings(self):
        import json
        import tempfile

        def ep(tag, spent, found):
            evs = [ev(1, 'TASK_RECEIVED', inputs={'allowance_s': 10.0}), ev(2, 'STRATEGY_STARTED', 'bidir', inputs={'seconds': 2.0}),
                   ev(3, 'STRATEGY_FINISHED', 'bidir', outputs={'stop': 'found' if found else 'allowance', 'found': found},
                      units=spent, deps=[2])]
            for e in evs:
                e['episode'] = 'ep00001-same'; e['provenance'] = {'tag': tag}
            return evs
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            # two workers, same episode id and event ids; worker 1 also holds a second recording reusing the id
            (d / 'trace-w0.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in ep('A', 1 * S, True)), encoding='utf-8')
            (d / 'trace-w1.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in ep('B', 5 * S, False) + ep('C', 3 * S, True)),
                                              encoding='utf-8')
            eps, _ = P.load_episodes(d)
            got = {k: [(s['spent'], s['found']) for s in P.stages(v)] for k, v in eps.items()}
            self.assertEqual(got, {'A': [(1 * S, True)], 'B': [(5 * S, False)], 'C': [(3 * S, True)]})
            rep = P.stage_report(eps, ['A', 'B', 'C'])['bidir']
            self.assertEqual((rep['runs'], rep['finds'], rep['spent_s'], rep['allotted_s'], rep['overran_runs']),
                             (3, 2, 9.0, 6.0, 1))                     # B spent 5 s of 2 s: > 1.5 x
            self.assertEqual(rep['finds_per_ref_s'], round(2 / 9.0, 5))

    def test_lifelong_rows_episodes_and_library_deltas(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            rows = [dict(ROW, arm='ON', id='S0A:1', family='S0'), dict(ROW, arm='OFF', id='S0A:1', family='S0')]
            (d / 'rows-S0-ON.jsonl').write_text(json.dumps(rows[0]) + '\n', encoding='utf-8')
            (d / 'rows-S0-OFF.jsonl').write_text(json.dumps(rows[1]) + '\n', encoding='utf-8')
            def root(ep, i):
                e = ev(i, 'TASK_RECEIVED', inputs={'allowance_s': 6.0}); e['episode'] = ep; e['provenance'] = {'tag': 'S0A:1'}
                return e
            def off(ep, i, dig, names, new):
                e = ev(i, 'MEMORY_RETRIEVED', 'library-offer', outputs={'library_digest': dig, 'offered_names': [],
                                                                        'offered_names_truncated': False,
                                                                        'library_names': names, 'library_new': new})
                e['episode'] = ep
                return e
            evs = [root('ep1', 1), off('ep1', 2, 'L1', ['d_la'], {'d_la': ['sort', ['input']]}),
                   root('ep2', 3), off('ep2', 4, 'L2', ['d_la', 'd_lb'], {'d_lb': ['reverse', ['input']]})]
            (d / 'trace-S0-ON.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in evs), encoding='utf-8')
            r = P.load_rows(d, 'ON')
            self.assertEqual(list(r), ['S0A:1']); self.assertEqual(r['S0A:1']['arm'], 'ON')
            eps, libs = P.load_episodes(d)
            self.assertEqual(sum(e['kind'] == 'TASK_RECEIVED' for e in eps['S0A:1']), 2)   # both solves of the task
            self.assertEqual(libs['L2'], {'d_la': ['sort', ['input']], 'd_lb': ['reverse', ['input']]})
            v = P.rei_view(P.visible(eps['S0A:1'], r['S0A:1'], TASK, libs))
            self.assertEqual(v[C4], 'present')                   # sort fits the visible cases, never offered

    def test_c8_cost(self):
        e = episode(stage(10, 'deduce', 3 * S, 'allowance', cap=3.0, seconds=3.0),
                    stage(20, 'bidir', 1 * S, 'space', start_units=3 * S, cap=5.0, seconds=5.0))
        d, r = labels(e, row=dict(ROW, units=4 * S))
        self.assertEqual((d[C8], r[C8]), ('present', 'present'))
        d, _ = labels(e, row=dict(ROW, units=10 * S))
        self.assertEqual(d[C8], 'absent')
        skipped = episode(stage(10, 'deduce', 9 * S, 'allowance', cap=9.0, seconds=9.0),
                          [ev(30, 'STRATEGY_FINISHED', 'bidir', outputs={'skipped': 'no time left'})])
        self.assertEqual(labels(skipped)[0][C8], 'present')
        self.assertEqual(labels(episode(stage(10, 'bidir', S, 'space')))[0][C8], 'unknown')
        over = labels(episode(stage(10, 'macfac-v1', 4 * S, 'allowance', seconds=2.0)))[0]
        self.assertEqual((over[C8], over['overran']), ('present', ['macfac-v1']))   # 4 s spent of 2 s allotted
        self.assertEqual(labels(episode(stage(10, 'macfac-v1', 3 * S, 'allowance', seconds=2.0)))[0]['overran'], [])


class TestAgreement(unittest.TestCase):
    def test_contingency_kappa_and_rule(self):
        import agreement as A
        mk = lambda c6: {'dev': {C6: c6, 'primary': C6}, 'rei': {C6: c6, 'primary': C6}}
        labels = {f's{i}': mk('space ended') for i in range(8)}             # 8 solvable, labelled space ended
        labels.update({f'u{i}': mk('search ran out') for i in range(8)})    # 8 unsolvable, labelled ran out
        labels['s8'] = mk('search ran out'); labels['u8'] = mk('space ended'); labels['x'] = mk('unknown')
        solv = {f's{i}' for i in range(9)} | {'x'}; unsolv = {f'u{i}' for i in range(9)} | {'gone'}
        rep = A.compare(labels, solv, unsolv)
        d = rep['dev']
        self.assertEqual(d['compared'], 18); self.assertEqual(d['agreement'], round(16 / 18, 4))
        self.assertEqual(d['c6_by_list']['unknown | solvable'], 1)
        self.assertEqual(rep['listed_not_failed_here'], 1)
        self.assertAlmostEqual(d['kappa'], 0.7778, places=4)
        self.assertTrue(d['useful_for_missing_abstraction'])
        flat = {k: mk('space ended') for k in labels}                       # one label for everything: no separation
        self.assertFalse(A.compare(flat, solv, unsolv)['dev']['useful_for_missing_abstraction'])


class TestReiViewIsolation(unittest.TestCase):
    def test_hidden_fields_cannot_change_the_rei_view(self):
        lib = {'d_lsort0001': ['sort', ['input']]}
        off = {'offered_names': [], 'offered_names_truncated': False, 'library_digest': 'L1', 'entries': 1}
        e = episode(stage(10, 'compose1', 9 * S, 'allowance', generated=900, new_behaviours=50, partial_best=1,
                          partial_cases=2, partial_full=0), offer=off)
        row = dict(ROW, found=True, fit=True, hidden_kernel=True, mh_oracle={'any': True}, oracle2={'x': 1},
                   hidden_compiled=True)
        base = P.rei_view(P.visible(e, row, TASK, {'L1': lib}, REF))
        flipped = dict(row, hidden_kernel=False, mh_oracle={'any': False}, oracle2=None, hidden_compiled=False)
        task2 = dict(TASK, hidden=[{'input': [1], 'output': [99]}])
        with P._entries({'L1': lib}):
            a = P.rei_view(P.visible(e, row, TASK, {'L1': lib}, REF))
            b = P.rei_view(P.visible(e, flipped, task2, {'L1': lib}, REF))
        self.assertEqual(a, b)
        self.assertEqual(set(base) - {'stages'}, set(a) - {'stages'})

    def test_visible_record_holds_no_hidden_material(self):
        row = dict(ROW, hidden_kernel=True, mh_oracle={'any': True}, oracle2={'k': 1}, hidden_compiled=True)
        rec = P.visible([], row, TASK, {})
        self.assertFalse(set(rec.row) & set(P.HIDDEN_ROW_KEYS))
        self.assertEqual(set(rec.row), set(P.VISIBLE_ROW_KEYS))
        self.assertEqual(len(rec.cases), len(TASK['cases']))
        for c in rec.cases:
            self.assertEqual(set(c), {'input', 'output'})
        self.assertFalse(hasattr(rec, 'hidden') or hasattr(rec, '__dict__'))
        with self.assertRaises(TypeError):
            P.rei_view({'events': [], 'row': row})            # only a VisibleRecord is accepted

    def test_rei_view_source_never_names_hidden_fields(self):
        import inspect
        src = ''.join(inspect.getsource(f) for f in (P.rei_view, P._c1, P._c2, P._c3, P._c4, P._c5_visible, P._c6_visible,
                                                     P._c8, P.stages, P.visible))
        for k in P.HIDDEN_ROW_KEYS + ("'hidden'",):
            self.assertNotIn(k, src)


class TestRecorderIdentityPython(unittest.TestCase):
    def test_stats_change_no_row_python_backend(self):
        from rei import backend, observe, work as W
        from exnihilo.cosmos import dump
        sys.path.insert(0, str(ROOT / 'tests'))
        from test_observe import TASKS
        prev, prev_explicit = backend.APPLIED[0], backend.EXPLICIT[0]
        backend.apply('python')
        try:
            def run(level):
                rei = solver.Rei(mode='single-shot'); rows = []
                with solver.language(), observe.recording(level) as evs:
                    for t in TASKS:
                        m = W.Meter()
                        with W.work_mode(m), rei.exam():
                            r = rei.solve(t, 0.5)
                        rows.append((dump(r.get('program')), r.get('via'), m.units(), {k: m.c[k] for k in W.COUNTERS}))
                    n_stats = sum('stop' in (e.get('outputs') or {}) for e in evs)
                return rows, n_stats
            run('OFF')
            off, _ = run('OFF')
            det, n = run('DETAILED')
            self.assertEqual(off, det)
            self.assertGreater(n, 0)
        finally:
            if prev is not None and prev != 'python':
                backend.apply(prev)
            backend.EXPLICIT[0] = prev_explicit


if __name__ == '__main__':
    unittest.main()
