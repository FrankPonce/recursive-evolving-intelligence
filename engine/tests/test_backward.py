"""Persistent witness integration (exnihilo/witnesses.py, exnihilo/backward.py, Genesis witness methods).

Parity: the core engine makes the same decisions as the engine confirmed in PREREG_PROP1A
(examples/prop1_parity.py Gen1Counted) on real forward tables. Persistence: saving and restoring Genesis preserves its
acquired witnesses and their behaviour. Lifecycle: receiver validation, revocation, rollback, utility, provenance.
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import backward, pulsar, search  # noqa: E402
from exnihilo import witnesses as W  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402

X = ['input']
LISTS = [[3, 1, 4, 1, 5], [2, 7, 1, 8], [9, 9, 3], [6, 0, 6, 5, 2], [4, 8, 15, 16, 23, 42], [5, 5]]


def task(prog, tid):
    with W.substrate(): return {'id': tid, 'cases': [{'input': x, 'output': execute(prog, x, {})} for x in LISTS]}


def forward(tk, seconds=0.6):
    """Accelerated core enumerator run on a task (forward table source)."""
    with W.substrate():
        xs = [c['input'] for c in tk['cases']]; e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.run(seconds)
    return e


class WitnessCapabilities(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.caps = W.load_archive()

    def test_confirmed_archive_loads_and_is_immutable(self):
        self.assertEqual(len(self.caps), 15)  # 18 slots: 12 one-sided/inverse + 3 decomposition pairs
        d = tempfile.mkdtemp()
        try:
            p = Path(d) / 'witnesses.json'; shutil.copy(ROOT / W.CONFIRMED_ARCHIVE, p)
            p.write_bytes(p.read_bytes() + b' ')
            with self.assertRaises(ValueError): W.load_archive(p)
        finally: shutil.rmtree(d)

    def test_receiver_recertifies_and_rejects_bogus_witnesses(self):
        g = Genesis()
        bogus = W.capability(W.impl('pair', ['number', 'number'], 'list', 'decompose', None, [['d_head', X], ['d_head', X]]), 'cosmos:test')
        ok, info = g.admit_witness(bogus); self.assertFalse(ok); self.assertIn('certified requires 1.0', info)
        wrong_sig = W.capability(W.impl('reverse', ['number'], 'list', 'inverse', 0, [['reverse', X]]), 'cosmos:test')
        self.assertFalse(g.admit_witness(wrong_sig)[0])
        tampered = json.loads(json.dumps(self.caps[0])); tampered['implementation']['programs'] = [['sum', X]]
        self.assertFalse(g.admit_witness(tampered)[0])  # identity mismatch
        self.assertNotIn('witnesses', g.state)  # nothing admitted: state section still absent

    def test_convergent_identity_records_both_origins(self):
        g = Genesis()
        for c in self.caps: self.assertTrue(g.admit_witness(c)[0])
        for c in W.human_witnesses(): self.assertTrue(g.admit_witness(c)[0])
        ws = g.state['witnesses']['entries']
        both = [c for c in ws.values() if len(c.get('origins', [])) == 2]
        self.assertEqual(sorted(c['capability']['implementation']['op'] for c in both), ['d_cons', 'd_snoc', 'pair', 'reverse'])
        self.assertEqual(len(g.witness_ids(provenance='human')), 2)  # add, subtract: different programs from Cosmos's


class EngineParity(unittest.TestCase):
    """Core engine == confirmed engine (Gen1Counted) on the same real forward tables, same witnesses, same order."""
    def test_same_programs_as_confirmed_engine(self):
        import prop0_bidir as P0
        import prop1_parity as PP
        import pulsar_ob1 as PO
        import ca2_diag
        pulsar.profile('accelerated')
        try:
            _, _, rel, unr = ca2_diag.generate(1, 8, 40); compared = 0; solved = 0
            with W.substrate():
                gen1_w = PP.cosmos_W(str(ROOT / 'results/prop1-v2-2026-12-02'), False)
                caps = W.load_archive()
                key = lambda w: ({'inverse': 0, 'decompose': 1, 'one-sided': 2}[w['form']], w['op'], str(w['arg']))
                core_w = sorted([backward.runtime(c['capability_id'], c['implementation']) for c in caps], key=key)
                self.assertEqual([key(w) for w in core_w], [key(w) for w in gen1_w])
                for t in (rel + unr)[:12]:
                    xs, ys, seen = [], [], set()
                    for c in t['cases']:
                        if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
                    e = PO.make_engine(True, xs, ys); e.aim(ys, 'plain'); r = e.go(cands=15000)
                    if r['found'] is not None: continue
                    tab, nums, lists = P0.build_table(e)
                    a, _ = PP.Gen1Counted(tab, nums, lists, 200000, gen1_w).run(ys, 3)
                    (b, path), _ = backward.Backward(tab, nums, lists, core_w, ops=200000).run(ys, 3)
                    self.assertEqual(dump(a), dump(b)); compared += 1; solved += b is not None
                    if b is not None: self.assertGreaterEqual(len(path), 1)
            self.assertGreaterEqual(compared, 5); self.assertGreaterEqual(solved, 2)
        finally:
            pulsar.profile('legacy')


class GenesisWitnesses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.caps = W.load_archive()
        # needs composition of two witnesses: d_cons(length(x), reverse-of-a-table-entry) style targets
        cls.t_comp = task(['d_cons', ['sum', X], ['d_snoc', ['reverse', ['sort', X]], ['length', X]]], 'comp')

    def organism(self):
        g = Genesis()
        for c in self.caps: g.admit_witness(c)
        return g

    def test_default_off_state_hash_unchanged(self):
        g = Genesis()
        core = {k: g.state[k] for k in ('version', 'substrate', 'library', 'op_cost', 'solved')}
        self.assertEqual(g.state_hash(), hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16])

    def test_save_load_preserves_witnesses_and_behaviour(self):
        g = self.organism(); e = forward(self.t_comp)
        p1, i1 = g._backward(self.t_comp, e, deadline=None, ops=300000)
        d = tempfile.mkdtemp()
        try:
            f = os.path.join(d, 'g.json'); h = g.save(f); g2 = Genesis.load(f)
            self.assertEqual(h, g2.state_hash()); self.assertEqual(g.witness_ids(), g2.witness_ids())
            p2, i2 = g2._backward(self.t_comp, e, deadline=None, ops=300000)
            self.assertEqual(dump(p1), dump(p2)); self.assertEqual(i1['path'], i2['path'])
        finally: shutil.rmtree(d)
        self.assertIsNotNone(p1)
        self.assertGreaterEqual(len(i1['path']), 2)  # composed: more than one witness on the derivation path
        with W.substrate():
            self.assertTrue(all(dump(execute(p1, c['input'], {})) == dump(c['output']) for c in self.t_comp['cases']))

    def test_revoke_rollback_and_utility(self):
        g = self.organism(); e = forward(self.t_comp)
        p, info = g._backward(self.t_comp, e, deadline=None, ops=300000); path = info['path']
        u = g.state['witnesses']['entries'][path[0]]['utility']
        self.assertEqual(u['on_solution_path'], 1); self.assertGreater(u['applied'], 0)
        g.feedback(self.t_comp, valid=False)
        self.assertEqual(u['invalid'], 1)
        h_before = g.snapshot_witnesses('s0')
        changed = g.adapt(min_applied=10 ** 9)  # invalid > valid deactivates the path witnesses
        self.assertTrue(set(path) <= set(changed))
        self.assertNotEqual(g.state_hash(), h_before)
        self.assertEqual(g.rollback_witnesses('s0'), h_before)
        g.set_witness_status(path[0], 'revoked', 'test')
        self.assertNotIn(path[0], g.witness_ids())
        with self.assertRaises(ValueError): g.set_witness_status(path[0], 'active', 'test')
        p2, info2 = g._backward(self.t_comp, e, deadline=None, ops=300000)
        self.assertNotIn(path[0], info2['path'])

    def test_bidirectional_reasoning_policy_runs(self):
        pulsar.profile('accelerated')
        try: g = self.organism(); p = g.reason(self.t_comp, seconds=3.0, policy='bidirectional')
        finally: pulsar.profile('legacy')
        self.assertIsNotNone(p)
        self.assertIn(g.last_reasoning['how'], ('forward', 'backward', 'forward-resumed'))


if __name__ == '__main__':
    unittest.main()


class SelectiveContract(unittest.TestCase):
    """SEL-1 (backward.Selective): with every feature off it IS Backward; with an unbounded budget it never loses a
    solution Backward finds (fallback pass retains all knowledge); the failure memo is reset when the active set changes."""
    @classmethod
    def setUpClass(cls):
        import prop0_bidir as P0
        import pulsar_ob1 as PO
        import ca2_diag
        pulsar.profile('accelerated')
        cls.cases = []
        try:
            _, _, rel, unr = ca2_diag.generate(2, 8, 40)
            with W.substrate():
                cls.ws = [backward.runtime(c['capability_id'], c['implementation']) for c in W.load_archive()]
                for t in (rel + unr)[:16]:
                    xs, ys, seen = [], [], set()
                    for c in t['cases']:
                        if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
                    e = PO.make_engine(True, xs, ys); e.aim(ys, 'plain'); r = e.go(cands=15000)
                    if r['found'] is None: cls.cases.append((P0.build_table(e), ys, t))
        finally: pulsar.profile('legacy')

    def test_all_features_off_equals_backward(self):
        with W.substrate():
            for (tab, nums, lists), ys, _ in self.cases:
                (a, pa), _ = backward.Backward(tab, nums, lists, self.ws, ops=150000).run(ys, 3)
                (b, pb), _ = backward.Selective(tab, nums, lists, self.ws, ops=150000, guard=False, memo=False, progressive=False).run(ys, 3)
                self.assertEqual(dump(a), dump(b)); self.assertEqual(pa, pb)

    def test_unbounded_selective_never_loses_a_solution(self):
        import ca2_diag
        n = 0
        with W.substrate():
            for (tab, nums, lists), ys, t in self.cases:
                (a, _), _ = backward.Backward(tab, nums, lists, self.ws, ops=10 ** 7).run(ys, 3)
                S = backward.Selective(tab, nums, lists, self.ws, ops=10 ** 7)
                (b, _), _ = S.run(ys, 3)
                (g, _), _ = backward.Selective(tab, nums, lists, self.ws, ops=10 ** 7, progressive=False).run(ys, 3)  # SEL1-G
                (gi, _), _ = backward.Selective(tab, nums, lists, self.ws, ops=10 ** 7, progressive=False, index=True).run(ys, 3)  # + index
                if a is not None: self.assertIsNotNone(gi); self.assertTrue(ca2_diag.fits(gi, t['cases']))
                if a is not None:
                    n += 1; self.assertIsNotNone(b); self.assertTrue(ca2_diag.fits(b, t['cases']))
                    self.assertIsNotNone(g); self.assertTrue(ca2_diag.fits(g, t['cases']))
                self.assertGreaterEqual(S.passes_run, 1)
        self.assertGreaterEqual(n, 3)

    def test_length_relation_is_derived_from_the_operator(self):
        with W.substrate():
            self.assertEqual(backward.length_relation('d_cons', ('number', 'list'), 'list', 0), {-1})  # tail = result - 1
            self.assertEqual(backward.length_relation('d_snoc', ('list', 'number'), 'list', 1), {-1})
            self.assertIsNone(backward.length_relation('add', ('number', 'number'), 'number', 0))

    def test_length_relation_tracks_implementation_and_multi_offset_does_not_index(self):
        from exnihilo.domains import installed
        with W.substrate():
            with installed({'d_tst': (('number', 'list'), 'list', lambda n, x: [n] + x)}):
                r1 = backward.length_relation('d_tst', ('number', 'list'), 'list', 0)
            with installed({'d_tst': (('number', 'list'), 'list', lambda n, x: [n, n] + x)}):  # same name and signature
                r2 = backward.length_relation('d_tst', ('number', 'list'), 'list', 0)
            self.assertEqual((r1, r2), ({-1}, {-2}))  # not a stale cache hit
            with installed({'d_tsv': (('number', 'list'), 'list', lambda n, x: x + [n] * (n % 2))}):
                rel = backward.length_relation('d_tsv', ('number', 'list'), 'list', 0)
            self.assertEqual(rel, {0, -1})
            (tab, nums, lists), ys, _ = SelectiveContract.cases[0]
            S = backward.Selective(tab, nums, lists, [], ops=10, index=True); S.guard_on = True; S._lidx = None
            w = {'op': 'd_cons', 'ins': ('number', 'list'), 'out': 'list', 'form': 'one-sided', 'arg': 0, 'program': lambda z: 0, 'id': 'x'}
            with installed({'d_tsv': (('number', 'list'), 'list', lambda n, x: x + [n] * (n % 2))}):
                w2 = dict(w, op='d_tsv'); skipped0 = S.index_skipped
                try: S._scan('list', lists, [w2], ys)
                except backward.Budget: pass
                self.assertEqual(S.index_skipped, skipped0)  # multi-offset relation: full pool, nothing skipped

    def test_memo_reset_when_active_set_changes(self):
        (tab, nums, lists), ys, _ = self.cases[0]
        with W.substrate():
            S = backward.Selective(tab, nums, lists, self.ws, ops=10 ** 6)
            S._configure(self.ws[:3], True); S.failed['x'] = 3
            S._configure(self.ws, False)
            self.assertEqual(S.failed, {}); self.assertEqual(S.active_counts[-2:], [3, len(self.ws)])


class GuardIsolation(unittest.TestCase):
    """Audit 2026-12-02: the image guard must be goal-local. A witness excluded for a parent goal must still be offered
    to a child goal it applies to, and the view of a goal must not depend on the path that reached it (memo validity)."""
    def test_child_sees_witness_excluded_for_parent_and_views_are_path_independent(self):
        xs = [[3, 1, 4], [2, 7, 1], [9, 9, 3], [6, 0, 6]]
        progs = [X, ['d_head', X], ['d_last', X], ['d_init', X], ['d_tail', X], ['reverse', X], ['sort', X], ['length', X]]
        with W.substrate():
            tab = {}
            for q in progs: tab[dump([execute(q, x, {}) for x in xs])] = q
            nums = [(json.loads(k), q) for k, q in tab.items() if all(backward.is_num(v) for v in json.loads(k))]
            lists = [(json.loads(k), q) for k, q in tab.items() if all(isinstance(v, list) for v in json.loads(k))]
            ws = [backward.runtime(c['capability_id'], c['implementation']) for c in W.load_archive()]
            pair_one = {w['id'] for w in ws if w['op'] == 'pair' and w['form'] == 'one-sided'}
            self.assertTrue(pair_one)

            class Rec(backward.Selective):
                def _one_sided(self, gk, pk, Y):
                    v = super()._one_sided(gk, pk, Y)
                    if self.guard_on: self.log.append((dump(Y), pk, tuple(sorted(w['id'] for w in v))))  # guarded pass only
                    return v
            Y = [[x[0] + 50, x[1] + 60, x[2] + 70] for x in xs]  # 3-element target: pair cannot produce it
            S = Rec(tab, nums, lists, ws, ops=300000, guard=True, memo=False, progressive=False); S.log = []
            S.run(Y, 3)
            parent = [ids for k, pk, ids in S.log if k == dump(Y)]
            self.assertTrue(parent and all(not (set(ids) & pair_one) for ids in parent))  # excluded at the parent
            child2 = [ids for k, pk, ids in S.log if pk == 'number' and all(isinstance(v, list) and len(v) == 2 for v in json.loads(k))]  # pair scans the number pool
            self.assertTrue(child2)  # recursion reached 2-element sub-goals
            self.assertTrue(all(set(ids) & pair_one for ids in child2))  # and pair is offered there
            views = {}
            for k, pk, ids in S.log: views.setdefault((k, pk), set()).add(ids)
            self.assertTrue(all(len(v) == 1 for v in views.values()))  # same goal -> same view on every path
