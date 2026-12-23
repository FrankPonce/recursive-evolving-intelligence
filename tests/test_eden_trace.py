"""EDEN-0 decision trace gate: recording on vs off gives the same action sequence, learned programs and charged work;
the trace links decisions to outcomes; evaluator-side checks are never traced; the viewer renders from recorded fields."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'EDEN-0'))

from rei import solver  # noqa: E402,F401
from rei import eden_trace  # noqa: E402


class TestEdenTrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import demo, trace_demo
        kw = dict(family=1, layout=1, transfer=2, budget=16)
        cls.off = trace_demo.fingerprint(demo.run(**kw))
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name) / 'trace.jsonl'
        with eden_trace.tracing('DETAILED', str(cls.path)) as evs:
            cls.on = trace_demo.fingerprint(demo.run(**kw))
            cls.events = list(evs)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_tracing_changes_nothing(self):
        self.assertEqual(self.off, self.on)

    def test_decisions_linked_to_outcomes(self):
        kinds = {e['kind'] for e in self.events}
        self.assertTrue({'CANDIDATE_SELECTED', 'KNOWLEDGE_ACQUIRED', 'HYPOTHESIS_CREATED'} <= kinds, kinds)
        ids = {e['event']: e for e in self.events}
        steps = [e for e in self.events if e['kind'] == 'KNOWLEDGE_ACQUIRED']
        linked = [e for e in steps if any(ids.get(d, {}).get('kind') == 'CANDIDATE_SELECTED' for d in e['deps'])]
        self.assertGreater(len(linked), 0)
        for e in self.events:
            if e['kind'] == 'CANDIDATE_SELECTED':
                self.assertIn(e['outputs']['reason'], ('score', 'navigation', 'none'))
                self.assertEqual(len(e['inputs']['candidates']), 4)

    def test_no_evaluator_material(self):
        text = self.path.read_text(encoding='utf-8')
        for word in ('identification', 'target', 'walls', 'switch', 'family_seed', 'layout_seed'):
            self.assertNotIn(word, text)

    def test_viewer_sentences_from_fields(self):
        import trace_viewer
        s = trace_viewer.steps(self.events)
        self.assertEqual(len(s), sum(e['kind'] == 'KNOWLEDGE_ACQUIRED' for e in self.events))
        text = json.dumps(s)
        self.assertNotIn('%', text)                      # never a confidence percentage
        out = Path(self.tmp.name) / 'v.html'
        trace_viewer.write(self.path, out)
        self.assertIn('What did she expect?', out.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
