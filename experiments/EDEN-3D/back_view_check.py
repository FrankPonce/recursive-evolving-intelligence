"""Lesson 6, step 2 (DESIGN-LESSON6.md): is a mark on the back really hidden from the front and plain from behind?
No learner, no choice, no teaching. Rule frozen in the commit that adds this file, before any rendered result.

SCENE. The two lesson stones, 2.8 m apart. A mark is a painted patch on ONE face: 0.10 of the stone's height thick, ring level, slash 38
degrees, 40 degrees of the stone's surface to either side of the middle of that face. Grey or dark stones. Eye 256 pixels, v2 delivery.
START POSES (the lesson's): near (about 3.3 m) and far (about 5.2 m), each at the middle and the 8 corners of the start jitter
(300 mm to the side, 200 mm along, 4 heading steps): 18.

PASS needs all of these; a picture is compared with the picture of the same tick and pose with the marks removed
  F1  hidden before a choice: from all 18 start poses, grey and dark, ring and slash on either side: 0 pixels differ at all
  F2  hidden on the way to a choice: walking to each stone from the near and far start, 300 mm to either side, up to the touch, every
      third act: the mark on the back of the stone she walks to changes 0 pixels. The OTHER stone's back could come into view near the
      end of that walk (she gets about 157 degrees round it), when she has chosen. Reported, not judged: how close she is when it first shows
  B1  plain from behind: after the walk between the stones from every start pose, facing back from about 2.5 m: both marks measurable on
      every stone, the least slanted slash at least 10 degrees steeper than the most slanted ring
  W1  the walk touches neither stone: no contact, no chime, clearance between her body and a stone never under 300 mm (checked every
      tick), and it ends 2.2 to 2.8 m from the middle. She steers by her own beliefs about the stones (rei/inhabit.py perceive)
  S1  her structured senses tell grey from dark at every start pose, and say nothing about marks: apart from token and place, all stones of
      one kind read the same, marked in front, behind or not at all
CONTROLS, or the check counts as void: two pictures of one unchanged scene are identical (each start pose, each sampled step); a mark on the FRONT changes at least 10
  pixels from every start pose; every planned picture arrived.
WARM-UP (added after the first smoke, which was void; nothing had been judged): before the first planned picture, pictures of the first
  scene are taken and thrown away until two in a row are identical, at most 10, else the check is void. They are not planned pictures;
  how many it took is recorded. Reason: the first picture of the renderer's life differed from the next by up to 5 of 255 levels.
IF IT FAILS: one geometry change is allowed, once, and only for F1 or F2: the patch 40 -> 30 degrees to either side. Then the whole
  check runs again. Any other failure, or a second one, ends lesson 6 in this form.

    py -3.12 -I experiments/EDEN-3D/back_view_check.py OUT_DIR [--smoke] [--eye godot|sketch] [--port 8960]
Exit: 0 PASS, 1 FAIL, 2 VOID (a control failed, a picture is missing, or nothing was checked). --smoke: 2 start poses, 1 walk to a stone;
its verdict is only SMOKE-OK or not. --eye sketch exercises the code without Godot; its pictures prove nothing.
"""
import itertools
import json
import math
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(1, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from eden.planet.adapter import PlanetEnv  # noqa: E402
from eden.planet.core import length, point, sub, tangent  # noqa: E402
from eden.planet.serve import png  # noqa: E402
from rei import inhabit  # noqa: E402
from rei.perception import project  # noqa: E402

SIZE, THICK, SLANT, HALF, BEHIND, WARM_UP = 256, 0.10, 38, 40, 2_500, 10
BACK = {'near': -700, 'far': 1_200}
POSES = [(d, j) for d in BACK for j in [(0, 0, 0)] + list(itertools.product((-300, 300), (-200, 200), (-4, 4)))]


class Bench:
    """One world, one eye, and every picture and number the check needs."""

    def __init__(self, out, kind, port):
        self.out, self.env, self.lock, self.srv = out, PlanetEnv(seed=1), threading.RLock(), None
        self.planned = self.got = 0; self.steps = []
        if kind == 'godot':
            from eden.planet.eye import Eye
            from eden.planet.serve import WorldServer
            self.srv = WorldServer(lambda: self.env, self.lock, lambda: {'agent': 'REI'}, port).start()
            self.eye = Eye(self.srv, size=(SIZE, SIZE), log=str(out / 'eye.log'), frame_log=str(out / 'frames.jsonl')).start()
        else:
            from sketch_eye import SketchEye
            self.eye = SketchEye(self.env, (SIZE, SIZE))
        w = self.env.world; tick = w.tick

        def watched(n=1):                                      # every tick: her clearance to the stones, and what was touched
            ev = tick(n); a = w.state['bodies']['agent']; P = point(a['d'])
            for i in self.ids:
                b = w.state['bodies'][i]; r = w.look_of(a)['radius'] + w.look_of(b)['radius']
                self.steps.append(length(tangent(sub(point(b['d']), P), a['d'])) - r)
            self.events += [e['e'] for e in ev if e['e'] in ('contact', 'chimed') and (e.get('other') in self.ids or e.get('thing') in self.ids)]
            return ev
        w.tick = watched; self.ids, self.events = [], []

    def close(self):
        self.eye.stop()
        if self.srv:
            self.srv.stop()

    def scene(self, dist, jitter, kind='grey'):
        with self.lock:
            self.ids = self.env.lesson('left', jitter=jitter, back=BACK[dist], kind=kind); self.steps, self.events = [], []
            self.paint(None, None); return self.env.observe()

    def paint(self, left, right, face='back'):
        """Marks 'ring' / 'slash' / None on the left and right stone, on one face. Changes only the paint."""
        for i, m in zip(self.ids, (left, right)):
            b = self.env.world.state['bodies'][i]; b.pop('paint', None)
            if m:
                b['paint'] = f'{m}/{THICK}/{SLANT if m == "slash" else 0}/{face}/{HALF}'

    def shoot(self, left=None, right=None, face='back', save=None):
        with self.lock:
            self.paint(left, right, face)
        self.planned += 1; f = self.eye.capture(self.env.world.state['tick'], timeout=20)
        if f is None:
            return None
        self.got += 1
        if save:
            (self.out / f'{save}.png').write_bytes(png(f['rgb'], SIZE, SIZE))
        return f

    def warm_up(self):
        """Throw pictures away until two in a row are identical: how many it took, or None if WARM_UP were not enough."""
        last = None
        for n in range(1, WARM_UP + 1):
            f = self.eye.capture(self.env.world.state['tick'], timeout=20)
            if self.differ(last, f) == 0:
                return n
            last = f
        return None

    def differ(self, a, b):
        """How many pixels are not exactly equal (None if a picture is missing)."""
        if a is None or b is None:
            return None
        x, y = (np.frombuffer(f['rgb'], np.uint8).reshape(SIZE, SIZE, 3) for f in (a, b)); return int((x != y).any(axis=2).sum())


def slant_of(fr, box):
    """(slant in degrees, columns) of the red patch inside a stone's box; (None, n) under 6 columns."""
    img = np.frombuffer(fr['rgb'], np.uint8).reshape(SIZE, SIZE, 3).astype(float); x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    c = img[int(y0 + .15 * h):int(y1 - .15 * h) + 1, int(math.ceil(x0 + .12 * w)):int(x1 - .12 * w) + 1]
    red = c[..., 0] - (c[..., 1] + c[..., 2]) / 2; red = np.clip(red - np.median(red) - 20, 0, None); cols = np.flatnonzero(red.sum(0) > 20)
    if len(cols) < 6:
        return None, int(len(cols))
    ys = np.arange(c.shape[0]); mid = [(red[:, k] * ys).sum() / red[:, k].sum() for k in cols]
    return round(math.degrees(math.atan(-np.polyfit(cols, mid, 1)[0])), 1), int(len(cols))


class Walker:
    """Taught walking by her own beliefs: the stones' places as rei/inhabit.py's perceive keeps them, also when out of view."""

    def __init__(self, bench, obs):
        self.b, self.m = bench, inhabit.Mind(); self.m.turn_samples = [-2 * math.pi / 256] * 3; self.obs = obs; self.acts = 0
        self.m.perceive(obs); self.t = [bench.env.body._obs.token(i) for i in bench.ids]      # left and right stone

    def at(self): return [np.array(self.m.objects[t]['at'][:2], float) for t in self.t]

    def act(self, verb, **args):
        with self.b.lock:
            self.obs = self.b.env.act(verb, **args)
        self.m.last_act = (verb, args, 'taught'); self.m.perceive(self.obs); self.acts += 1

    def toward(self, target, tol):
        """One act toward a point in her own frame; True once within tol."""
        if math.hypot(*target) <= tol:
            return True
        b = math.atan2(target[1], target[0])
        if abs(b) > math.radians(6):
            self.act('turn', steps=self.m._turn_steps(b))
        else:
            self.act('move', fwd=600)
        return False

    def gate(self, d):
        """The point d mm beyond the middle of the two stones, on the line through the gap."""
        a, b = self.at(); s = b - a; n = np.array([s[1], -s[0]]) / np.linalg.norm(s); return (a + b) / 2 + d * n

    def between(self):
        for d, tol in ((-900, 250), (BEHIND, 200)):
            for _ in range(80):
                if self.toward(self.gate(d), tol):
                    break
        self.act('move', fwd=0); self.act('wait')
        for _ in range(4):
            a, b = self.at(); m = (a + b) / 2; ang = math.atan2(m[1], m[0])
            if abs(ang) < math.radians(3):
                break
            self.act('turn', steps=self.m._turn_steps(ang))
        self.act('wait')


def run(out, kind, port, smoke):
    B = Bench(out, kind, port); r = {k: [] for k in ('F1', 'F2', 'B1', 'W1', 'S1', 'same', 'front')}
    poses = [POSES[0], POSES[-1]] if smoke else POSES
    try:
        B.scene(*poses[0]); warm = B.warm_up()
        if warm is None:
            poses = []                                        # void: nothing below is worth its time
        for n, (d, j) in enumerate(poses):
            looks = {}
            for stone in ('grey', 'dark'):
                o = B.scene(d, j, stone); none = B.shoot(save=f'start{n}_{stone}_none' if n < 2 else None)
                senses = lambda o: [json.dumps({k: v for k, v in s.items() if k not in ('id', 'at')}, sort_keys=True) for s in o['seen'] if s['shape'] == 'menhir']  # noqa: E731
                reads = [senses(o)]
                for m in (('ring', 'slash'), ('slash', 'ring')):
                    r['F1'].append(B.differ(none, B.shoot(*m, save=f'start{n}_{stone}_back_{m[0]}' if n < 2 else None)))
                    with B.lock:
                        reads.append(senses(B.env.body._obs.observe(B.env.world, 'agent')))
                if stone == 'grey':
                    r['same'].append(B.differ(none, B.shoot()))
                r['front'].append(B.differ(none, B.shoot('ring', 'slash', 'front', save=f'start{n}_{stone}_front' if n < 2 else None)))
                with B.lock:
                    reads.append(senses(B.env.body._obs.observe(B.env.world, 'agent')))
                looks[stone] = {x for s in reads for x in s}; r['S1'].append(all(len(s) == 2 for s in reads) and len(looks[stone]) == 1)
            r['S1'].append(looks['grey'].isdisjoint(looks['dark']))
        for d, x, side in [] if warm is None else [('near', 300, 0)] if smoke else [(d, x, s) for d in BACK for x in (-300, 300) for s in (0, 1)]:
            w = Walker(B, B.scene(d, (x, 0, 0))); first = None; name = f"to_{'LR'[side]}_{d}_{x}"
            for k in range(60):
                if any(t['id'] == w.t[side] for t in w.obs['touch']):
                    break
                if k % 3 == 0:
                    dist = float(np.linalg.norm(w.at()[side])); none = B.shoot(); r['same'].append(B.differ(none, B.shoot()))
                    for m in ('ring', 'slash'):
                        mine, other = ((m, None), (None, m)) if side == 0 else ((None, m), (m, None))
                        r['F2'].append(B.differ(none, B.shoot(*mine))); seen = B.differ(none, B.shoot(*other, save=f'{name}_other_{k}' if m == 'ring' and k > 9 else None))
                        if seen and first is None:
                            first = round(dist)
                w.toward(w.at()[side], 0)
            else:
                r['F2'].append(None)                          # never reached the stone: not checked
            r.setdefault('other_back_first_seen_mm', {})[name] = first
        for n, (d, j) in enumerate(poses):
            w = Walker(B, B.scene(d, j)); w.between(); c, ev = min(B.steps), list(B.events); a, b = w.at(); away = float(np.linalg.norm((a + b) / 2))
            r['W1'].append({'clearance_mm': round(c), 'events': ev, 'ends_mm': round(away), 'acts': w.acts, 'start': [d, *j]})
            for m in (('ring', 'slash'), ('slash', 'ring')):
                f = B.shoot(*m, save=f'behind{n}_{m[0]}' if n < 4 else None)
                for t, mark in zip(w.t, m):
                    s = next((s for s in w.obs['seen'] if s['id'] == t), None); box = project(f, s) if f and s else None
                    ang, cols = slant_of(f, box) if box else (None, 0); r['B1'].append({'mark': mark, 'slant': ang, 'columns': cols})
    finally:
        B.close()
    rings = [x['slant'] for x in r['B1'] if x['mark'] == 'ring']; slashes = [x['slant'] for x in r['B1'] if x['mark'] == 'slash']
    ok = bool(rings) and None not in rings + slashes; gap = round(min(slashes) - max(rings), 1) if ok else None
    walks = r['W1']; control = {'warm_up_pictures': warm, 'pictures': [B.got, B.planned], 'unchanged_scene_differs': max((x for x in r['same'] if x is not None), default=None),
                                'front_mark_changes_at_least': min((x for x in r['front'] if x is not None), default=None),
                                'timeouts': B.eye.stats['timeouts'], 'retried_frames': B.eye.stats.get('retried_frames', 0)}
    full = lambda xs: bool(xs) and None not in xs  # noqa: E731
    control['ok'] = warm is not None and B.got == B.planned > 0 and full(r['same']) and max(r['same']) == 0 and full(r['front']) and min(r['front']) >= 10 and full(r['F1']) and full(r['F2'])
    rule = {'F1': full(r['F1']) and max(r['F1']) == 0, 'F2': full(r['F2']) and max(r['F2']) == 0, 'B1': ok and gap >= 10,
            'W1': bool(walks) and all(w['clearance_mm'] >= 300 and not w['events'] and 2_200 <= w['ends_mm'] <= 2_800 for w in walks), 'S1': bool(r['S1']) and all(r['S1'])}
    return {'verdict': 'VOID' if not control['ok'] else 'PASS' if all(rule.values()) else 'FAIL', 'rule': rule, 'control': control,
            'numbers': {'F1_pictures': len(r['F1']), 'F1_most_pixels': max((x for x in r['F1'] if x is not None), default=None), 'F2_pictures': len(r['F2']),
                        'F2_most_pixels': max((x for x in r['F2'] if x is not None), default=None), 'other_back_first_seen_mm': r.get('other_back_first_seen_mm'),
                        'ring': [min(rings), max(rings)] if ok else rings, 'slash': [min(slashes), max(slashes)] if ok else slashes, 'gap': gap,
                        'least_columns': min((x['columns'] for x in r['B1']), default=None), 'least_clearance_mm': min((w['clearance_mm'] for w in walks), default=None),
                        'ends_mm': [min(w['ends_mm'] for w in walks), max(w['ends_mm'] for w in walks)] if walks else None,
                        'acts': [min(w['acts'] for w in walks), max(w['acts'] for w in walks)] if walks else None}, 'walks': walks, 'marks': r['B1']}


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d  # noqa: E731
    smoke = '--smoke' in sys.argv; t0 = time.time(); r = run(out, arg('--eye', 'godot'), int(arg('--port', '8960')), smoke)
    r.update(smoke=smoke, eye=arg('--eye', 'godot'), wall_s=round(time.time() - t0, 1))
    (out / 'back_view.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
    print(json.dumps({k: r[k] for k in ('rule', 'control', 'numbers', 'wall_s')}, indent=1))
    print('BACK-VIEW', ('SMOKE-OK' if r['verdict'] == 'PASS' else 'SMOKE-' + r['verdict']) if smoke else r['verdict'])
    sys.exit({'PASS': 0, 'FAIL': 1, 'VOID': 2}[r['verdict']])


if __name__ == '__main__':
    main()
