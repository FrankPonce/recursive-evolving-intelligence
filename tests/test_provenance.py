"""Provenance and integrity: verbatim imports must match the original record (PROVENANCE.json); engine files must match
either the original record or their current hash in ENGINE-INTEGRITY.json (a recorded change). See
docs/engine-changes.md."""
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location('provenance_tool', REPO / 'tools' / 'provenance.py')
prov = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(prov)


def _sha(b): return hashlib.sha256(b).hexdigest()


class Provenance(unittest.TestCase):
    def test_repository_records_agree(self):
        r = subprocess.run([sys.executable, str(REPO / 'tools' / 'provenance.py'), 'check'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_original_record_keeps_import_hashes(self):
        # the original record is never rewritten: every engine entry still names the imported source commit
        rec = json.loads((REPO / 'PROVENANCE.json').read_text(encoding='utf-8'))
        integ = json.loads((REPO / 'ENGINE-INTEGRITY.json').read_text(encoding='utf-8'))['files']
        for k, e in integ.items():
            if e['original_sha256'] is not None:
                self.assertEqual(rec[k]['sha256'], e['original_sha256'], k)
                self.assertNotEqual(e['original_sha256'], e['current_sha256'], k)


class Checker(unittest.TestCase):
    """The checker on a miniature repository."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        files = {'engine/exnihilo/k.py': b'orig engine\n', 'docs/imported/exnihilo/root/X.md': b'orig doc\n'}
        rec = {}
        for rel, b in files.items():
            p = self.root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
            rec[rel] = dict(prov.rule(rel), sha256=_sha(b))
        (self.root / 'PROVENANCE.json').write_text(json.dumps(rec), encoding='utf-8')

    def tearDown(self): self.tmp.cleanup()

    def _write_integrity(self):
        (self.root / 'ENGINE-INTEGRITY.json').write_text(json.dumps(prov.engine_record(self.root)), encoding='utf-8')

    def test_clean(self):
        self.assertFalse(any(prov.check(self.root).values()))

    def test_unrecorded_engine_change_fails(self):
        (self.root / 'engine/exnihilo/k.py').write_bytes(b'changed\n')
        self.assertEqual(prov.check(self.root)['engine_unrecorded'], ['engine/exnihilo/k.py'])

    def test_recorded_engine_change_passes_and_keeps_original(self):
        (self.root / 'engine/exnihilo/k.py').write_bytes(b'changed\n'); self._write_integrity()
        self.assertFalse(any(prov.check(self.root).values()))
        e = json.loads((self.root / 'ENGINE-INTEGRITY.json').read_text(encoding='utf-8'))['files']['engine/exnihilo/k.py']
        self.assertEqual(e['original_sha256'], _sha(b'orig engine\n'))

    def test_change_after_record_fails(self):
        (self.root / 'engine/exnihilo/k.py').write_bytes(b'changed\n'); self._write_integrity()
        (self.root / 'engine/exnihilo/k.py').write_bytes(b'changed again\n')
        self.assertEqual(prov.check(self.root)['engine_unrecorded'], ['engine/exnihilo/k.py'])

    def test_added_engine_file_needs_record(self):
        (self.root / 'engine/exnihilo/new.py').write_bytes(b'new\n')
        self.assertEqual(prov.check(self.root)['engine_unrecorded'], ['engine/exnihilo/new.py'])
        self._write_integrity(); self.assertFalse(any(prov.check(self.root).values()))

    def test_verbatim_change_fails_even_with_engine_record(self):
        (self.root / 'docs/imported/exnihilo/root/X.md').write_bytes(b'edited\n'); self._write_integrity()
        self.assertEqual(prov.check(self.root)['verbatim_changed'], ['docs/imported/exnihilo/root/X.md'])
        self.assertNotIn('docs/imported/exnihilo/root/X.md',
                         json.loads((self.root / 'ENGINE-INTEGRITY.json').read_text(encoding='utf-8'))['files'])

    def test_stale_record_fails(self):
        (self.root / 'engine/exnihilo/k.py').write_bytes(b'changed\n'); self._write_integrity()
        (self.root / 'engine/exnihilo/k.py').write_bytes(b'orig engine\n')   # reverted, record not updated
        self.assertEqual(prov.check(self.root)['integrity_stale'], ['engine/exnihilo/k.py'])


if __name__ == '__main__':
    unittest.main()
