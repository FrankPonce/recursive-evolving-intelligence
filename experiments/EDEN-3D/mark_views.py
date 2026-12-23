"""EDEN-3D lesson 5: how slanted do the ring and the slash LOOK, by geometry and in rendered frames? No learner involved.

    py -3.12 mark_views.py --geometry                        the computed table (PLAN-LESSON5.md)
    py -3.12 mark_views.py OUT_DIR [--port P]                the view check: real frames of marks A-E, measured slants
View check: from 2.5 m (where a closer look ends), standing 0 or 30 cm to either side of the middle and facing it, ring on
either side: 6 frames, 12 stones per mark. The slant of the inked band is fitted to the pixels of each stone. A mark passes if
the band is measurable on all 12 stones and the least slanted slash is at least 10 degrees steeper than the most slanted
ring. The same poses from 5.2 m are saved and measured too, reported only. Frames are saved as PNG.
"""
import json
import math
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(1, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

SHIFTS = (-300, 0, 300)


def slant(dist, side, tilt, shift):
    """Computed slant in the image (degrees, rising to the right) of a band tilted by `tilt`, between the stone's outer edges.
    dist: metres to the middle of the pair; side -1 left / +1 right; shift: metres she stands to the right; she faces the middle."""
    a = math.atan2(-shift, dist); d = math.hypot(dist, shift)                 # her gaze, turned to the middle
    X, Z = side * 1.4 - shift, dist
    x, z = X * math.cos(a) - Z * math.sin(a), X * math.sin(a) + Z * math.cos(a)
    n = math.hypot(x, z); r = 0.36; pts = []
    for s in (-1, 1):
        px, pz = x + s * r * z / n, z - s * r * x / n                          # the edges she sees, left then right
        wx = (px - x) * math.cos(a) + (pz - z) * math.sin(a)                   # back in the stone's own frame
        pts.append((px / pz, (0.88 - 1.5 + math.tan(math.radians(tilt)) * wx) / pz))
    (x0, y0), (x1, y1) = pts
    return math.degrees(math.atan2(y1 - y0, x1 - x0))


def measured(fr, box):
    """(slant in degrees, image columns used) of the red band inside a stone's box, or (None, n) if too little is seen."""
    img = np.frombuffer(fr['rgb'], np.uint8).reshape(fr['height'], fr['width'], 3).astype(float)
    x0, y0, x1, y1 = box; w = x1 - x0; h = y1 - y0
    c = img[int(y0 + .15 * h):int(y1 - .15 * h) + 1, int(math.ceil(x0 + .15 * w)):int(x1 - .15 * w) + 1]
    red = c[..., 0] - (c[..., 1] + c[..., 2]) / 2; red = np.clip(red - np.median(red) - 6, 0, None)
    cols = np.flatnonzero(red.sum(0) > 6)
    if len(cols) < max(4, 0.5 * c.shape[1]):
        return None, int(len(cols))
    ys = np.arange(c.shape[0]); mid = np.array([(red[:, k] * ys).sum() / red[:, k].sum() for k in cols])
    return round(math.degrees(math.atan(-np.polyfit(cols, mid, 1)[0])), 1), int(len(cols))


def geometry():
    out = {}
    for name, d in (('5.2 m', 5.2), ('3.3 m', 3.3), ('2.5 m', 2.5), ('2.0 m', 2.0)):
        v = {t: [round(slant(d, s, t, sh / 1000), 1) for s in (-1, 1) for sh in SHIFTS] for t in (0, 38)}
        out[name] = {'ring': [min(v[0]), max(v[0])], 'slash': [min(v[38]), max(v[38])], 'gap': round(min(v[38]) - max(v[0]), 1)}
        print(f"{name}: ring {min(v[0]):5.1f} to {max(v[0]):4.1f}   slash {min(v[38]):5.1f} to {max(v[38]):4.1f}   gap {out[name]['gap']:4.1f}")
    return out


def main():
    if '--geometry' in sys.argv:
        geometry(); return
    from eden.planet.adapter import PlanetEnv
    from eden.planet.eye import Eye
    from eden.planet.serve import WorldServer, png
    from rei.perception import project
    from visual_task5 import MARKS
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    env = PlanetEnv(seed=1); lock = threading.RLock()
    port = int(sys.argv[sys.argv.index('--port') + 1]) if '--port' in sys.argv else 8990
    srv = WorldServer(lambda: env, lock, lambda: {'agent': 'REI'}, port).start()
    eye = Eye(srv, size=(256, 256), log=str(out / 'eye.log')).start(); res = {}
    try:
        for m, mark in MARKS.items():
            res[m] = {}
            for name, back in (('2.5 m', -1_500), ('5.2 m', 1_200)):
                got = {'ring': [], 'slash': []}; missing = 0
                for side in ('left', 'right'):
                    for sh in SHIFTS:
                        with lock:
                            env.lesson(side, jitter=(sh, 0, 0), back=back, mark=mark); o = env.observe()
                            f, r = (sum(s['at'][k] for s in o['seen'] if s['shape'] == 'menhir') for k in (0, 1))
                            o = env.act('turn', steps=-round(math.atan2(r, f) / (2 * math.pi / 256)))      # face the middle
                        fr = eye.capture(o['tick'], timeout=20); st = sorted((s for s in o['seen'] if s['shape'] == 'menhir'), key=lambda s: s['at'][1])
                        if fr is None or len(st) != 2:
                            missing += 2; continue
                        (out / f"{m}_{name[0]}m_{side}_{sh}.png").write_bytes(png(fr['rgb'], 256, 256))
                        for k, s in enumerate(st):
                            a, _ = measured(fr, project(fr, s)); missing += a is None
                            if a is not None:
                                got['ring' if (k == 0) == (side == 'left') else 'slash'].append(a)
                gap = round(min(got['slash']) - max(got['ring']), 1) if got['ring'] and got['slash'] else None
                res[m][name] = {**got, 'unmeasured': missing, 'gap': gap}
            v = res[m]['2.5 m']; res[m]['pass'] = v['unmeasured'] == 0 and v['gap'] is not None and v['gap'] >= 10
            print(m, json.dumps(res[m]), flush=True)
    finally:
        eye.stop(); srv.stop()
    (out / 'views.json').write_text(json.dumps({'computed': geometry(), 'marks': res}, indent=1), encoding='utf-8')
    print('VIEWS', {m: r['pass'] for m, r in res.items()})


if __name__ == '__main__':
    main()
