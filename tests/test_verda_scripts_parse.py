"""Every Verda script parses (`bash -n`). An apostrophe inside ${VAR:?...} in double quotes stopped two launches
(STEPPING-STONES, LESSONS-3 dca7b73). Skipped when bash is not available."""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASH = shutil.which('bash')


@unittest.skipIf(BASH is None, 'bash not available')
class Parse(unittest.TestCase):
    def test_all_verda_scripts_parse(self):
        bad = []
        for f in sorted([*ROOT.glob('experiments/*/verda_*.sh'), *ROOT.glob('tools/verda_*.sh')]):
            r = subprocess.run([BASH, '-n', str(f)], capture_output=True, text=True)
            if r.returncode != 0:
                bad.append(f'{f.relative_to(ROOT)}: {r.stderr.strip()[:200]}')
        self.assertEqual(bad, [], '\n'.join(bad))


if __name__ == '__main__':
    unittest.main()
