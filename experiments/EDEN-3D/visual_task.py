"""EDEN-3D visual lesson (frozen rule: RULE-VISUAL.md). Development.

Two stones with identical structured looks stand in the Grove clearing; one has a painted ring, the other a slash, and
only the ring stone chimes when touched. The marks exist only in images. Per seed a fresh REI:
  warm-up   learns her turn rate (her own scan), lesson narrowed to touching (scripted: the teacher's lesson)
  teaching  K episodes, ring always on the TRAIN side (seeded), start pose jittered; REI chooses which stone to touch from
            her eye frame (vision.py learner: predicted sound + visual novelty), touches it, hears or not, learns
  test      T episodes with the stones SWAPPED (ring on the other side) and fresh identities; the choice is recorded
  covered   a fork of her mind at test time, same test episodes with both marks covered by the same band
A position learner would pick the train side (wrong after the swap); only the marks can lead her to the ring.

    py -3.12 -I experiments/EDEN-3D/visual_task.py OUT_DIR [--seeds 1-12] [--teach 6] [--tests 2] [--size 256]
"""
import json
import random
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from eden.planet.adapter import PlanetEnv  # noqa: E402
from eden.planet.eye import Eye  # noqa: E402
from eden.planet.serve import WorldServer, png  # noqa: E402
from rei import checkpoint, inhabit, lifecycle  # noqa: E402


def episode(life, env, ring_side, paint, jitter, max_acts=120):
    """One lesson episode; returns the visual decision record and the touch outcome."""
    with life.lock:
        ids = env.lesson(ring_side, paint=paint, jitter=jitter)
    life.obs = None; life.mind.activity = None; life.mind.decision = None
    dec = None; out = None
    for _ in range(max_acts):
        life.step()
        a = life.mind.activity or {}
        if a.get('kind') == 'touch' and dec is None:
            dec = dict(life.mind.decision or {})
        if a.get('kind') == 'touch' and a.get('done'):
            out = a.get('result'); break
    ring_id = ids[0] if ring_side == 'left' else ids[1]
    ring_token = env.body._obs.token(ring_id)      # evaluator side: which token is the ring stone
    return {'ring_side': ring_side, 'paint': paint, 'jitter': jitter, 'chosen_ring': dec is not None and dec.get('chosen') == ring_token,
            'decision': dec, 'outcome': out}


def run_seed(seed, teach, tests, size, port, out, eye_holder):
    rng = random.Random(seed)
    train = rng.choice(['left', 'right']); test = 'right' if train == 'left' else 'left'
    env = PlanetEnv(seed=1); lock = threading.RLock()
    store = checkpoint.Store(out / f'seed{seed}' / 'lineage')
    mind = inhabit.Mind(); mind.rng = random.Random(seed); mind.menu = ('touch', 'scan')   # scripted: a touching lesson
    srv = WorldServer(lambda: env, lock, lambda: {'agent': 'REI'}, port).start()
    consumed = []
    def sink(fr, dec): consumed.append((fr, dec))
    eye = Eye(srv, size=(size, size), log=str(out / f'seed{seed}' / 'eye.log')).start(); eye_holder.append(eye)
    life = lifecycle.Life.start(store, 'canonical', env, mind, every=10_000)
    life.eye, life.frame_sink = eye, sink
    life.lock = lock
    rows = []
    try:
        with mind.context():
            with life.lock:
                env.lesson(train, jitter=(0, 0, 0))
            life.obs = None
            while mind.turn_rate() is None:                       # warm-up: her own scan teaches the turn rate
                life.step()
            for k in range(teach):
                j = (rng.randint(-400, 400), rng.randint(-400, 400), rng.randint(-4, 4))
                rows.append({'phase': 'teach', 'k': k, **episode(life, env, train, 'marks', j)})
            life.checkpoint()                                      # her visual knowledge, saved before the test
            state = json.loads(json.dumps(mind.to_state()))        # frozen copy: every fork starts from it
            tj = [(rng.randint(-400, 400), rng.randint(-400, 400), rng.randint(-4, 4)) for _ in range(tests)]
            for k in range(tests):
                life.mind = inhabit.Mind.from_state(state)
                rows.append({'phase': 'test', 'k': k, **episode(life, env, test, 'marks', tj[k])})
            for k in range(tests):                                 # the causal fork: same mind, marks covered
                life.mind = inhabit.Mind.from_state(state)
                rows.append({'phase': 'covered', 'k': k, **episode(life, env, test, 'cover', tj[k])})
        got = store.load('canonical')
        restored = inhabit.Mind.from_state(got[1]['mind'])
        persisted = len(restored.vision.memories) == len(inhabit.Mind.from_state(state).vision.memories) > 0
    finally:
        life.close(); eye.stop(); srv.stop()
    for k, (fr, dec) in enumerate(consumed[-2 * tests:]):         # the frames her test decisions consumed
        (out / f'seed{seed}' / f'consumed_{k}_tick{fr["timestamp"]}.png').write_bytes(png(fr['rgb'], fr['width'], fr['height']))
    return {'seed': seed, 'train_side': train, 'rows': rows, 'vision_persisted_in_checkpoint': persisted,
            'eye': {'frames': eye.stats['frames'], 'timeouts': eye.stats['timeouts'],
                    'latency_median_s': sorted(eye.stats['latency_s'])[len(eye.stats['latency_s']) // 2] if eye.stats['latency_s'] else None},
            'vision_cpu_s': round(mind.vision_cpu, 3), 'life_cpu_s': round(life.cpu_used, 2)}


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    arg = lambda k, v: type(v)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else v  # noqa: E731
    lo, hi = (int(x) for x in arg('--seeds', '1-12').split('-'))
    teach, tests, size = arg('--teach', 6), arg('--tests', 2), arg('--size', 256)
    res = []
    for seed in range(lo, hi + 1):
        (out / f'seed{seed}').mkdir(exist_ok=True); t0 = time.time(); eyes = []
        try:
            r = run_seed(seed, teach, tests, size, 8800 + seed % 100, out, eyes)
        except Exception as e:  # noqa: BLE001
            r = {'seed': seed, 'error': repr(e)}
        r['wall_s'] = round(time.time() - t0, 1); res.append(r)
        brief = {k: v for k, v in r.items() if k != 'rows'}
        brief['choices'] = [(x['phase'], x['chosen_ring'], x['outcome']) for x in r.get('rows', [])]
        print(json.dumps(brief, default=str), flush=True)
    def count(ph): return sum(x['chosen_ring'] for r in res for x in r.get('rows', []) if x['phase'] == ph), \
        sum(1 for r in res for x in r.get('rows', []) if x['phase'] == ph)
    summary = {'test': count('test'), 'covered': count('covered'), 'teach': count('teach'),
               'errors': [r['seed'] for r in res if 'error' in r],
               'persisted': all(r.get('vision_persisted_in_checkpoint') for r in res if 'error' not in r), 'seeds': res}
    (out / 'visual_task.json').write_text(json.dumps(summary, indent=1, default=str), encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'seeds'}))


if __name__ == '__main__':
    main()
