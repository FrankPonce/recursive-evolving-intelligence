import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import exchange as X  # noqa: E402
from exnihilo.cosmos import execute  # noqa: E402
import ms1_controller as M  # noqa: E402
import rs1_v2 as R  # noqa: E402


def run_transform(impl, x): return execute(impl, x, {})
def run_strategy(impl, f): return M.pick(impl, f)


def run_macro(impl, probe):
    w = R.make_world(probe['world'], probe['variant']); s = R.start(w)
    for a in probe.get('prefix', []): s = R.step(w, s, tuple(a))
    for a in impl:
        a = tuple(a)
        if a not in R.actions(w, s): raise ValueError('precondition failed')
        s = R.step(w, s, a)
    return [list(s[0]), list(s[1]), list(s[2])]


def macro_pre(pre, probe):  # receiver-side precondition checker for macros: first action executable in the probe state
    w = R.make_world(probe['world'], probe['variant']); s = R.start(w)
    for a in probe.get('prefix', []): s = R.step(w, s, tuple(a))
    return tuple(pre['first_action']) in R.actions(w, s)


def slow(impl, x):
    import time; time.sleep(3); return x


class TestEX0(unittest.TestCase):
    def setUp(self):
        self.reg = X.Registry({'transformation': run_transform, 'strategy': run_strategy, 'macro': run_macro},
                              preconditions={'macro': macro_pre})

    def test_transformation_roundtrip_and_identity(self):
        c = X.capability('transformation', ['reverse', ['input']], 'genesis', [[1, 2, 3], [4]], run_transform, ['list'], 'list')
        self.assertEqual(c['capability_id'], X.capability('transformation', ['reverse', ['input']], 'cosmos', [], run_transform)['capability_id'])
        self.assertEqual(self.reg.admit(c, 'cosmos')[0], True)
        self.assertEqual(len(self.reg.admitted[c['capability_id']]['validation_evidence']), 1)

    def test_refuses_self_validation_and_tampering(self):
        c = X.capability('transformation', ['reverse', ['input']], 'genesis:lineage8', [[1, 2]], run_transform)
        self.assertFalse(self.reg.admit(c, 'genesis')[0])
        t = dict(c); t['implementation'] = ['sort', ['input']]
        self.assertIn('identity', self.reg.admit(t, 'cosmos')[1])
        lie = dict(c); lie['behavioral_contract'] = {'probes': [[1, 2]], 'outputs_sha256': '0' * 64}
        self.assertIn('differs', self.reg.admit(lie, 'cosmos')[1])

    def test_strategy_and_macro_kinds(self):
        ctrl = [[['lib_overlap', '>=', 0.5], [['know', 10]]], [['plain', 10]]]
        probes = [{f: v for f in M.FEATS} for v in (0.0, 1.0)]
        s = X.capability('strategy', ctrl, 'genesis:ms1', probes, run_strategy, ['features'], 'schedule')
        self.assertTrue(self.reg.admit(s, 'cosmos')[0])
        m = X.capability('macro', [['g', 0], ['g', 0]], 'cosmos:rs1', [{'world': 1000, 'variant': 'clean'}], run_macro,
                         ['world-state'], 'world-state', preconditions={'first_action': ['g', 0]})
        self.assertTrue(self.reg.admit(m, 'genesis')[0])
        self.assertEqual(len(self.reg.use(m['capability_id'], {'world': 1000, 'variant': 'clean'})), 3)
        bare = X.Registry({'macro': run_macro})  # receiver without a precondition checker must refuse
        self.assertIn('cannot enforce', bare.admit(m, 'genesis')[1])

    def test_rollback_removes_dependents(self):
        a = X.capability('transformation', ['sort', ['input']], 'cosmos', [[3, 1]], run_transform)
        b = X.capability('transformation', ['reverse', ['sort', ['input']]], 'genesis', [[3, 1]], run_transform, dependencies=[a['capability_id']])
        self.assertFalse(self.reg.admit(b, 'cosmos')[0])  # dependency not yet admitted
        self.reg.admit(a, 'genesis'); self.assertTrue(self.reg.admit(b, 'cosmos')[0])
        self.assertEqual(set(self.reg.rollback(a['capability_id'])), {a['capability_id'], b['capability_id']})
        self.assertEqual(self.reg.admitted, {})

    def test_dependency_cycle_never_admitted(self):
        a = X.capability('transformation', ['sort', ['input']], 'cosmos', [[2, 1]], run_transform)
        b = X.capability('transformation', ['reverse', ['input']], 'cosmos', [[2, 1]], run_transform)
        a['dependencies'] = [b['capability_id']]; b['dependencies'] = [a['capability_id']]
        self.assertFalse(self.reg.admit(a, 'genesis')[0]); self.assertFalse(self.reg.admit(b, 'genesis')[0])
        selfdep = X.capability('transformation', ['sort', ['input']], 'cosmos', [[2, 1]], run_transform)
        selfdep['dependencies'] = [selfdep['capability_id']]
        self.assertIn('itself', self.reg.admit(selfdep, 'genesis')[1])

    def test_incompatible_substrate_and_stale_validation(self):
        reg = X.Registry({'transformation': run_transform}, substrates={'transformation': 'cosmos-v1'})
        c = X.capability('transformation', ['sort', ['input']], 'cosmos', [[2, 1]], run_transform, substrate='cosmos-v1')
        old = X.capability('transformation', ['reverse', ['input']], 'cosmos', [[2, 1]], run_transform, substrate='cosmos-v0')
        self.assertIn('substrate', reg.admit(old, 'genesis')[1])
        self.assertTrue(reg.admit(c, 'genesis')[0]); self.assertEqual(reg.stale(), [])
        reg.substrates['transformation'] = 'cosmos-v2'  # receiver upgrades its executor
        self.assertEqual(reg.stale(), [c['capability_id']])
        self.assertEqual(reg.revalidate('genesis'), [])  # behaviour still reproduces on the new executor
        self.assertEqual(reg.stale(), [])
        reg.executors['transformation'] = lambda impl, x: 'changed'; reg.substrates['transformation'] = 'cosmos-v3'
        self.assertEqual(reg.revalidate('genesis'), [c['capability_id']])  # behaviour broke: rolled back

    def test_withdrawal_and_resource_limit(self):
        a = X.capability('transformation', ['sort', ['input']], 'cosmos', [[3, 1]], run_transform)
        b = X.capability('transformation', ['reverse', ['sort', ['input']]], 'cosmos', [[3, 1]], run_transform, dependencies=[a['capability_id']])
        self.reg.admit(a, 'genesis'); self.reg.admit(b, 'genesis')
        self.assertEqual(len(self.reg.withdraw(a['capability_id'], 'producer found a defect')), 2)
        self.assertIn('withdrawn', self.reg.log[-1]['reason'])
        slow = X.Registry({'transformation': lambda impl, x: __import__('time').sleep(0.05) or x}, max_probe_seconds=0.01)
        c = X.capability('transformation', ['input'], 'cosmos', [[1]], lambda impl, x: x)
        self.assertIn('resource limit', slow.admit(c, 'genesis')[1])

    def test_open_kind_needs_receiver_executor(self):
        g = X.capability('generator', {'template': ['map', '?f', ['input']]}, 'cosmos', [], lambda i, p: p)
        self.assertIn('no executor', self.reg.admit(g, 'genesis')[1])

    def test_readmission_cycle_refused(self):  # Astra's loophole: admit A; admit B -> A; re-admit A -> B
        a = X.capability('transformation', ['sort', ['input']], 'cosmos', [[2, 1]], run_transform)
        b = X.capability('transformation', ['reverse', ['input']], 'cosmos', [[2, 1]], run_transform, dependencies=[a['capability_id']])
        self.assertTrue(self.reg.admit(a, 'genesis')[0]); self.assertTrue(self.reg.admit(b, 'genesis')[0])
        a2 = dict(a); a2['dependencies'] = [b['capability_id']]
        self.assertEqual(self.reg.admit(a2, 'genesis'), (False, 'dependency cycle'))
        self.assertEqual(self.reg.admitted[a['capability_id']]['dependencies'], [])

    def test_contract_size_and_receiver_validation(self):
        big = X.capability('transformation', ['sort', ['input']], 'cosmos', [[1]], run_transform)
        big['limitations'] = ['x' * (X.MAX_CONTRACT_BYTES + 1)]
        self.assertIn('too large', self.reg.admit(big, 'genesis')[1])
        sorts = lambda cap: (all(run_transform(cap['implementation'], v) == sorted(v) for v in ([3, 1, 2], [5, 4])), 'receiver probes')
        reg = X.Registry({'transformation': run_transform}, validators={'transformation': sorts})
        rev = X.capability('transformation', ['reverse', ['input']], 'cosmos', [[1, 2, 1]], run_transform)  # palindrome probe only
        self.assertIn('receiver validation failed', reg.admit(rev, 'genesis')[1])
        ok = X.capability('transformation', ['sort', ['input']], 'cosmos', [[1]], run_transform)
        self.assertTrue(reg.admit(ok, 'genesis')[0])
        self.assertEqual(reg.admitted[ok['capability_id']]['validation_evidence'][-1]['scope'], 'producer probes + receiver tests')

    def test_sandbox_kills_at_deadline(self):
        reg = X.Registry({'transformation': slow}, max_probe_seconds=1.0, sandbox=True)
        c = X.capability('transformation', ['input'], 'cosmos', [[1]], lambda impl, x: x)
        import time; t0 = time.perf_counter()
        self.assertIn('killed', reg.admit(c, 'genesis')[1]); self.assertLess(time.perf_counter() - t0, 2.9)


if __name__ == '__main__':
    unittest.main()
