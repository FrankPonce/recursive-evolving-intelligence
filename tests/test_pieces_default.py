"""The lesson procedure's default (COMPONENT-2): rei.lessons.learn_step runs the piece-first stage unless switched off.
Whole toy lessons (small work budgets, real solves): learn_step with the default gives COMPONENT-1's SEEDED+H+PIECES lesson,
and with the stage off (REI_LESSON_PIECES=0's value, or the legacy switch's) its SEEDED+H lesson, field for field."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'experiments' / 'COMPONENT-1'))
import comp1 as C1  # noqa: E402
import lessons3 as L3  # noqa: E402
import killtest as KT  # noqa: E402

from rei import defaults, lessons as LS  # noqa: E402

TOYS = str(ROOT / 'experiments' / 'LESSONS-3' / 'toys')
SECS, RELEARN = 2.0, 1.0


def lesson(arm, cid='T4'):
    return C1.chain((TOYS, cid, arm, SECS, RELEARN))


def through_learn_step(cid='T4', learn=None):
    """The same lesson with every step learned by learn_step, which gets the step's own pieces and no explicit choice."""
    real, busy = LS.learn_staged, [False]

    def shim(rei, S, vis, hid, g1, g2, secs, relearn, pieces=None, level3=False):
        if busy[0]:
            return real(rei, S, vis, hid, g1, g2, secs, relearn, pieces=pieces, level3=level3)
        busy[0] = True
        try:
            if learn is not None:                                    # killtest.learn itself, which records no stage
                p, rec, spent, cases = learn(rei, S, vis, hid, g1, g2, secs, relearn)
                return p, {'via': None, **rec}, spent, cases
            return LS.learn_step(rei, S, vis, hid, g1, g2, secs, relearn, own=pieces or ())
        finally:
            busy[0] = False
    LS.learn_staged = shim
    try:
        return lesson('SEEDED+H+PIECES', cid)
    finally:
        LS.learn_staged = real


def plain(row, stages=True):
    """A row without its arm's name; stages=False also drops what killtest.learn does not record."""
    out = {k: v for k, v in row.items() if k != 'arm'}
    if not stages:
        out['steps'] = [{k: v for k, v in s.items() if k not in ('via', 'via_first', 'pre', 'pre_found', 'pre_level')} for s in out['steps']]
    return out


class Lessons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.budget = (L3.SECS, L3.RELEARN); L3.SECS, L3.RELEARN = SECS, RELEARN
        cls.h, cls.pieces = lesson('SEEDED+H'), lesson('SEEDED+H+PIECES')

    @classmethod
    def tearDownClass(cls):
        L3.SECS, L3.RELEARN = cls.budget

    def setUp(self):
        self.saved = (LS.PIECES[0], defaults.LEGACY)
        LS.PIECES[0], defaults.LEGACY = None, False

    def tearDown(self):
        LS.PIECES[0], defaults.LEGACY = self.saved

    def test_the_two_procedures_differ_here(self):
        for r in (self.h, self.pieces):
            self.assertNotIn('error', r, r.get('error')); self.assertTrue(r['steps'])
        self.assertEqual(self.h.get('pre_pieces', 0), 0); self.assertGreater(self.pieces['pre_pieces'], 0)
        self.assertNotEqual(plain(self.h), plain(self.pieces))

    def test_default_is_the_measured_procedure(self):
        self.assertEqual(plain(through_learn_step()), plain(self.pieces))

    def test_off_is_seeded_h(self):
        LS.PIECES[0] = False
        self.assertEqual(plain(through_learn_step()), plain(self.h))

    def test_legacy_is_seeded_h(self):
        """A process started with REI_LEGACY_DEFAULTS=1: the same lesson as SEEDED+H there (the switch also changes the
        ordinary solver, so both sides run under it)."""
        code = ('import json, sys; sys.path[:0] = [".", "tests"]; import test_pieces_default as T; from rei import defaults\n'
                'T.L3.SECS, T.L3.RELEARN = T.SECS, T.RELEARN\n'
                'a, b = T.through_learn_step(), T.lesson("SEEDED+H")\n'
                'print(json.dumps([defaults.LEGACY, T.plain(a) == T.plain(b), "error" in b, len(b["steps"]), a.get("pre_pieces", 0)]))')
        env = {**{k: v for k, v in os.environ.items() if k != 'REI_LESSON_PIECES'}, 'REI_LEGACY_DEFAULTS': '1'}
        r = subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertEqual(json.loads(r.stdout.splitlines()[-1]), [True, True, False, len(self.h['steps']), 0])

    def test_off_is_killtest_learn(self):
        self.assertEqual(plain(through_learn_step(learn=KT.learn), stages=False), plain(self.h, stages=False))


class Switch(unittest.TestCase):
    def probe(self, **env):
        e = {k: v for k, v in os.environ.items() if k not in ('REI_LESSON_PIECES', 'REI_LEGACY_DEFAULTS')}
        code = ('from rei import solver, lessons as L; '
                'print(L.pieces_on(), L.pieces_on(True), L.pieces_on(False), L.KEPT_NAME_FIX[0], L.CASE_SELECTION[0])')
        return subprocess.run([sys.executable, '-c', code], cwd=ROOT, env={**e, **env}, capture_output=True, text=True)

    def test_environment(self):
        for env, on in (({}, True), ({'REI_LESSON_PIECES': '0'}, False), ({'REI_LESSON_PIECES': '1'}, True),
                        ({'REI_LEGACY_DEFAULTS': '1'}, False),
                        ({'REI_LEGACY_DEFAULTS': '1', 'REI_LESSON_PIECES': '1'}, True)):       # asked for explicitly
            r = self.probe(**env)
            self.assertEqual(r.stdout.strip(), f'{on} True False False False', (env, r.stderr))
        self.assertNotEqual(self.probe(REI_LESSON_PIECES='yes').returncode, 0)

    def test_choice_reaches_the_stage(self):
        """own pieces go to the stage only when it is on; an explicit choice wins over the switch."""
        saved, old, leg = LS.PIECES[0], LS.learn_staged, defaults.LEGACY
        seen = []
        LS.learn_staged = lambda *a, **k: seen.append(k['pieces']) or ('p', {}, 0.0, [])
        args = (None, None, [], [], [], [], 10.0, 5.0)
        try:
            defaults.LEGACY = False
            for switch, choice in ((None, None), (None, False), (False, None), (False, True), (True, None)):
                LS.PIECES[0] = switch; LS.learn_step(*args, own=['f1'], pieces=choice)
            LS.PIECES[0] = None; LS.learn_step(*args)                                 # no own piece: nothing to require
        finally:
            LS.PIECES[0], LS.learn_staged, defaults.LEGACY = saved, old, leg
        self.assertEqual(seen, [{'f1'}, None, None, {'f1'}, {'f1'}, None])


if __name__ == '__main__':
    unittest.main()
