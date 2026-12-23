"""EDEN-3D item 3b/3c: the balanced visual lesson and the closer look (rule: PLAN-LESSON2.md). Development.

Teaching: 8 episodes with ONE stone each: ring and slash equally often, each on both sides equally often (seeded order),
so neither the side nor the overall rate predicts the chime. The ring stone chimes when touched, the slash one is silent.
Test: 4 trials per seed with both stones, fresh identities, ring on each side twice, once near and once far. Every trial
is run by forks of the same taught mind:
  own      she decides herself whether a closer look is worth it        never / always   the same trial without / with one
  covered  as own, both marks hidden under the same band (the causal check)
A fork never learns from another fork. Recorded per trial: first and closer views, predictions, choice, acts, frames.

    py -3.12 -I experiments/EDEN-3D/visual_task2.py OUT_DIR --seeds 1-12 --size 256 [--eye godot|sketch] [--port 9000]
--eye sketch (numpy, stones only) exercises the code without Godot; its numbers mean nothing.
"""
import json
import random
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(1, str(Path(__file__).resolve().parent))

from eden.planet.adapter import PlanetEnv  # noqa: E402
from eden.planet.eye import Eye  # noqa: E402
from eden.planet.serve import WorldServer, png  # noqa: E402
from rei import checkpoint, inhabit, lifecycle  # noqa: E402

FAR = 1_200                       # mm further back in the far trials
ARMS = ('own', 'never', 'always', 'covered')


def episode(life, env, max_acts=150, **lesson):
    with life.lock:
        ids = env.lesson(**lesson)
        life.obs = env.observe()                      # she stands before the stones: the scene is there at once
    life.mind.activity = None; life.mind.decision = None; life.mind.look = None
    ring_side, only = lesson['ring_side'], lesson.get('only')
    ring = None if only == 'slash' else env.body._obs.token(ids[0] if only else ids[0 if ring_side == 'left' else 1])
    f0, dec, res, acts = life.frames, None, None, 0
    for acts in range(1, max_acts + 1):
        life.step(); a = life.mind.activity or {}
        if a.get('kind') == 'touch':
            dec = dec or dict(life.mind.decision or {})
            if a.get('done'):
                res = a['result']; break
    return {**lesson, 'ring_token': ring, 'chosen_ring': bool(dec) and dec.get('chosen') == ring, 'decision': dec,
            'outcome': res, 'acts': acts, 'frames': life.frames - f0}


def run_seed(seed, size, out, kind, port):
    rng = random.Random(seed); env = PlanetEnv(seed=1); lock = threading.RLock()
    store = checkpoint.Store(out / 'lineage'); srv = None
    if kind == 'godot':
        srv = WorldServer(lambda: env, lock, lambda: {'agent': 'REI'}, port).start()
        eye = Eye(srv, size=(size, size), log=str(out / 'eye.log'), frame_log=str(out / 'frames.jsonl')).start()
    else:
        from sketch_eye import SketchEye
        eye = SketchEye(env, (size, size))
    mind = inhabit.Mind(); mind.rng = random.Random(seed); mind.menu = ('touch', 'look', 'scan')   # scripted: a touching lesson
    keep = []
    life = lifecycle.Life.start(store, 'canonical', env, mind, every=10_000)
    life.lock, life.eye, life.frame_sink = lock, eye, lambda fr, dec: keep.append((fr, dec))
    jit = lambda: (rng.randint(-400, 400), rng.randint(-300, 300), rng.randint(-4, 4))  # noqa: E731
    teach, tests = [], []
    try:
        with mind.context():
            life.obs = env.observe()
            while mind.turn_rate() is None:
                life.step()
            plan = [(m, side) for m in ('ring', 'slash') for side in ('left', 'right')] * 2; rng.shuffle(plan)
            for m, side in plan:
                rs = side if m == 'ring' else ('right' if side == 'left' else 'left')
                teach.append({'mark': m, 'side': side, **episode(life, env, ring_side=rs, only=m, jitter=jit())})
            life.checkpoint()
            taught = json.loads(json.dumps(store.load('canonical')[1]['mind']))      # her mind as the checkpoint holds it
            memories = len(inhabit.Mind.from_state(taught).vision.memories)
            trials = [(side, back) for side in ('left', 'right') for back in (0, FAR)]; rng.shuffle(trials)
            for k, (side, back) in enumerate(trials):
                j = jit()
                for arm in ARMS:
                    life.mind = inhabit.Mind.from_state(taught)
                    life.mind.look_policy = 'own' if arm == 'covered' else arm; n0 = len(keep)
                    r = episode(life, env, ring_side=side, back=back, jitter=j, paint='cover' if arm == 'covered' else 'marks')
                    tests.append({'trial': k, 'arm': arm, **r})
                    if arm in ('own', 'covered') and len(keep) > n0:
                        fr = keep[-1][0]; (out / f'trial{k}_{arm}.png').write_bytes(png(fr['rgb'], fr['width'], fr['height']))
    finally:
        life.close(); eye.stop()
        if srv:
            srv.stop()
    return {'seed': seed, 'teach': teach, 'tests': tests, 'memories_in_checkpoint': memories, 'eye': {**eye.stats, 'latency_s': None},
            'latency_ms': [round(1000 * x) for x in eye.stats['latency_s']]}


def summarize(res):
    good = [r for r in res if 'error' not in r]
    T = {arm: [t for r in good for t in r['tests'] if t['arm'] == arm] for arm in ARMS}
    n = len(T['own']); right = {a: sum(t['chosen_ring'] for t in T[a]) for a in ARMS}
    acts = {a: sum(t['acts'] for t in T[a]) for a in ARMS}
    looked = [bool((t['decision'] or {}).get('look')) for t in T['own']]
    gain = [int(a['chosen_ring']) - int(v['chosen_ring']) for a, v in zip(T['always'], T['never'])]    # per trial, own or not
    on = [g for g, l in zip(gain, looked) if l]; off = [g for g, l in zip(gain, looked) if not l]
    mean = lambda x: round(sum(x) / len(x), 3) if x else None  # noqa: E731
    lat = sorted(x for r in good for x in r['latency_ms'])
    return {'trials': n, 'ring_chosen': right, 'acts': acts, 'right_per_100_acts': {a: round(100 * right[a] / max(1, acts[a]), 2) for a in ARMS},
            'looks': sum(looked), 'look_gain_where_she_looked': mean(on), 'look_gain_where_she_did_not': mean(off), 'net_gain_of_her_looks': sum(on),
            'by_distance': {d: {a: sum(t['chosen_ring'] for t in T[a] if t['back'] == b) for a in ARMS} for d, b in (('near', 0), ('far', FAR))},
            'teach_sounds_silences': [sum(t['outcome'] == o for r in good for t in r['teach']) for o in ('sound', 'silence')],
            'undecided': sum(t['decision'] is None for a in ARMS for t in T[a]), 'timeouts': sum(r['eye']['timeouts'] for r in good),
            'restarts': sum(r['eye']['restarts'] for r in good), 'latency_ms_p50_p90': [lat[len(lat) // 2], lat[int(len(lat) * .9)]] if lat else None,
            'memories_in_every_checkpoint': all(r['memories_in_checkpoint'] >= 8 for r in good), 'errors': [r['seed'] for r in res if 'error' in r]}


def judge(s):
    """The frozen rule of PLAN-LESSON2.md, for the full 48 trials."""
    r, n = s['ring_chosen'], s['trials']; v = {
        'R1_marks': r['own'] >= 33, 'R2_covered': 17 <= r['covered'] <= 31 and r['own'] - r['covered'] >= 8,
        'R3_look': 5 <= s['looks'] <= 43 and s['net_gain_of_her_looks'] >= 3 and
        (s['look_gain_where_she_looked'] or 0) > (s['look_gain_where_she_did_not'] or 0) and
        s['right_per_100_acts']['own'] >= s['right_per_100_acts']['always'],
        'R4_integrity': n == 48 and not s['errors'] and s['undecided'] == 0 and s['timeouts'] == 0 and
        s['memories_in_every_checkpoint'] and s['teach_sounds_silences'] == [48, 48]}
    return v


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d  # noqa: E731
    if '--merge' in sys.argv:                                  # combine the per-seed files of parallel runs
        res = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(out.glob('seed*/seed.json'))]
    else:
        lo, hi = (int(x) for x in arg('--seeds', '1-12').split('-')); res = []
        for seed in range(lo, hi + 1):
            d = out / f'seed{seed}'; d.mkdir(exist_ok=True); t0 = time.time()
            try:
                r = run_seed(seed, int(arg('--size', '256')), d, arg('--eye', 'godot'), int(arg('--port', '9000')) + seed)
            except Exception as e:  # noqa: BLE001
                r = {'seed': seed, 'error': repr(e)}
            r['wall_s'] = round(time.time() - t0, 1); res.append(r)
            (d / 'seed.json').write_text(json.dumps(r, default=str), encoding='utf-8')
            print(json.dumps({'seed': seed, 'wall_s': r['wall_s'], 'error': r.get('error'),
                              **{a: [int(t['chosen_ring']) for t in r.get('tests', []) if t['arm'] == a] for a in ARMS}}), flush=True)
    s = summarize(res); s['rule'] = judge(s)
    (out / 'summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8'); print(json.dumps(s))


if __name__ == '__main__':
    main()
