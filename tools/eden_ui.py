"""EDEN: REI lives in the original Ex Nihilo world; this local process is her host and serves the views.

    py -3.12 tools/eden_ui.py [--dir state/eden1] [--port 8770] [--cpu 0.25] [--fresh] [--seed 1] [--eye 256]
The main experience is the 3D planet, drawn from the live world:
    desktop   Godot_v4.7.2-stable_win64.exe --path eden/planet3d -- --url=http://127.0.0.1:8770
    browser   http://127.0.0.1:8770/3d/   (after one build: py -3.12 tools/eden3d_export.py ...)
    keys      C free / follow camera, F find REI, V through REI's eyes, right mouse look, WASD QE fly
Beside it:
    http://127.0.0.1:8770/       the owner's page: minimap, REI's activity, why, hypotheses, journal, place objects
    http://127.0.0.1:8770/rei    REI's inspector: her senses and beliefs, and the exact frame her learner consumed
--eye N starts REI's own sensory renderer (eden/planet/eye.py, N x N pixels, event-driven: a frame at each decision).
It belongs to her life, not to any viewer: closing every page or 3D window never stops her vision.
The life runs in a background thread under a CPU budget and checkpoints into --dir (single writer: this process).
REI's state lives in state/ (git-ignored; not under lineages/, which holds verbatim imports checked by the provenance tool).
"""
import argparse
import json
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from eden.planet.adapter import UNFAMILIAR, PlanetEnv  # noqa: E402
from eden.planet.serve import WorldServer, png  # noqa: E402
from rei import checkpoint, inhabit, lifecycle  # noqa: E402

PAGES = Path(__file__).resolve().parent / 'eden_ui'
WEB = ROOT / 'eden' / 'planet3d' / 'web'
PLACEABLE = sorted(UNFAMILIAR) + ['box', 'ball', 'crate', 'rock_high', 'column']
TYPES = {'.html': 'text/html', '.js': 'application/javascript', '.wasm': 'application/wasm',
         '.pck': 'application/octet-stream', '.png': 'image/png', '.ico': 'image/x-icon'}


class Pages:
    """The owner's page, REI's inspector, the 3D web export and their JSON (read-only, except owner commands)."""

    def __init__(self, life):
        self.life = life

    def get_(self, h, p):
        life = self.life
        if p == '/':
            h.send((PAGES / 'owner.html').read_bytes(), 'text/html; charset=utf-8'); return True
        if p == '/rei':
            h.send((PAGES / 'rei.html').read_bytes(), 'text/html; charset=utf-8'); return True
        if p == '/3d' or p.startswith('/3d/'):
            rel = p[len('/3d'):].lstrip('/') or 'index.html'
            f = (WEB / rel).resolve()
            if WEB.resolve() not in f.parents or not f.is_file():
                h.send({'error': 'web export not built: py -3.12 tools/eden3d_export.py --godot ... --templates ...'}, code=404)
            else:
                h.send(f.read_bytes(), TYPES.get(f.suffix, 'application/octet-stream'))
            return True
        if p == '/api/state':
            with life.lock:
                h.send({'status': life.status(), 'map': life.env.spectator(), 'mind': life.mind.summary(), 'placeable': PLACEABLE})
            return True
        if p == '/api/journal':
            since = int(h.query().get('since', 0))
            with life.lock:
                h.send([e for e in life.recent if e['seq'] > since and e.get('kind') != 'ACT'][-120:])
            return True
        if p == '/api/obs':
            with life.lock:
                h.send({'obs': {k: v for k, v in (life.obs or {}).items() if k != 'vision'}, 'beliefs': life.mind.summary()['beliefs']})
            return True
        return False

    def post_(self, h, p, raw):
        if p == '/api/place':
            body = json.loads(raw or b'{}'); kind = body.get('kind')
            if kind not in PLACEABLE:
                h.send({'error': 'kind'}); return True
            self.life.commands.put({'cmd': 'place', 'args': {'kind': kind, 'east': int(body.get('east', 0)),
                                                             'north': int(body.get('north', 0)), 'near': body.get('near', 'pond')}})
            h.send({'queued': True}); return True
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default=str(ROOT / 'state' / 'eden1')); ap.add_argument('--port', type=int, default=8770)
    ap.add_argument('--cpu', type=float, default=0.25); ap.add_argument('--fresh', action='store_true')
    ap.add_argument('--seed', type=int, default=1); ap.add_argument('--lineage', default='canonical')
    ap.add_argument('--eye', type=int, default=0, help='REI eye camera size (N x N); 0 = no vision')
    a = ap.parse_args()
    store = checkpoint.Store(a.dir)
    if a.fresh or store.load(a.lineage) is None:
        life = lifecycle.Life.start(store, a.lineage, PlanetEnv(seed=a.seed), inhabit.Mind())
    else:
        life = lifecycle.Life.resume(store, a.lineage, PlanetEnv, inhabit.Mind)
    srv = WorldServer(lambda: life.env, life.lock, lambda: {'agent': 'REI (body agent)', 'tick': life.env.world.state['tick'],
                                                            'activity': life.status()['activity'], 'acts': life.acts},
                      a.port, extra=Pages(life)).start()
    eye = None
    if a.eye:
        from eden.planet.eye import Eye
        eye = Eye(srv, size=(a.eye, a.eye), log=str(Path(a.dir) / 'eye.log')).start()
        life.eye = eye
        life.frame_sink = lambda fr, dec: setattr(srv, 'consumed', {'png': png(fr['rgb'], fr['width'], fr['height']),
                                                                    'tick': fr['timestamp'], 'id': fr['id'], 'decision': dec,
                                                                    'latency_s': round(fr['latency_s'], 3), 'size': fr['width']})
    t = threading.Thread(target=life.run, kwargs={'cpu': a.cpu}, daemon=True); t.start()
    print(f'EDEN: owner page {srv.url}/  REI inspector {srv.url}/rei  3D {srv.url}/3d/  (lineage {a.dir}/{a.lineage};'
          f' eye {"%dx%d" % (a.eye, a.eye) if a.eye else "off"})', flush=True)
    try:
        t.join()
    except KeyboardInterrupt:
        pass
    finally:
        life.stop.set(); t.join(timeout=30); life.close()
        if eye:
            eye.stop()
        srv.stop()


if __name__ == '__main__':
    main()
