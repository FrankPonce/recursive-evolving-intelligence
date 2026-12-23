"""MBX II, Gate 2 review follow-up: implementation fixes, encoder ablations M0-M3, synthetic world v2, LinUCB
reproducibility (docs/research/mbx-ii-learning-contract.md §15-16)."""
import os
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rei.mbx import MBXConfig, MBXController  # noqa: E402
from rei.mbx import synthetic2 as W  # noqa: E402
from rei.mbx.budget import Ledger, topk_units  # noqa: E402
from rei.mbx.sparse import CANDIDATE, ENCODERS, SITUATION  # noqa: E402
from rei.mbx.types import CognitiveOutcome, MemoryRecord, executable_identity, freeze  # noqa: E402

SMALL = dict(n_cells=512, k_active=32)


def first_task(seed=3, **kw):
    return W.World(task_seed=seed, reward_seed=seed + 1, **kw).task()


class FixesTest(unittest.TestCase):
    def test_learnable_matches_emitted_sources(self):
        c = MBXController(MBXConfig(**SMALL))
        t, cands, meta = first_task()
        d = c.choose_activation(t, cands, mode='learn')
        self.assertIn(d.source, ('greedy', 'explore'))
        self.assertTrue(d.learnable)
        self.assertFalse(c.choose_activation(t, cands, mode='exam').learnable)

    def test_dependency_complete_identity(self):
        prog = freeze(['d_l00000001', ['input']])
        a = executable_identity(prog, {'d_l00000001': freeze(['sort', ['input']])})
        b = executable_identity(prog, {'d_l00000001': freeze(['reverse', ['input']])})
        self.assertNotEqual(a, b)
        e = {'id': 'abcdef0123456789', 'program': ['d_l00000001', ['input']], 'deps': {'d_l00000001': ['sort', ['input']]},
             'cases': [{'input': [2, 1], 'output': [1, 2]}], 'via': 'bidir'}
        r = MemoryRecord.from_ctx_entry(e)
        self.assertEqual((r.ref, r.ctx_id, r.op_name), (a, 'abcdef0123456789', 'd_mabcdef0123'))

    def test_activation_set_is_explicit(self):
        c = MBXController(MBXConfig(**SMALL))
        t, cands, meta = first_task()
        d = c.choose_activation(t, cands[:4], mode='learn')
        self.assertEqual(d.source, 'forced')
        self.assertEqual(d.activation_set, tuple(x.ref for x in cands[:4]))
        d = c.choose_activation(t, cands, mode='exam')
        self.assertEqual(d.activation_set, tuple(x.ref for x in cands[:3]) + (d.selected_ref,))

    def test_act_takes_the_minimal_path(self):
        t, cands, meta = first_task()
        d = MBXController(MBXConfig(scorer='act', **SMALL)).choose_activation(t, cands, mode='exam')
        self.assertEqual(d.path, 'deployment')
        self.assertNotIn('mbx_features', dict(d.decision_work))
        self.assertEqual(d.selected_ref, cands[3].ref)
        d = MBXController(MBXConfig(scorer='act', diagnostic_features=True, **SMALL)).choose_activation(t, cands, mode='exam')
        self.assertEqual(d.path, 'shared-interface')
        self.assertIn('mbx_features', dict(d.decision_work))
        self.assertEqual(d.selected_ref, cands[3].ref)

    def test_preflight_never_overshoots_the_controller_limit(self):
        t, cands, meta = first_task()
        full = sum(dict(MBXController(MBXConfig(**SMALL)).choose_activation(t, cands, mode='exam').decision_work).values())
        for limit in (0, 500, full // 3, full // 2, full - 1):
            c = MBXController(MBXConfig(**SMALL))
            d = c.choose_activation(t, cands, budget=limit, mode='learn')
            self.assertEqual((d.source, d.fallback_reason, d.selected_ref), ('fallback', 'budget', cands[3].ref), limit)
            work = sum(v for k, v in d.decision_work if k != 'mbx_learn')
            self.assertLessEqual(work, limit)
            before = c.export_state()['scorer']
            out = CognitiveOutcome(d.decision_id, d.selected_ref, accepted=True,
                                   solution_dependencies=frozenset({cands[3].record.op_name}))
            self.assertIn('fallback', c.observe(d, out))
            self.assertEqual(c.export_state()['scorer'], before)

    def test_preflight_respects_the_task_allowance(self):
        from rei import work

        class FakeMeter:                            # a meter that prices MBX counters (as after the migration)
            def __init__(self):
                self.c = {k: 0 for k in ('mbx_features', 'mbx_project', 'mbx_select', 'mbx_score', 'mbx_rank')}
                self.units_rate = {k: 1 for k in self.c}
                self.limit = 2000

            def units(self):
                return sum(self.c.values())

            def charge(self, k, n=1):
                self.c[k] += n
        m = FakeMeter()
        work._ACTIVE.append(m)
        try:
            t, cands, meta = first_task()
            d = MBXController(MBXConfig(**SMALL)).choose_activation(t, cands, mode='learn')
        finally:
            work._ACTIVE.pop()
        self.assertEqual((d.source, d.fallback_reason), ('fallback', 'budget'))
        self.assertLessEqual(m.units(), m.limit)

    def test_topk_cost_model(self):
        self.assertEqual(topk_units(4096, 0, 128), 4096)
        self.assertGreater(topk_units(4096, 1000, 128), topk_units(4096, 100, 128))


class EncoderTest(unittest.TestCase):
    def vectors(self, seed=5):
        from rei.mbx import features as F
        t, cands, meta = first_task(seed)
        anchors, elig = cands[:3], cands[3:]
        tb, cb = F.task_block(t), F.context_block(t, anchors, len(elig), None, [])
        xs = [F.to_vector(tb, cb, F.memory_block(c.record), F.relation_block(t, c, anchors)) for c in elig]
        return F.to_vector(tb, cb), xs

    def test_all_encoders_deterministic_and_bounded(self):
        xsh, xs = self.vectors()
        for name in ('M0', 'M1', 'M2', 'M3'):
            cfg = MBXConfig(encoder=name)
            a = ENCODERS[name](cfg).encode(xsh, xs, Ledger())
            b = ENCODERS[name](cfg).encode(xsh, xs, Ledger())
            self.assertEqual(a, b, name)
            for K in a['codes']:
                self.assertLessEqual(len(K) + len(a['K_sit']), 128, name)

    def test_m1_balanced_fan_in(self):
        e = ENCODERS['M1'](MBXConfig(encoder='M1'))
        S, C = set(SITUATION), set(CANDIDATE)
        for idx in e.proj.idx[:200]:
            self.assertEqual(sum(i in S for i in idx), 4)
            self.assertEqual(sum(i in C for i in idx), 8)

    def test_m2_populations(self):
        xsh, xs = self.vectors()
        e = ENCODERS['M2'](MBXConfig(encoder='M2'))
        out = e.encode(xsh, xs, Ledger())
        self.assertTrue(all(0 <= j < 1024 for j in out['K_sit']) and len(out['K_sit']) <= 32)
        for K in out['codes']:
            self.assertTrue(all(1024 <= j < 4096 for j in K))
            self.assertLessEqual(sum(j < 2048 for j in K), 32)
            self.assertLessEqual(sum(j >= 2048 for j in K), 64)

    def test_m3_ignores_candidate_common_input(self):
        xsh, xs = self.vectors()
        e = ENCODERS['M3'](MBXConfig(encoder='M3'))
        shifted = [[v + (512 if d in (70, 71, 140) else 0) for d, v in enumerate(x)] for x in xs]
        self.assertEqual(e.encode(xsh, xs, Ledger())['codes'], e.encode(xsh, shifted, Ledger())['codes'])

    def test_every_dimension_reaches_some_drive(self):
        self.assertEqual(sorted(SITUATION + CANDIDATE), list(range(256)))
        for d in (242, 244, 245, 246):                   # relation validity bits (Gate 2 review fix)
            self.assertIn(d, CANDIDATE)


class WorldV2Test(unittest.TestCase):
    def test_streams_are_independent(self):
        a = [W.World(task_seed=1, reward_seed=2).task()[0] for _ in range(1)]
        b = [W.World(task_seed=1, reward_seed=99).task()[0] for _ in range(1)]
        self.assertEqual(a, b)
        self.assertEqual([x[0] for x in W.eval_set(7, 5)], [x[0] for x in W.eval_set(7, 5)])

    def test_balanced_types_and_positions(self):
        w = W.World(task_seed=4, reward_seed=5)
        seen = set()
        for _ in range(24):
            t, cands, meta = w.task()
            pos = [c.ref for c in cands].index(meta['useful_ref']) - 3
            seen.add((meta['kind'], pos))
        self.assertEqual(len(seen), 24)

    def test_packaged_memories_behave_identically(self):
        t1, c1, _ = W.World(task_seed=8, reward_seed=1).task()
        t2, c2, _ = W.World(task_seed=8, reward_seed=1, packaged=True).task()
        self.assertEqual(t1, t2)
        self.assertEqual([c.outputs for c in c1], [c.outputs for c in c2])
        self.assertTrue(all(c.record.deps for c in c2[3:]))

    def test_nulls_report_no_participation(self):
        for null in ('random', 'zero_mean', 'permute'):
            w = W.World(task_seed=2, reward_seed=3, null=null)
            c = MBXController(MBXConfig(**SMALL))
            for _ in range(30):
                t, cands, meta = w.task()
                d = c.choose_activation(t, cands, mode='learn')
                out = w.outcome(d, cands, meta)
                self.assertEqual(out.solution_dependencies, frozenset())
                c.observe(d, out)

    def test_permutation_null_resolves_everything(self):
        c = MBXController(MBXConfig(**SMALL))
        W.train(c, W.World(task_seed=2, reward_seed=3, null='permute'), 60)
        self.assertEqual(c.pending_count(), 0)
        self.assertEqual(c.state.step, 60)


class LinUCBReproducibilityTest(unittest.TestCase):
    """LinUCB keeps IEEE doubles (the documented exception to the integer contract): its trajectory must still be
    identical across processes with different hash seeds on one platform and Python build."""

    def test_cross_process(self):
        code = ("import sys; sys.path.insert(0, r'%s'); from rei.mbx import MBXController, MBXConfig;"
                "from rei.mbx import synthetic2 as W; c = MBXController(MBXConfig(scorer='linucb', n_cells=512, k_active=32));"
                "W.train(c, W.World(task_seed=1, reward_seed=2), 12); print(c.state_hash())" % ROOT)
        outs = set()
        for seed in ('0', '4242'):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            outs.add(subprocess.run([sys.executable, '-I', '-c', code], capture_output=True, text=True, env=env,
                                    check=True).stdout.strip())
        self.assertEqual(len(outs), 1, outs)


if __name__ == '__main__':
    unittest.main()
