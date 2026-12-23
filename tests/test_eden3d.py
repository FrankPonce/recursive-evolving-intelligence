"""EDEN-3D: generic perception, the visual learner, vision state in checkpoints, image-only marks (py -3.12 -m unittest)."""
import ast
import json
import math
import os
import sys
import threading
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def frame(draw, w=64, h=64):
    img = np.full((h, w, 3), 200, np.uint8); draw(img)
    return {'kind': 'image', 'rgb': img.tobytes(), 'width': w, 'height': h, 'timestamp': 1, 'source': 'test', 'id': 1,
            'hfov_deg': 90.0}


class TestGeneric(unittest.TestCase):
    def test_vision_is_environment_independent(self):
        for f in ('perception.py', 'vision.py'):
            tree = ast.parse((ROOT / 'rei' / f).read_text(encoding='utf-8'))
            mods = {n.module or '' for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
                {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            self.assertFalse(any(m.startswith(('eden', 'exnihilo')) for m in mods), f)

    def test_state_dir_outside_lineages(self):
        src = (ROOT / 'tools' / 'eden_ui.py').read_text(encoding='utf-8')
        self.assertIn("default=str(ROOT / 'state' / 'eden1')", src)
        self.assertNotIn("'lineages' / 'eden1'", src)
        self.assertIn('/state/', (ROOT / '.gitignore').read_text(encoding='utf-8'))

    def test_project(self):
        from rei.perception import project
        fr = frame(lambda i: None)
        self.assertEqual(project(fr, {'at': [1000, 0, 0], 'radius': 100, 'height': 200}), [28.8, 28.8, 35.2, 35.2])
        self.assertIsNone(project(fr, {'at': [-1000, 0, 0], 'radius': 100, 'height': 200}))

    def test_learner_separates_two_marks_from_outcomes(self):
        from rei.vision import VisualLearner, encode
        def band(i): i[30:34, 20:44] = (150, 20, 20)                       # horizontal band
        def slash(i):
            for k in range(24): i[20 + k // 2:24 + k // 2, 20 + k] = (150, 20, 20)   # diagonal band
        box = [16, 8, 48, 56]
        v = VisualLearner()
        for _ in range(2):
            v.learn(encode(frame(band), box), 1); v.learn(encode(frame(slash), box), 0)
        self.assertGreater(v.predict(encode(frame(band), box)), 0.8)
        self.assertLess(v.predict(encode(frame(slash), box)), 0.2)
        self.assertLess(v.novelty(encode(frame(band), box)), 0.2)

    def test_mind_vision_state_roundtrip_and_forks_do_not_share(self):
        from rei import inhabit
        from rei.vision import encode
        m = inhabit.Mind(); m.vision.learn(encode(frame(lambda i: None), [8, 8, 56, 56]), 1)
        s = m.to_state()
        a, b = inhabit.Mind.from_state(s), inhabit.Mind.from_state(s)
        a.vision.learn(encode(frame(lambda i: None), [8, 8, 56, 56]), 0)
        self.assertEqual((len(a.vision.memories), len(b.vision.memories), len(m.vision.memories)), (2, 1, 1))
        self.assertEqual(json.dumps(inhabit.Mind.from_state(json.loads(json.dumps(s))).to_state()['vision']), json.dumps(s['vision']))


class TestLesson(unittest.TestCase):
    def test_marks_only_in_images_and_ring_chimes(self):
        from eden.planet.adapter import PlanetEnv
        env = PlanetEnv(seed=1); ids = env.lesson('left')
        o = env.observe(); js = json.dumps(o)
        self.assertNotIn('paint', js); self.assertNotIn('ring', js); self.assertNotIn('chime', js)
        stones = [s for s in o['seen'] if s['shape'] == 'menhir']
        self.assertEqual(len(stones), 2)
        self.assertEqual({json.dumps({k: v for k, v in s.items() if k not in ('id', 'at')}, sort_keys=True) for s in stones}.__len__(), 1)
        snap = {b['id']: b.get('paint') for b in env.world.snapshot()['bodies']}
        self.assertEqual((snap[ids[0]], snap[ids[1]]), ('ring', 'slash'))
        left = min(stones, key=lambda s: s['at'][1]); heard = []
        for _ in range(60):
            t = next((s for s in o['seen'] if s['id'] == left['id']), None)
            if t is None:
                break
            b = math.atan2(t['at'][1], t['at'][0])
            o = env.act('turn', steps=-round(b / (2 * math.pi / 256))) if abs(b) > 0.12 else env.act('move', fwd=600)
            heard += [h for h in o['heard'] if h['loud'] >= 4]
            if o['touch']:
                break
        self.assertTrue(any(h['pitch'] == 14 for h in heard))


class TestEyeLive(unittest.TestCase):
    def test_frame_at_requested_tick_without_spectators(self):
        from eden.planet.eye import Eye, find_godot
        from eden.planet.adapter import PlanetEnv
        from eden.planet.serve import WorldServer
        if find_godot() is None or os.environ.get('REI_EYE_TESTS') != '1':
            self.skipTest('live eye test: needs Godot 4.7.2 and REI_EYE_TESTS=1 (never on the owner\'s laptop)')
        env = PlanetEnv(seed=1); lock = threading.RLock()
        srv = WorldServer(lambda: env, lock, lambda: {}, 8797).start(); eye = Eye(srv, size=(64, 64)).start()
        try:
            env.lesson('left'); o = env.observe()
            f = eye.capture(o['tick'], timeout=90)
            self.assertIsNotNone(f); self.assertEqual((f['timestamp'], f['width'], len(f['rgb'])), (o['tick'], 64, 64 * 64 * 3))
            o = env.act('turn', steps=8)
            self.assertEqual(eye.capture(o['tick'], timeout=30)['timestamp'], o['tick'])
        finally:
            eye.stop(); srv.stop()


if __name__ == '__main__':
    unittest.main()


class TestEyeDeliveryV2(unittest.TestCase):
    """The v2 frame protocol with a fake renderer thread (no Godot): long-poll handout with the snapshot, stage times,
    per-frame log, and restart of a silent renderer."""

    def _server(self, port):
        from eden.planet.adapter import PlanetEnv
        from eden.planet.serve import WorldServer
        env = PlanetEnv(seed=1); lock = threading.RLock()
        return env, WorldServer(lambda: env, lock, lambda: {}, port).start()

    def test_handout_frame_log_and_restart(self):
        import tempfile
        import urllib.request
        from eden.planet.eye import Eye
        env, srv = self._server(8798)
        stop = threading.Event(); answered = []

        def fake_renderer():
            last = 0
            while not stop.is_set():
                r = json.loads(urllib.request.urlopen(f'{srv.url}/api/eye/next?after={last}&wait=0.2').read())
                if not r:
                    continue
                snap = r['snapshot']; answered.append((r['id'], snap['tick'], len(snap['bodies'])))
                data = bytes(r['w'] * r['h'] * 3)
                q = f"id={r['id']}&tick={snap['tick']}&w={r['w']}&h={r['h']}&g_recv=10&g_applied=14&g_rendered=20&g_posted=21"
                urllib.request.urlopen(urllib.request.Request(f'{srv.url}/api/eye/frame?{q}', data=data, method='POST')).read()
                last = r['id']
        log = Path(tempfile.mkdtemp()) / 'frames.jsonl'
        eye = Eye(srv, size=(8, 6), frame_log=str(log))
        starts = []
        eye.start = lambda: starts.append(1) or eye; eye.stop = lambda: None      # no Godot: count restarts only
        t = threading.Thread(target=fake_renderer, daemon=True); t.start()
        try:
            o = env.observe()
            f = eye.capture(o['tick'], timeout=5)
            self.assertEqual((f['timestamp'], f['width'], len(f['rgb'])), (o['tick'], 8, 8 * 6 * 3))
            self.assertLess(answered[0][2], len(env.world.state['bodies']))            # only bodies near REI
            rec = json.loads(log.read_text().splitlines()[0])
            self.assertTrue(rec['ok']); self.assertIn('ms_to_handed', rec); self.assertIn('ms_to_frame', rec)
            self.assertEqual(rec['renderer_ms'], {'g_recv': 10, 'g_applied': 14, 'g_rendered': 20, 'g_posted': 21})
            stop.set(); t.join(2)                                                      # the renderer goes silent
            self.assertIsNone(eye.capture(o['tick'], timeout=0.3))
            self.assertIsNone(eye.capture(o['tick'], timeout=0.3))
            self.assertEqual((eye.stats['timeouts'], eye.stats['restarts'], len(starts)), (2, 1, 1))
            self.assertTrue(json.loads(log.read_text().splitlines()[-1]).get('restarted'))
        finally:
            stop.set(); srv.stop()


class TestIncrementalLearner(unittest.TestCase):
    def _examples(self, n):
        from rei.vision import DIM
        r = np.random.default_rng(0); out = []
        for i in range(n):
            y = int(i % 20 == 3); z = r.normal(0, 0.3, DIM); z[0] += 2 if y else -2; out.append((z, y))
        return out

    def test_equals_refit_while_it_fits_then_stays_bounded_and_keeps_the_rare_outcome(self):
        from rei.vision import IncrementalLearner, VisualLearner
        a, b = IncrementalLearner(), VisualLearner(); ex = self._examples(300)
        for z, y in ex[:30]:
            a.learn(z, y); b.learn(z, y)
        self.assertAlmostEqual(a.predict(ex[3][0]), b.predict(ex[3][0]), places=9)
        for z, y in ex[30:]:
            a.learn(z, y)
        self.assertEqual((len(a.buffer[0]), len(a.buffer[1]), len(a.journal)), (a.CAP, 15, 300))   # all 15 rare ones kept
        self.assertGreater(a.predict(ex[3][0]), 0.5); self.assertLess(a.predict(ex[4][0]), 0.5)
        c = IncrementalLearner.from_state(json.loads(json.dumps(a.to_state())))
        z, y = ex[5]; a.learn(z, y); c.learn(z, y)
        self.assertEqual(a.predict(ex[3][0]), c.predict(ex[3][0]))                                 # the same future too


class TestLookCloser(unittest.TestCase):
    def _mind(self):
        from rei import inhabit
        m = inhabit.Mind(); m.vision.journal = [{}]; return m

    def _c(self, a, b):
        return [{'token': 'a', 'value': a}, {'token': 'b', 'value': b}]

    def test_her_estimate_decides_and_learns_from_looks(self):
        m = self._mind()
        self.assertTrue(m.look_value(self._c(0.9, 0.85))['go'])                 # close call: look
        self.assertFalse(m.look_value(self._c(0.9, 0.3))['go'])                 # clear: do not
        m.vision.journal = []; self.assertFalse(m.look_value(self._c(0.9, 0.85))['go'])      # knows nothing yet
        m.vision.journal = [{}]
        for _ in range(12):                                                     # looks that change nothing
            m.look = {'pair': ['a', 'b'], 'gap': 0.05}; m._after_look(self._c(0.9, 0.85))
        self.assertFalse(m.look_value(self._c(0.9, 0.85))['go'])                # ... are no longer worth the walk

    def test_look_walks_closer_and_keeps_both_views(self):
        sys.path.insert(0, str(ROOT / 'experiments' / 'EDEN-3D'))
        import tempfile
        from sketch_eye import SketchEye
        from visual_task2 import episode
        from eden.planet.adapter import PlanetEnv
        from rei import checkpoint, inhabit, lifecycle
        env = PlanetEnv(seed=1); m = inhabit.Mind(); m.menu = ('touch', 'look', 'scan'); m.look_policy = 'always'
        m.turn_samples = [-2 * math.pi / 256] * 3
        life = lifecycle.Life.start(checkpoint.Store(tempfile.mkdtemp()), 'canonical', env, m, every=10_000, )
        life.eye = SketchEye(env)
        try:
            with m.context():
                one = episode(life, env, ring_side='right', only='slash')
                two = episode(life, env, ring_side='right', back=1200)
        finally:
            life.close()
        self.assertEqual((one['outcome'], one['ring_token']), ('silence', None))
        look = two['decision']['look']
        self.assertTrue(look['complete']); self.assertIn(two['outcome'], ('sound', 'silence'))
        w = lambda v: v['box'][2] - v['box'][0]
        self.assertGreater(min(map(w, look['closer'])), 1.5 * max(map(w, look['first'])))
        self.assertEqual(len(m.vision.memories), 2 + 3)      # stone 1: far + near view; stone 2: first, closer, on the way

    def test_lesson3_near_look_keeps_both_stones_in_view(self):
        sys.path.insert(0, str(ROOT / 'experiments' / 'EDEN-3D'))
        import tempfile
        from sketch_eye import SketchEye
        from visual_task2 import episode
        from visual_task3 import BACK
        from eden.planet.adapter import PlanetEnv
        from rei import checkpoint, inhabit, lifecycle
        env = PlanetEnv(seed=1); m = inhabit.Mind(); m.menu = ('touch', 'look', 'scan'); m.look_policy = 'always'
        m.turn_samples = [-2 * math.pi / 256] * 3
        life = lifecycle.Life.start(checkpoint.Store(tempfile.mkdtemp()), 'canonical', env, m, every=10_000)
        life.eye = SketchEye(env)
        try:
            with m.context():                                    # the worst corner of lesson 3's start jitter
                r = episode(life, env, ring_side='left', back=BACK['near'], jitter=(300, 200, 4))
                m.look_policy = 'never'                          # starts where she used to stop 3 cm short of the stone
                rings = [episode(life, env, ring_side=s, only='ring', back=BACK['near'], jitter=j)['outcome']
                         for s, j in (('right', (199, -2, 2)), ('left', (-283, 8, 4)))]
        finally:
            life.close()
        px = [c['box'][3] - c['box'][1] for v in ('first', 'closer') for c in r['decision']['look'][v]]
        self.assertLess(max(px[2:]), 1.6 * max(px[:2]))          # a look stops at about 2.5 m, it does not halve 3.3 m
        self.assertTrue(r['decision']['look']['complete']); self.assertEqual(rings, ['sound', 'sound'])


class TestFullEncoder(unittest.TestCase):
    def test_uses_detail_the_sampled_encoder_skips(self):
        from rei.vision import DIM, encode, encode_full
        def line(row):                                   # a one-pixel line between the sampled encoder's sample points
            def draw(i): i[row, 100:300] = (120, 20, 20)
            return draw
        box = [100, 40, 300, 440]; blank = frame(lambda i: None, 480, 480)
        hidden = [r for r in range(180, 300) if np.allclose(encode(frame(line(r), 480, 480), box), encode(blank, box))]
        self.assertGreater(len(hidden), 60)
        for r in hidden[::20]:
            z = encode_full(frame(line(r), 480, 480), box)
            self.assertEqual(len(z), DIM); self.assertGreater(np.abs(z - encode_full(blank, box)).max(), 1)

    def test_small_and_clipped_regions_and_state_tag(self):
        from rei import inhabit
        from rei.vision import DIM, encode_full, learner_from_state
        fr = frame(lambda i: None)
        for box in ([30, 30, 33, 36], [0, 0, 64, 64], [60, 50, 64, 64]):
            z = encode_full(fr, box); self.assertEqual(len(z), DIM); self.assertTrue(np.isfinite(z).all())
        m = inhabit.Mind(); self.assertEqual(m.vision.encoder, 'full')
        s = m.to_state()['vision']; self.assertEqual(learner_from_state(json.loads(json.dumps(s))).encoder, 'full')
        del s['encoder']; self.assertEqual(learner_from_state(s).encoder, 'sampled')      # learned before the tag existed

    def test_lesson_marks_reach_the_renderer_only(self):
        from eden.planet.adapter import PlanetEnv
        env = PlanetEnv(seed=1); ids = env.lesson('left', mark=(0.015, 8)); o = env.observe()
        snap = {b['id']: b.get('paint') for b in env.world.snapshot()['bodies']}
        self.assertEqual((snap[ids[0]], snap[ids[1]]), ('ring/0.015/0', 'slash/0.015/8')); self.assertNotIn('0.015', json.dumps(o))


class TestMarkViews(unittest.TestCase):
    def test_measured_slant_and_view_check_poses(self):
        sys.path.insert(0, str(ROOT / 'experiments' / 'EDEN-3D'))
        import tempfile
        from unittest import mock
        import mark_views
        import visual_task5
        from sketch_eye import SketchEye
        for true in (-6, 0, 30):                                              # a drawn band, half a pixel to 2 pixels thick
            for thick in (0.5, 2):
                yy, xx = (np.mgrid[0:480, 0:240] + 0.5) / 8; im = np.full((480, 240, 3), 150.0)
                im[np.abs(yy - 28 + math.tan(math.radians(true)) * (xx - 15)) < thick / 2] = (140, 20, 20)
                im = im.reshape(60, 8, 30, 8, 3).mean((1, 3)).astype(np.uint8)
                self.assertAlmostEqual(mark_views.measured({'rgb': im.tobytes(), 'height': 60, 'width': 30}, [0, 0, 30, 60])[0], true, delta=1)
        self.assertGreater(mark_views.slant(2.5, 1, 38, -.3) - mark_views.slant(2.5, -1, 0, -.3), 10)
        d = Path(tempfile.mkdtemp())
        with mock.patch.object(visual_task5, 'MARKS', {'A': (0.02, 38)}), \
                mock.patch('eden.planet.eye.Eye', lambda srv, **k: SketchEye(srv.env_fn())), \
                mock.patch.object(sys, 'argv', ['mark_views.py', str(d), '--port', '8994']):
            mark_views.main()
        v = json.loads((d / 'views.json').read_text(encoding='utf-8'))['marks']['A']
        self.assertTrue(v['pass']); self.assertEqual((len(v['2.5 m']['ring']), len(v['2.5 m']['slash'])), (6, 6))


class TestBackView(unittest.TestCase):
    def test_check_passes_on_hidden_marks_and_fails_on_marks_that_wrap_round(self):
        sys.path.insert(0, str(ROOT / 'experiments' / 'EDEN-3D'))
        import tempfile
        from unittest import mock
        import back_view_check as bv
        r = bv.run(Path(tempfile.mkdtemp()), 'sketch', 0, True)
        self.assertEqual(r['verdict'], 'PASS'); self.assertGreater(r['numbers']['F2_pictures'], 0)
        with mock.patch.object(bv, 'HALF', 100):                              # a patch reaching round to the front must be caught
            r = bv.run(Path(tempfile.mkdtemp()), 'sketch', 0, True)
        self.assertEqual((r['verdict'], r['rule']['F1']), ('FAIL', False))
        with mock.patch.object(bv.Bench, 'shoot', lambda self, *a, **k: None):   # no pictures: void, never a pass
            r = bv.run(Path(tempfile.mkdtemp()), 'sketch', 0, True)
        self.assertEqual(r['verdict'], 'VOID')

    def test_warm_up_throws_first_pictures_away_and_is_void_if_they_never_settle(self):
        sys.path.insert(0, str(ROOT / 'experiments' / 'EDEN-3D'))
        import tempfile
        from unittest import mock
        import back_view_check as bv
        from sketch_eye import SketchEye
        real = SketchEye.capture

        def odd_until(last):                                                  # the first `last` pictures each differ a little
            calls = []

            def capture(self, *a, **k):
                f = real(self, *a, **k); calls.append(1); n = len(calls)
                return {**f, 'rgb': bytes([n % 250]) + f['rgb'][1:]} if n <= last else f
            return mock.patch.object(SketchEye, 'capture', capture)
        with odd_until(1):
            r = bv.run(Path(tempfile.mkdtemp()), 'sketch', 0, True)
        c = r['control']; self.assertEqual((r['verdict'], c['warm_up_pictures'], c['unchanged_scene_differs']), ('PASS', 3, 0))
        self.assertEqual(*c['pictures'])
        with odd_until(10 ** 9):
            r = bv.run(Path(tempfile.mkdtemp()), 'sketch', 0, True)
        self.assertEqual((r['verdict'], r['control']['warm_up_pictures'], r['control']['pictures']), ('VOID', None, [0, 0]))


class TestFrameRetry(unittest.TestCase):
    """The renderer's side of the retry (offer the same bytes until HTTP 200) is played by a Python client: no Godot here.
    The real renderer is checked on Verda by experiments/EDEN-3D/eye_retry_check.py."""

    def _run(self, spoil):
        import tempfile
        import urllib.error
        import urllib.request
        from eden.planet.adapter import PlanetEnv
        from eden.planet.eye import Eye
        from eden.planet.serve import WorldServer
        env = PlanetEnv(seed=1); srv = WorldServer(lambda: env, threading.RLock(), lambda: {}, 0).start()
        log = Path(tempfile.mkdtemp()) / 'f.jsonl'; eye = Eye(srv, size=(8, 6), frame_log=str(log)); codes = []; stop = threading.Event()
        if spoil == 'refused':
            srv.eye.reject = 1

        def renderer():
            last = fails = 0
            while not stop.is_set():
                r = json.loads(urllib.request.urlopen(f'{srv.url}/api/eye/next?after={last}&wait=0.1').read())
                if not r:
                    continue
                data = bytes((r['tick'] + k) % 251 for k in range(8 * 6 * 3))
                for attempt in range(1, 5):
                    body = data[:50] if spoil == 'cut' and attempt == 1 and not codes else data
                    q = f"id={r['id']}&tick={r['tick']}&w=8&h=6&g_try={attempt}&g_post_failures={fails}"
                    try:
                        codes.append(urllib.request.urlopen(urllib.request.Request(f'{srv.url}/api/eye/frame?{q}', data=body, method='POST')).status)
                    except urllib.error.HTTPError as e:
                        codes.append(e.code)
                    if codes[-1] == 200:
                        last = r['id']; break
                    fails += 1
                if spoil == 'repeat':                              # the answer to an accepted post got lost: it is sent again
                    codes.append(urllib.request.urlopen(urllib.request.Request(f'{srv.url}/api/eye/frame?{q}', data=data, method='POST')).status)
        t = threading.Thread(target=renderer, daemon=True); t.start()
        try:
            got = [eye.capture(tick, timeout=5, first_timeout=5) for tick in (21000, 21004)]
        finally:
            stop.set(); t.join(3); srv.stop(); srv.httpd.server_close()
        return got, eye.stats, codes, srv.eye, [json.loads(x) for x in log.read_text().splitlines()]

    def test_failed_first_post_arrives_counted_and_unchanged(self):
        plain, st, codes, _, _ = self._run(None)
        self.assertEqual((st['timeouts'], st['post_failures'], st['retried_frames'], codes), (0, 0, 0, [200, 200]))
        for spoil, code in (('refused', 503), ('cut', 400)):
            got, st, codes, ch, log = self._run(spoil)
            self.assertEqual([f['rgb'] for f in got], [f['rgb'] for f in plain])           # the same bytes with a retry
            self.assertEqual((st['timeouts'], st['post_failures'], st['retried_frames']), (0, 1, 1))
            self.assertEqual((codes, len(ch.refused)), ([code, 200, 200], 1))
            self.assertEqual((log[0]['tries'], 'tries' in log[1]), (2, False))

    def test_repeated_post_is_accepted_once_and_not_kept(self):
        got, st, codes, ch, _ = self._run('repeat')
        self.assertEqual([f['timestamp'] for f in got], [21000, 21004]); self.assertEqual(set(codes), {200})
        self.assertEqual((ch.frames, st['timeouts'], st['retried_frames']), ({}, 0, 0))
