"""EDEN-3D benchmark of REI's eye: her sensory renderer with NO spectator connected.

For each size N x N and sampling mode, REI lives `--acts` acts (the visual lesson menu: touch / scan, so decisions take
frames) and the eye renderer runs as its own process. Measured: frames, frame latency (request -> pixels in REI's
process), renderer CPU seconds and peak RSS (psutil), host CPU seconds, REI's vision CPU (encode / predict / learn:
the cognitive overhead), wall seconds.
  event   a frame at each decision (REI's normal mode)
  every   a frame at every act (stress: the most a decision loop could ask for)

    py -3.12 -I experiments/EDEN-3D/bench_eye.py OUT_JSON [--sizes 64,128,256] [--acts 200] [--modes event,every]
On a CPU machine run it under Xvfb with Mesa llvmpipe (experiments/EDEN-3D/verda_eye.sh).
"""
import json
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import psutil  # noqa: E402

from eden.planet.adapter import PlanetEnv  # noqa: E402
from eden.planet.eye import Eye  # noqa: E402
from eden.planet.serve import WorldServer  # noqa: E402
from rei import checkpoint, inhabit, lifecycle  # noqa: E402


def one(size, mode, acts, port, out):
    env = PlanetEnv(seed=1); lock = threading.RLock()
    srv = WorldServer(lambda: env, lock, lambda: {'agent': 'REI'}, port).start()
    eye = Eye(srv, size=(size, size), log=str(out.parent / f'bench_eye_{size}_{mode}.log')).start()
    mind = inhabit.Mind(); mind.menu = ('touch', 'scan')
    if mode == 'every':
        mind.wants_frame = lambda: True
    store = checkpoint.Store(out.parent / f'bench_lineage_{size}_{mode}')
    life = lifecycle.Life.start(store, 'canonical', env, mind, every=10_000); life.lock = lock; life.eye = eye
    rp = psutil.Process(eye.proc.pid); me = psutil.Process()
    with lock:
        env.lesson('left')
    try:
        eye.capture(env.world.state['tick'], timeout=120)        # warm-up: the renderer builds the scene once
        eye.stats = {'frames': 0, 'latency_s': [], 'timeouts': 0}
        c_r0 = sum(rp.cpu_times()[:2]); c_h0 = sum(me.cpu_times()[:2]); w0 = time.perf_counter(); peak = 0
        with mind.context():
            for k in range(acts):
                life.step()
                if k % 10 == 0:
                    peak = max(peak, rp.memory_info().rss)
                    if mind.activity and mind.activity.get('done') and mind.activity.get('kind') == 'touch':
                        with lock:
                            env.lesson('left' if k % 20 else 'right')
                        life.obs = None
        wall = time.perf_counter() - w0
        lat = sorted(eye.stats['latency_s'])
        res = {'size': size, 'mode': mode, 'acts': acts, 'frames': eye.stats['frames'], 'timeouts': eye.stats['timeouts'],
               'latency_median_s': lat[len(lat) // 2] if lat else None, 'latency_p90_s': lat[int(len(lat) * 0.9)] if lat else None,
               'renderer_cpu_s': round(sum(rp.cpu_times()[:2]) - c_r0, 2), 'renderer_peak_rss_mb': round(peak / 2 ** 20, 1),
               'host_cpu_s': round(sum(me.cpu_times()[:2]) - c_h0, 2), 'vision_cpu_s': round(mind.vision_cpu, 3),
               'wall_s': round(wall, 1), 'renderer': 'see eye log', 'spectators': 0}
        res['renderer_cpu_per_frame_s'] = round(res['renderer_cpu_s'] / max(1, res['frames']), 4)
        return res
    finally:
        life.close(); eye.stop(); srv.stop()


def main():
    out = Path(sys.argv[1]); out.parent.mkdir(parents=True, exist_ok=True)
    arg = lambda k, v: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else v  # noqa: E731
    sizes = [int(x) for x in arg('--sizes', '64,128,256').split(',')]
    modes = arg('--modes', 'event,every').split(','); acts = int(arg('--acts', '200'))
    rows = []
    for i, size in enumerate(sizes):
        for j, mode in enumerate(modes):
            rows.append(one(size, mode, acts, 8900 + 10 * i + j, out)); print(json.dumps(rows[-1]), flush=True)
    out.write_text(json.dumps({'machine': {'cpus': psutil.cpu_count(), 'ram_gb': round(psutil.virtual_memory().total / 2 ** 30, 1)},
                               'rows': rows}, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
