"""Does a frame survive a failed delivery, unchanged? The real renderer, 256 pixels, transfers not threaded (as in lesson 5).

  normal   8 frames at known world ticks
  forced   the same ticks; the renderer cuts off its first post at once and the server refuses the next one (HTTP 503), so the
           first frame needs its third try
  cold     the same ticks with Mesa's shader cache switched off: the slow first drawing of a fresh machine, nothing forced
Passes if every frame arrives in all three arms without a timeout or restart, each frame's bytes equal the normal arm's, and
the forced arm counts exactly 2 failed posts and 1 retried frame. The cold arm's counts and first drawing time are reported.

    py -3.12 -I experiments/EDEN-3D/eye_retry_check.py OUT_DIR        (on Verda: RETRY=1 verda_eye_check.sh, about a minute)
"""
import hashlib
import json
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from eden.planet.adapter import PlanetEnv  # noqa: E402
from eden.planet.eye import Eye  # noqa: E402
from eden.planet.serve import WorldServer  # noqa: E402

ARMS = {'normal': {}, 'forced': {'fail_posts': 1}, 'cold': {'extra_env': {'MESA_SHADER_CACHE_DISABLE': 'true'}}}


def run(arm, kw, out, port):
    env = PlanetEnv(seed=1); lock = threading.RLock()
    srv = WorldServer(lambda: env, lock, lambda: {}, port).start(); log = out / f'frames_{arm}.jsonl'
    if arm == 'forced':
        srv.eye.reject = 1
    eye = Eye(srv, size=(256, 256), log=str(out / f'renderer_{arm}.log'), frame_log=str(log), **kw).start(); sums = []; t0 = time.time()
    try:
        with lock:
            env.lesson('left'); o = env.observe()
        for k in range(8):
            f = eye.capture(o['tick'], timeout=15, first_timeout=60)
            sums.append(None if f is None else [f['timestamp'], hashlib.sha256(f['rgb']).hexdigest()])
            with lock:
                o = env.act('turn', steps=3)
    finally:
        eye.stop(); srv.stop()
    first = json.loads(log.read_text(encoding='utf-8').splitlines()[0]); g = first.get('renderer_ms', {})
    return {'frames': sums, 'stats': {k: v for k, v in eye.stats.items() if k != 'latency_s'}, 'refused': srv.eye.refused,
            'first_latency_s': first['latency_s'], 'first_draw_ms': g.get('g_rendered', 0) - g.get('g_applied', 0) if g else None, 'wall_s': round(time.time() - t0, 1)}


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    res = {a: run(a, kw, out, 8970 + i) for i, (a, kw) in enumerate(ARMS.items())}
    whole = all(None not in r['frames'] and r['stats']['timeouts'] == 0 and r['stats']['restarts'] == 0 for r in res.values())
    same = all(r['frames'] == res['normal']['frames'] for r in res.values()); s = res['forced']['stats']
    rule = {'every_frame_arrived': whole, 'bytes_identical': same, 'failures_counted': (s['post_failures'], s['retried_frames']) == (2, 1)}
    for a, r in res.items():
        print(a, json.dumps({k: v for k, v in r.items() if k != 'frames'}))
    print('EYE-RETRY', 'PASS' if all(rule.values()) else 'FAIL', json.dumps(rule))
    (out / 'eye_retry.json').write_text(json.dumps({**res, 'rule': rule, 'pass': all(rule.values())}, indent=1), encoding='utf-8')
    sys.exit(0 if all(rule.values()) else 1)


if __name__ == '__main__':
    main()
