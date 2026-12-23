import tempfile
import unittest
from pathlib import Path


class LifeTest(unittest.TestCase):
    def test_rei_persists_across_processes(self):
        from rei.life import start
        from rei.solver import Rei, language
        from exnihilo.lineage import Lineage
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'rei'
            first = start(path)
            rei = Rei(memory=False, persistent=True, lineage=path, components=('deduce', 'bidir'))
            xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8]]
            task = {'cases': [{'input': x, 'output': sorted(x, reverse=True)} for x in xs]}
            with language():
                r = rei.solve(task, 5.0)
                rei.observe('test', r['program'] is not None, r['via'])
                rei.learn(task, r['program'], r['via'])
                rei.consolidate()
            head = rei.commit('test', {'note': 'unit test'})
            self.assertNotEqual(head, first)
            again = Rei(memory=False, persistent=True, lineage=path)   # a new instance = a later life session
            self.assertEqual(again.library, rei.library)
            self.assertEqual(again.solutions, rei.solutions)
            self.assertEqual(again.g.state['rei']['identity'], Lineage(str(path)).load(first).state['rei']['identity'])
            self.assertTrue(Lineage(str(path)).verify_episodes())


if __name__ == '__main__':
    unittest.main()
