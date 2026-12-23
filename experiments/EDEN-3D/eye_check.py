"""EDEN-3D item 3a: does REI's eye render on this machine, and where does a frame's time go? No learning, no viewer.

For each delivery version and size: start the eye renderer, take one warm-up frame, then `--frames` frames at distinct
world ticks (REI turns or steps between them, so every frame is new). Every frame is logged (frames_<v>_<size>.jsonl):
request id, tick, ok, total latency, server-side ms to handout and to arrival, and (v2) the renderer's own stage times
(received, snapshot applied, rendered, posted; its clock). A frame counts as rendered only if it is not blank (pixel
standard deviation > 2). First and last frames are saved as PNG.
  v1  20 ms polling of /api/eye/request, then a separate full snapshot request, rendering every frame (the old path)
  v2  long-poll /api/eye/next returning request + nearby snapshot, render once per request, fresh time-limited posts

    py -3.12 -I experiments/EDEN-3D/eye_check.py OUT_DIR [--sizes 64,128,256] [--frames 40] [--delivery 1,2] [--threads 0,1] [--rei]
--threads 1 lets the renderer's transfers run in their own thread (v2). --rei adds one frame of the lesson scene and times
REI's own work on it, apart from the renderer: cutting out and encoding one object (both encoders), predicting with
novelty, and one learning update with a full replay buffer.
On a CPU machine run it under Xvfb with Mesa llvmpipe (experiments/EDEN-3D/verda_eye_check.sh).
"""
import json
import statistics
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import psutil  # noqa: E402

from eden.planet.adapter import PlanetEnv  # noqa: E402
from eden.planet.eye import Eye  # noqa: E402
from eden.planet.serve import WorldServer, png  # noqa: E402


class EyeV1(Eye):
    """The previous delivery path, for comparison (renderer started without --eye-delivery=2)."""

    def start(self):
        import subprocess
        w, h = self.size
        args = [self.godot, '--path', str(ROOT / 'eden' / 'planet3d'), '--position', '-4000,-4000', '--',
                f'--url={self.server.url}', f'--eye={w}x{h}', '--eye-on-request']
        self.proc = subprocess.Popen(args, stdout=open(self.log, 'a') if self.log else subprocess.DEVNULL, stderr=subprocess.STDOUT)
        self._first = True
        return self


def rei_ms(env, lock, eye, size):
    """Median ms of REI's own steps on a real frame of the lesson stones (about 4 m away)."""
    from rei.perception import project
    from rei.vision import ENCODERS, IncrementalLearner
    with lock:
        env.lesson('left'); o = env.observe()
    f = eye.capture(o['tick'], timeout=20)
    if f is None:
        return {'error': 'no frame'}, None
    box = project(f, next(s for s in o['seen'] if s['shape'] == 'menhir')); res = {'object_px': [round(box[2] - box[0]), round(box[3] - box[1])]}

    def med(fn, n=40):
        t = []
        for _ in range(n):
            t0 = time.perf_counter(); fn(); t.append(1000 * (time.perf_counter() - t0))
        return round(statistics.median(t), 3)
    for e, fn in ENCODERS.items():
        res[f'encode_{e}'] = med(lambda: fn(f, box))
    m = IncrementalLearner(encoder='full'); z = m.encode(f, box); r = np.random.default_rng(0)
    for k in range(140):
        m.learn(z + r.normal(0, 0.3, len(z)), k % 2)
    res['predict_and_novelty'] = med(lambda: (m.predict(z), m.novelty(z)))
    res['learning_update'] = med(lambda: m.learn(z + r.normal(0, 0.3, len(z)), 1), 20)
    return res, f


def pct(xs, q):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


def one(delivery, size, frames, port, out, threads=False, rei=False):
    env = PlanetEnv(seed=1); lock = threading.RLock()
    srv = WorldServer(lambda: env, lock, lambda: {'agent': 'REI'}, port).start()
    tag = f'v{delivery}{"t" if threads else ""}_{size}'; own = None
    log = out / f'frames_{tag}.jsonl'
    cls = Eye if delivery == 2 else EyeV1
    eye = cls(srv, size=(size, size), log=str(out / f'renderer_{tag}.log'), frame_log=str(log), threads=threads).start()
    rp = psutil.Process(eye.proc.pid)
    blank = saved = 0; t_warm = time.perf_counter()
    try:
        first = eye.capture(env.world.state['tick'], first_timeout=180)
        warm_s = time.perf_counter() - t_warm
        if first is not None:
            (out / f'first_{tag}.png').write_bytes(png(first['rgb'], size, size))
        c0 = sum(rp.cpu_times()[:2]) if eye.alive() else 0.0; w0 = time.perf_counter(); peak = 0
        for k in range(frames):
            with lock:
                o = env.act('turn', steps=6) if k % 3 else env.act('move', fwd=600)
            f = eye.capture(o['tick'], timeout=10)
            if f is not None:
                a = np.frombuffer(f['rgb'], np.uint8)
                blank += int(a.std() <= 2)
                if k == frames - 1:
                    (out / f'last_{tag}.png').write_bytes(png(f['rgb'], size, size)); saved += 1
            try:
                peak = max(peak, psutil.Process(eye.proc.pid).memory_info().rss)
            except Exception:  # noqa: BLE001
                pass
        wall = time.perf_counter() - w0
        cpu = (sum(psutil.Process(eye.proc.pid).cpu_times()[:2]) - c0) if eye.alive() else None
        if rei:
            own, f = rei_ms(env, lock, eye, size)
            if f is not None:
                (out / f'stones_{tag}.png').write_bytes(png(f['rgb'], size, size))
    finally:
        eye.stop(); srv.stop()
    recs = [json.loads(x) for x in log.read_text(encoding='utf-8').splitlines()][1:1 + frames]   # without the warm-up and the lesson frame
    ok = [r for r in recs if r['ok']]
    st = [r['renderer_ms'] for r in ok if r.get('renderer_ms')]
    def stage(a, b): return [s[b] - s[a] for s in st if a in s and b in s]
    way = [r['ms_to_frame'] - r['ms_to_handed'] - (r['renderer_ms']['g_posted'] - r['renderer_ms']['g_recv']) for r in ok
           if 'ms_to_handed' in r and 'g_posted' in r.get('renderer_ms', {})]
    res = {'delivery': delivery, 'threads': threads, 'size': size, 'frames': frames, 'ok': len(ok), 'timeouts': eye.stats['timeouts'],
           'restarts': eye.stats['restarts'], 'retried_frames': eye.stats['retried_frames'], 'post_failures': eye.stats['post_failures'], 'blank': blank, 'warmup_s': round(warm_s, 1), 'wall_s': round(wall, 1),
           'latency_ms_p50': round(1000 * pct([r['latency_s'] for r in ok], 0.5), 1) if ok else None,
           'latency_ms_p90': round(1000 * pct([r['latency_s'] for r in ok], 0.9), 1) if ok else None,
           'to_handed_ms_p50': pct([r['ms_to_handed'] for r in ok if 'ms_to_handed' in r], 0.5),
           'to_frame_ms_p50': pct([r['ms_to_frame'] for r in ok if 'ms_to_frame' in r], 0.5),
           'renderer_apply_ms_p50': pct(stage('g_recv', 'g_applied'), 0.5),
           'renderer_draw_ms_p50': pct(stage('g_applied', 'g_rendered'), 0.5),
           'renderer_post_ms_p50': pct(stage('g_rendered', 'g_posted'), 0.5),
           'transfers_ms_p50': None if not way else round(pct(way, 0.5), 1), 'rei_ms': own,
           'renderer_cpu_s': None if cpu is None else round(cpu, 2), 'renderer_peak_rss_mb': round(peak / 2 ** 20, 1)}
    return res


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    arg = lambda k, v: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else v  # noqa: E731
    sizes = [int(x) for x in arg('--sizes', '64,128,256').split(',')]
    deliveries = [int(x) for x in arg('--delivery', '1,2').split(',')]
    frames = int(arg('--frames', '40'))
    rows = []
    threads = [int(x) for x in arg('--threads', '0').split(',')]
    for i, (d, th) in enumerate([(d, th) for d in deliveries for th in threads if d == 2 or not th]):
        for j, size in enumerate(sizes):
            try:
                rows.append(one(d, size, frames, 8950 + 10 * i + j, out, bool(th), '--rei' in sys.argv))
            except Exception as e:  # noqa: BLE001
                rows.append({'delivery': d, 'size': size, 'error': repr(e)})
            print(json.dumps(rows[-1]), flush=True)
    (out / 'eye_check.json').write_text(json.dumps({'machine': {'cpus': psutil.cpu_count(), 'cpus_physical': psutil.cpu_count(False),
                                                                 'ram_gb': round(psutil.virtual_memory().total / 2 ** 30, 1)},
                                                     'rows': rows}, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
