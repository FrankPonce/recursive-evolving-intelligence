"""A numpy sketch of the lesson scene, to exercise the visual lesson's code without Godot. For tests only, never results:
it draws nothing but the lesson stones and their marks, from the same world state, through the same camera model."""
import math

import numpy as np

from eden.planet.eye import HFOV


class SketchEye:
    def __init__(self, env, size=(256, 256)):
        self.env, self.size = env, size
        self.stats = {'frames': 0, 'latency_s': [], 'timeouts': 0, 'restarts': 0}

    def start(self): return self
    def stop(self): pass

    def capture(self, tick, timeout=10.0):
        w, h = self.size; img = np.full((h, w, 3), 190.0); img[h // 2:] = (120, 170, 80)
        obs = self.env.body._obs; bodies = self.env.world.state['bodies']
        fx = (w / 2) / math.tan(math.radians(HFOV) / 2)
        E, gaze, right = obs._frame(self.env.world, bodies['agent']); up = bodies['agent']['d']
        from eden.planet.core import U, cross, div, dot, point, sub
        stones = []
        for i, b in bodies.items():
            if i.startswith('L'):
                lk = self.env.world.look_of(b)
                a = bodies['agent']; to = sub(point(a['d']), point(b['d'])); east = div(cross(b['h'], b['d']), U)   # where she stands, in the stone's frame
                round_ = math.atan2(dot(to, east), -dot(to, b['h']))                          # 0: before its front
                stones.append((obs._rel(E, gaze, right, up, point(b['d'], b['alt'] + lk['height'] // 2)), lk, b.get('paint'), round_))
        for (f, r, u), lk, paint, round_ in sorted(stones, key=lambda s: -s[0][0]):
            if f <= 100:
                continue
            cx, cy = w / 2 + fx * r / f, h / 2 - fx * u / f; hw, hh = fx * lk['radius'] / f, fx * lk['height'] / 2 / f
            for x in range(max(0, int(cx - hw)), min(w, int(cx + hw) + 1)):
                y0, y1 = max(0, int(cy - hh)), min(h, int(cy + hh) + 1); img[y0:y1, x] = lk['colour'][0] - 25 * (x - cx) / max(hw, 1)
                part = str(paint).split('/')
                if not paint:
                    continue
                if len(part) == 5:                                        # paint on one face: is this column of the surface on it?
                    a = round_ + math.asin(max(-1.0, min(1.0, (x - cx) / max(hw, 1)))) - (math.pi if part[3] == 'back' else 0)
                    if abs(math.degrees(math.atan2(math.sin(a), math.cos(a)))) > float(part[4]):
                        continue
                kind, share, deg = (str(paint).split('/') + ['0.08', '24'])[:3]
                t = max(1.0, float(share) * 2 * hh); mid = cy - 0.1 * hh - (math.tan(math.radians(float(deg))) * (x - cx) if kind == 'slash' else 0)
                if kind == 'cover' and len(part) == 1:
                    t = 0.4 * 2 * hh
                img[max(0, int(mid - t / 2)):min(h, int(mid + t / 2) + 1), x] = (205, 196, 168) if kind == 'cover' else (140, 20, 20)
        self.stats['frames'] += 1
        img = np.clip(img + np.random.default_rng(tick).normal(0, 3, img.shape), 0, 255).astype(np.uint8)
        return {'kind': 'image', 'source': 'sketch', 'id': self.stats['frames'], 'timestamp': tick, 'width': w, 'height': h,
                'rgb': img.tobytes(), 'hfov_deg': HFOV, 'latency_s': 0.0}
