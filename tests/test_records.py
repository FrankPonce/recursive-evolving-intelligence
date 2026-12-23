"""The records are complete: every experiment with a RESULT has a ledger row, and learned models match their hashes."""
import hashlib
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEARNED = ('model', 'policy', 'target', 'store')      # name parts of learned files under rei/


def folders_with_result(experiments):
    return sorted(d.name for d in experiments.iterdir()
                  if d.is_dir() and any('RESULT' in f.name for f in d.glob('*.md')))


def missing_rows(names, ledger):
    """Names whose folder no table row links to; `CTX-1` is not satisfied by a row for `CTX-1b-context`."""
    rows = '\n'.join(x for x in ledger.splitlines() if x.startswith('|'))
    return [n for n in names if not re.search(r'experiments/' + re.escape(n) + r'(?![\w-])', rows)]


class Ledger(unittest.TestCase):
    def test_every_result_has_a_row(self):
        names = folders_with_result(ROOT / 'experiments')
        self.assertGreater(len(names), 50)
        ledger = (ROOT / 'docs' / 'results-ledger.md').read_text(encoding='utf-8')
        self.assertEqual(missing_rows(names, ledger), [], 'add a row to docs/results-ledger.md that links the folder')

    def test_a_missing_row_is_found(self):
        ledger = 'see experiments/B\n| x | [r](../experiments/A-1b/RESULT.md) |\n| y | `experiments/C` |'
        self.assertEqual(missing_rows(['A-1', 'A-1b', 'B', 'C'], ledger), ['A-1', 'B'])


class Models(unittest.TestCase):
    def test_hashes(self):
        listed = json.loads((ROOT / 'data' / 'MODELS.json').read_text(encoding='utf-8'))['models']
        found = {p.relative_to(ROOT).as_posix() for p in (ROOT / 'rei').rglob('*.json')
                 if any(k in p.stem for k in LEARNED)}
        self.assertEqual(set(listed), found, 'list every learned model in data/MODELS.json')
        for name, entry in listed.items():
            with self.subTest(name):
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), entry['sha256'])


if __name__ == '__main__':
    unittest.main()
