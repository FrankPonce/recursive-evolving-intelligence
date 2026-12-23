import shutil
import tempfile
import unittest
from pathlib import Path

from exnihilo.genesis import Genesis
from exnihilo.lineage import Lineage, LineageError, Mind, full_hash


class LineageTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()); self.g0 = Genesis()

    def tearDown(self): shutil.rmtree(self.dir)

    def test_birth_keeps_genesis_hash_and_is_write_once(self):
        h0 = self.g0.state_hash(); lin = Lineage.birth(self.dir / 'rei', self.g0)
        self.assertEqual(self.g0.state_hash(), h0); self.assertNotIn('rei', self.g0.state)          # the source is not touched
        self.assertEqual(lin.current().state_hash(), h0)                                              # Genesis hash ignores state['rei']
        with self.assertRaises(LineageError): Lineage.birth(self.dir / 'rei', self.g0)
        self.assertEqual(len(lin.checkpoints()), 1); self.assertEqual(lin.history()[0]['event'], 'birth')

    def test_judging_material_is_refused(self):
        lin = Lineage.birth(self.dir / 'rei', self.g0); m = Mind(lin.current())
        for p in ('judging', 'sealed', 'hidden'):
            with self.assertRaises(LineageError): m.experience(p, 'x', [[1, 2]])
            with self.assertRaises(LineageError): m.add_entry('e', 'basis', {}, 'acquired', p, 'x')
        with self.assertRaises(LineageError): m.add_entry('e', 'basis', {}, 'invented-by-magic', 'development', 'x')

    def test_commit_checkpoint_and_tamper_detection(self):
        lin = Lineage.birth(self.dir / 'rei', self.g0); parent = lin.head_name(); g = lin.current(); m = Mind(g)
        m.experience('development', 'eh2:poly', [[1, 2, 3]]); m.add_entry('acq1', 'basis', {'programs': ['1', 'i']}, 'acquired', 'development', 'stream 0')
        name = lin.commit(g, 'experience', parent=parent); self.assertEqual(lin.head_name(), name)
        self.assertIn('acq1', Mind(lin.current()).r['vocabulary']); self.assertNotIn('acq1', Mind(lin.load(parent)).r['vocabulary'])
        with self.assertRaises(LineageError): lin.commit(lin.load(parent), 'stale', parent=parent)   # HEAD moved
        p = lin.cp / name; p.write_text(p.read_text().replace('stream 0', 'stream 9'))
        with self.assertRaises(LineageError): lin.load(name)

    def test_fork_is_independent_and_consolidation_states_provenance(self):
        lin = Lineage.birth(self.dir / 'rei', self.g0); f = lin.fork(); fm = Mind(f)
        fm.add_entry('acqX', 'basis', {'programs': ['i']}, 'acquired', 'development', 'experiment E')
        self.assertNotIn('acqX', Mind(lin.current()).r['vocabulary'])
        lin.consolidate(f, ['acqX'], 'transferred', 'development', 'validated in experiment E')
        e = Mind(lin.current()).r['vocabulary']['acqX']; self.assertEqual(e['provenance'], 'transferred'); self.assertIn('fork_of', e['origin'])

    def test_migration_keeps_old_checkpoint(self):
        lin = Lineage.birth(self.dir / 'rei', self.g0); first = lin.head_name()
        def up(s): s['rei']['architecture'].append({'mechanism': 'robust-acquisition', 'version': '1'}); return s
        lin.migrate(up, 2, 'teach robust acquisition'); self.assertEqual(len(lin.checkpoints()), 2)
        self.assertEqual(Mind(lin.current()).r['migrations'][0]['from_checkpoint'], first); lin.load(first)

    def test_nothing_is_dropped_and_the_store_verifies(self):
        lin = Lineage.birth(self.dir / 'rei', self.g0); parent = lin.head_name(); g = lin.current(); m = Mind(g)
        for i in range(12): m.experience('development', f't{i}', [[i, i + 1]], outcome={'visible_fit': i % 2 == 0}, cap=5)
        self.assertEqual(len(m.r['experiences']['observations']), 5); self.assertEqual(m.r['experiences']['overflow'], 7)
        name = lin.commit(g, 'session', parent=parent); self.assertTrue(lin.verify_episodes(name))
        lines = (self.dir / 'rei' / 'episodes.jsonl').read_text().splitlines(); self.assertEqual(len(lines), 12)   # all twelve kept
        g2 = lin.current(); Mind(g2).experience('development', 'later', [[99]]); lin.commit(g2, 'session', parent=name)
        self.assertTrue(lin.verify_episodes()); self.assertTrue(lin.verify_episodes(name))
        p = self.dir / 'rei' / 'episodes.jsonl'; p.write_text(p.read_text().replace('"t3"', '"t4"'))           # tampering is caught
        self.assertFalse(lin.verify_episodes())

    def test_interrupted_commit_is_recovered_and_history_still_verifies(self):
        lin = Lineage.birth(self.dir / 'rei', self.g0); g = lin.current(); Mind(g).experience('development', 'a', [[1]])
        first = lin.commit(g, 'session', parent=lin.head_name())
        with open(self.dir / 'rei' / 'episodes.jsonl', 'a') as f: f.write('{"seq": 1, "source": "lost"}\n')   # written, never committed
        g2 = lin.current(); Mind(g2).experience('development', 'b', [[2]]); lin.commit(g2, 'session', parent=first)
        self.assertTrue(lin.verify_episodes()); self.assertTrue(lin.verify_episodes(first))
        moved = list((self.dir / 'rei').glob('episodes.uncommitted-*.jsonl')); self.assertEqual(len(moved), 1)
        self.assertIn('lost', moved[0].read_text())

    def test_selfknowledge_is_per_entry_version(self):
        lin = Lineage.birth(self.dir / 'rei', self.g0); g = lin.current(); m = Mind(g); rec = m.record()
        rec.update(['acq1', 'conv'], 'acq1'); m.save_record(rec); self.assertEqual(m.record().estimate('acq2'), 0.5)
        self.assertGreater(m.record().estimate('acq1'), 0.5)


if __name__ == '__main__':
    unittest.main()
