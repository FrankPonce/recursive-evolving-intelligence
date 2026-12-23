"""The world's HTTP API (EDEN side): what renderers draw and how REI's eye camera returns frames.

Endpoints (the original world server's API, explore/eden-w2 tools/eden_world_serve.py, plus the eye protocol):
  GET  /api/landscape  /api/snapshot  /api/events?since=T  /api/status        the authoritative world, for every renderer
  GET  /api/eye/request              (v1) the newest frame request {'id', 'tick', 'w', 'h'} or {}
  GET  /api/eye/next?after=ID&wait=S  (v2) long-poll: the newest request after ID with the snapshot to draw, or {}
  POST /api/eye/frame?id=&tick=&w=&h=  raw RGB8 rows from the eye renderer (top row first)
  GET  /api/eye.png                  the last frame REI consumed, as PNG (her panel)
Spectators (the owner's browser, a desktop Godot window) only read; REI's eye has its own renderer process
(eden/planet/eye.py) with its own lifecycle, so closing every viewer never stops her vision.
"""
import json
import struct
import time
import threading
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def png(rgb, w, h):
    """A PNG (8-bit RGB) from raw rows."""
    raw = b''.join(b'\x00' + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + \
        chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b'')


class EyeChannel:
    """Frame requests from REI's side and frames from the eye renderer, matched by request id, with timestamps.

    Delivery v2 (EDEN-3D item 3a): the renderer long-polls `next` (GET /api/eye/next?after=ID), which blocks until a
    request newer than ID exists and returns it TOGETHER with the snapshot to draw (bodies near REI only), so one round
    trip replaces the 20 ms polling plus a separate 200 KB snapshot request. Every request records, on the server's
    clock (time.perf_counter): t_request (REI asked), t_handed (the renderer took it), t_frame (pixels arrived); the
    renderer adds its own stage times (ms on its clock: received -> snapshot applied -> rendered -> posted)."""

    def __init__(self):
        self.cv = threading.Condition(); self.req = {}; self.frames = {}; self.next_id = 0; self.times = {}
        self.closed = 0                 # requests up to this id are answered or given up: a late or repeated post is not kept
        self.reject = 0                 # test only: refuse this many posts (HTTP 503) as if the server could not take them
        self.refused = []               # (id, reason) of every post not accepted

    def request(self, tick, w, h):
        with self.cv:
            self.next_id += 1; rid = self.next_id
            self.req = {'id': rid, 'tick': tick, 'w': w, 'h': h}
            self.times[rid] = {'id': rid, 'tick': tick, 't_request': time.perf_counter()}
            self.cv.notify_all()
            return rid

    def next(self, after, wait):
        """The newest request with id > after, waiting up to `wait` seconds; {} if none."""
        with self.cv:
            self.cv.wait_for(lambda: self.req.get('id', 0) > after, timeout=wait)
            r = dict(self.req) if self.req.get('id', 0) > after else {}
            if r:
                self.times.setdefault(r['id'], {})['t_handed'] = time.perf_counter()
            return r

    def wait(self, rid, timeout):
        with self.cv:
            self.cv.wait_for(lambda: rid in self.frames, timeout=timeout)
            f = self.frames.pop(rid, None)
            if self.req.get('id') == rid:
                self.req = {}
            self.closed = max(self.closed, rid)
            for old in [k for k in self.frames if k < rid]:        # late frames of abandoned requests
                del self.frames[old]
            return f, self.times.pop(rid, {})

    def put(self, rid, tick, w, h, data, stages=None):
        """Take a posted frame. Returns the HTTP code: 200 accepted (also for a repeat of a frame already taken: its first
        answer may have been lost), 400 a cut-off body, 503 refused by a test. The renderer retries anything but 200."""
        with self.cv:
            if self.reject > 0:
                self.reject -= 1; self.refused.append((rid, 'refused by test')); return 503
            if len(data) != w * h * 3:
                self.refused.append((rid, f'{len(data)} of {w * h * 3} bytes')); return 400
            if rid <= self.closed or rid in self.frames:
                return 200
            self.times.setdefault(rid, {})['t_frame'] = time.perf_counter()
            self.times[rid]['stages_ms'] = stages or {}
            self.frames[rid] = {'id': rid, 'tick': tick, 'width': w, 'height': h, 'rgb': data}
            self.cv.notify_all()
            return 200


def near_snapshot(world, radius_mm=120_000):
    """The snapshot with only the bodies within radius of the agent (what REI's eye can draw), plus the agent."""
    from .core import length, point, sub
    snap = world.snapshot()
    a = world.state['bodies']['agent']; P = point(a['d'])
    keep = {i for i, b in world.state['bodies'].items() if i == 'agent' or length(sub(point(b['d']), P)) <= radius_mm}
    snap['bodies'] = [b for b in snap['bodies'] if b['id'] in keep]
    snap['events'] = []
    return snap


class WorldServer:
    def __init__(self, env_fn, lock, status_fn, port, extra=None, bind='127.0.0.1'):
        self.env_fn, self.lock, self.status_fn, self.extra = env_fn, lock, status_fn, extra
        self.eye = EyeChannel()
        self.consumed = None            # {'png', 'tick', 'id', 'meta'}: the last frame REI's learner consumed
        self.httpd = ThreadingHTTPServer((bind, port), self._handler())
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def start(self):
        self.thread.start(); return self

    def stop(self):
        self.httpd.shutdown()

    @property
    def url(self):
        h, p = self.httpd.server_address[:2]; return f'http://{h}:{p}'

    def _handler(self):
        srv = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def send(self, body, ctype='application/json', code=200):
                data = body if isinstance(body, bytes) else json.dumps(body, default=str).encode()
                self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Cache-Control', 'no-store')
                self.send_header('Content-Length', str(len(data))); self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers(); self.wfile.write(data)

            def query(self):
                q = self.path.split('?', 1)[1] if '?' in self.path else ''
                return dict(kv.split('=', 1) for kv in q.split('&') if '=' in kv)

            def do_GET(self):
                p = self.path.split('?')[0]; q = self.query()
                if p == '/api/eye/request':
                    with srv.eye.cv:
                        return self.send(dict(srv.eye.req))
                if p == '/api/eye/next':                     # delivery v2: long-poll, request + snapshot together
                    r = srv.eye.next(int(q.get('after', 0)), float(q.get('wait', 1.0)))
                    if r:
                        with srv.lock:
                            r['snapshot'] = near_snapshot(srv.env_fn().world)
                    return self.send(r)
                if p == '/api/eye.png':
                    c = srv.consumed
                    return self.send(c['png'], 'image/png') if c else self.send({'error': 'no frame yet'}, code=404)
                if p == '/api/eye.json':
                    c = srv.consumed
                    return self.send({**{k: v for k, v in c.items() if k != 'png'}, 'size': c.get('size')} if c else {})
                with srv.lock:
                    env = srv.env_fn()
                    if p == '/api/landscape':
                        return self.send(env.world.landscape())
                    if p == '/api/snapshot':
                        return self.send(env.world.snapshot())
                    if p == '/api/events':
                        return self.send(env.world.events_since(int(q.get('since', 0))))
                    if p == '/api/status':
                        return self.send(srv.status_fn())
                if srv.extra and srv.extra.get_(self, p):
                    return
                self.send({'error': 'not found'}, code=404)

            def do_POST(self):
                n = int(self.headers.get('Content-Length', 0)); raw = self.rfile.read(n); p = self.path.split('?')[0]
                if p == '/api/eye/frame':
                    q = self.query()
                    stages = {k: int(v) for k, v in q.items() if k.startswith('g_')}   # renderer clock, ms
                    code = srv.eye.put(int(q['id']), int(q['tick']), int(q['w']), int(q['h']), raw, stages)
                    return self.send({'ok': code == 200}, code=code)
                if srv.extra and srv.extra.post_(self, p, raw):
                    return
                self.send({'error': 'not found'}, code=404)
        return H
