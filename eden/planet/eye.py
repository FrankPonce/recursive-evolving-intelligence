"""REI's eye camera on the EDEN planet: an event-driven sensory renderer with its own lifecycle.

The host starts one Godot process (eden/planet3d, core.tscn in --eye mode, an off-screen window) that draws the same
snapshot as every spectator. REI's side asks for a frame at the current tick (`capture`); the renderer fetches the
snapshot of that tick, renders it from REI's eye and returns raw RGB rows. The world does not advance while a frame is
pending, so the frame shows exactly the requested tick. Spectators connect and disconnect freely; this process is
started and stopped only by REI's host.

A frame is a generic visual observation (rei/perception.py): pixels, size, timestamp (the world tick), the camera's
intrinsics (horizontal field of view) and a source name. Nothing in it names EDEN's objects.
"""
import atexit
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / 'eden' / 'planet3d'
HFOV = 120.0                      # degrees, as REI's structured senses (60 either side of the gaze)


def find_godot():
    for c in (os.environ.get('GODOT'), str(Path(os.environ.get('LOCALAPPDATA', '')) / 'Temp/eden_godot_472b/bin/Godot_v4.7.2-stable_win64.exe'),
              '/opt/godot/Godot_v4.7.2-stable_linux.x86_64'):
        if c and Path(c).exists():
            return c
    return None


class Eye:
    def __init__(self, server, size=(256, 256), godot=None, extra_env=None, log=None, frame_log=None, restart_after=2, threads=False, fail_posts=0):
        self.fail_posts = fail_posts          # test only: the renderer cuts off its first N posts
        self.threads = threads                # renderer option --eye-threads=1 (measured by experiments/EDEN-3D/eye_check.py)
        self.server, self.size = server, size
        self.godot = godot or find_godot()
        self.proc = None; self.extra_env = extra_env or {}; self.log = log
        self.frame_log = frame_log            # optional JSONL path: one line per requested frame, all timestamps
        self.restart_after = restart_after    # consecutive unanswered requests before the renderer is restarted
        self.stats = {'frames': 0, 'latency_s': [], 'timeouts': 0, 'restarts': 0,
                      'post_failures': 0, 'retried_frames': 0}   # posts that failed; frames that arrived after a retry (no timeout)
        self._fails_seen = 0
        self._silent = 0; self._first = True

    def start(self):
        if self.godot is None:
            raise RuntimeError('Godot 4.7.2 not found (set GODOT=<path to the Godot executable>)')
        w, h = self.size
        args = [self.godot, '--path', str(PROJECT), '--position', '-4000,-4000', '--', f'--url={self.server.url}',
                f'--eye={w}x{h}', '--eye-on-request', '--eye-delivery=2', f'--eye-threads={int(self.threads)}'] + \
            ([f'--eye-fail-posts={self.fail_posts}'] if self.fail_posts else [])
        out = open(self.log, 'a') if self.log else subprocess.DEVNULL
        self._fails_seen = 0                       # the renderer counts its failed posts from its own start
        self._first = True
        self.proc = subprocess.Popen(args, stdout=out, stderr=subprocess.STDOUT, env={**os.environ, **self.extra_env})
        atexit.register(self.stop)                 # the renderer never outlives REI's host
        return self

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def capture(self, tick, timeout=10.0, first_timeout=120.0):
        """The frame of world tick `tick` from REI's eye, as a generic visual observation, or None. Every request is
        logged with its stage times; after `restart_after` unanswered requests in a row the renderer is restarted."""
        t0 = time.perf_counter()
        rid = self.server.eye.request(tick, *self.size)
        f, times = self.server.eye.wait(rid, first_timeout if self._first else timeout)
        dt = time.perf_counter() - t0
        rec = {'id': rid, 'tick': tick, 'size': list(self.size), 'ok': f is not None, 'latency_s': round(dt, 4)}
        if 't_request' in times:
            for k in ('t_handed', 't_frame'):
                if k in times:
                    rec[k.replace('t_', 'ms_to_')] = round((times[k] - times['t_request']) * 1000, 1)
            rec['renderer_ms'] = times.get('stages_ms', {})
        if f is None:
            self.stats['timeouts'] += 1; self._silent += 1
            if self._silent >= self.restart_after:
                rec['restarted'] = True; self.stats['restarts'] += 1; self._silent = 0
                self.stop(); self.start()
        else:
            self._silent = 0; self._first = False
            self.stats['frames'] += 1; self.stats['latency_s'].append(round(dt, 4))
            st = times.get('stages_ms', {}); fails = st.get('g_post_failures', 0)      # so far, also of frames given up
            self.stats['post_failures'] += max(0, fails - self._fails_seen); self._fails_seen = max(self._fails_seen, fails)
            if st.get('g_try', 1) > 1:
                rec['tries'] = st['g_try']; self.stats['retried_frames'] += 1
        if self.frame_log:
            with open(self.frame_log, 'a', encoding='utf-8') as fh:
                fh.write(__import__('json').dumps(rec) + '\n')
        if f is None:
            return None
        return {'kind': 'image', 'source': 'eden-eye', 'id': f['id'], 'timestamp': f['tick'], 'width': f['width'],
                'height': f['height'], 'rgb': f['rgb'], 'hfov_deg': HFOV, 'latency_s': dt}

    def stop(self):
        """Stop the renderer and anything it started (a wrapper's child included)."""
        if self.proc is None:
            return
        try:
            import psutil
            procs = [psutil.Process(self.proc.pid)]
            procs += procs[0].children(recursive=True)
        except Exception:  # noqa: BLE001  (already gone, or psutil missing)
            procs = []
        for p in procs:
            try:
                p.terminate()
            except Exception:  # noqa: BLE001
                pass
        if procs:
            import psutil
            _, alive = psutil.wait_procs(procs, timeout=10)
            for p in alive:
                p.kill()
        elif self.alive():
            self.proc.kill()
