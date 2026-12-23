"""What produced a run (rei/runinfo.py, audit D7): commit and dirty flag from git, from an archive and from the environment;
the native build's source hash; and a real (two-task) bench_mode run whose config.json carries all of it."""
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rei import runinfo  # noqa: E402

NATIVE = runinfo.native()
CLEAN = {k: v for k, v in os.environ.items() if not k.startswith(('REI_', 'EXN_'))}


class RunInfoTest(unittest.TestCase):
    @unittest.skipUnless(NATIVE['available'], f'no native build: {NATIVE.get("error")}')
    def test_native_build_is_from_these_sources(self):
        self.assertEqual(NATIVE['built_from'], NATIVE['tree_sources'],
                         'the installed native build is stale: rebuild it (native/harness/build_win.sh or build_linux.sh)')

    @unittest.skipUnless((ROOT / '.git').exists(), 'not a git checkout')
    def test_commit_from_git_and_from_an_archive(self):
        head = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        c = runinfo.code()
        self.assertEqual((c['commit'], c['source']), (head, 'git')); self.assertIsInstance(c['dirty'], bool)
        with tempfile.TemporaryDirectory() as d:
            tar = Path(d) / 'a.tar'
            subprocess.run(['git', '-C', str(ROOT), 'archive', '-o', str(tar), 'HEAD', '.git_archival.txt', 'rei/runinfo.py', 'rei/__init__.py'], check=True)
            with tarfile.open(tar) as f: f.extractall(Path(d) / 't', filter='data')
            code = 'import sys, json; sys.path.insert(0, sys.argv[1]); from rei import runinfo; print(json.dumps(runinfo.code()))'
            run = lambda env: json.loads(subprocess.run([sys.executable, '-I', '-c', code, str(Path(d) / 't')], env=dict(CLEAN, **env),
                                                        capture_output=True, text=True, check=True).stdout)
            self.assertEqual(run({'EXN_SOURCE_COMMIT': 'other'}), {'commit': head, 'dirty': None, 'source': 'git archive'})   # the archive's own
            (Path(d) / 't' / '.git_archival.txt').unlink()
            self.assertEqual(run({'EXN_SOURCE_COMMIT': 'abc'}), {'commit': 'abc', 'dirty': None, 'source': 'environment'})
            self.assertEqual(run({}), {'commit': None, 'dirty': None, 'source': 'unknown'})

    def test_bench_config_records_the_run(self):
        backend = 'native3' if NATIVE['available'] else 'python'
        with tempfile.TemporaryDirectory() as d:
            xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0]]
            with open(Path(d) / 't.jsonl', 'w') as f:
                for i, g in enumerate((max, len)):
                    f.write(json.dumps({'id': str(i), 'cases': [{'input': x, 'output': g(x)} for x in xs], 'hidden': []}) + '\n')
            p = subprocess.run([sys.executable, '-I', str(ROOT / 'experiments/EXT-3/bench_mode.py'), str(Path(d) / 'o'), '--tasks', str(Path(d) / 't.jsonl'),
                                '--arms', 'NEW+ALL+M2r+W2', '--budget', 'work:0.3', '--workers', '1', '--backend', backend, '--no-compile'],
                               env=CLEAN, capture_output=True, text=True, timeout=300)
            self.assertEqual(p.returncode, 0, p.stdout[-1500:] + p.stderr[-1500:])
            c = json.loads((Path(d) / 'o' / 'config.json').read_text(encoding='utf-8'))
        self.assertEqual(c['run']['code'], json.loads(json.dumps(runinfo.code())))
        self.assertEqual(c['applied']['backend'], [backend])
        self.assertEqual(c['run']['native']['tree_sources'], NATIVE['tree_sources'])
        for f in ('rei/verifier_model_v1.json', 'rei/neuro_c2_model.json', 'rei/meta1_mh2_policy_v2.json', 'rei/knowledge/teach_store_v1.json'):
            self.assertRegex(c['run']['models'][f], '^[0-9a-f]{64}$')
        self.assertIsInstance(c['applied']['workers'][0]['fallbacks'], dict)
        if NATIVE['available']:
            self.assertEqual(c['applied']['workers'][0]['native_built_from'], NATIVE['built_from'])


if __name__ == '__main__':
    unittest.main()
