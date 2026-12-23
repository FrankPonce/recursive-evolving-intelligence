"""EDEN-3D lesson 3: does a closer look pay when the mark cannot be read from where she stands? (PLAN-LESSON3.md)

Same stones, learner and look decision as lesson 2 (visual_task2.py, unchanged). A small frame makes the marks hard to
read from the far start (about 5.2 m) and easy from the near one (about 3.3 m). Teaching: 8 balanced single stones, 4
from each distance. Test: per seed 4 far and 4 near two-stone trials, ring twice per side at each distance; she is not told
which is which. Forks of the taught mind run every trial: own, never, always, covered.

    py -3.12 -I experiments/EDEN-3D/visual_task3.py OUT_DIR --seeds 21-44 --size N [--check] [--eye godot|sketch] [--port P]
    py -3.12 -I experiments/EDEN-3D/visual_task3.py OUT_DIR --merge [--check]
--check is the difficulty check: it runs the never arm only, so it cannot show whether looking helps.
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
from visual_task2 import episode  # noqa: E402

BACK = {'far': 1_200, 'near': -700}     # mm: about 5.2 m and 3.3 m; twice as close keeps both stones in view
ARMS = ('own', 'never', 'always', 'covered')


def run_seed(seed, size, out, kind, port, arms):
    rng = random.Random(seed); env = PlanetEnv(seed=1); lock = threading.RLock()
    store = checkpoint.Store(out / 'lineage'); srv = None
    if kind == 'godot':
        srv = WorldServer(lambda: env, lock, lambda: {'agent': 'REI'}, port).start()
        eye = Eye(srv, size=(size, size), log=str(out / 'eye.log'), frame_log=str(out / 'frames.jsonl')).start()
    else:
        from sketch_eye import SketchEye
        eye = SketchEye(env, (size, size))
    mind = inhabit.Mind(); mind.rng = random.Random(seed); mind.menu = ('touch', 'look', 'scan')
    keep = []
    life = lifecycle.Life.start(store, 'canonical', env, mind, every=10_000)
    life.lock, life.eye, life.frame_sink = lock, eye, lambda fr, dec: keep.append(fr)
    jit = lambda: (rng.randint(-300, 300), rng.randint(-200, 200), rng.randint(-4, 4))  # noqa: E731
    teach, tests = [], []
    try:
        with mind.context():
            life.obs = env.observe()
            while mind.turn_rate() is None:
                life.step()
            plan = [(m, side, d) for m in ('ring', 'slash') for side in ('left', 'right') for d in BACK]; rng.shuffle(plan)
            for m, side, d in plan:
                rs = side if m == 'ring' else ('right' if side == 'left' else 'left')
                teach.append({'stone': m, 'side': side, 'distance': d,
                              **episode(life, env, ring_side=rs, only=m, jitter=jit(), back=BACK[d])})
            life.checkpoint()
            taught = json.loads(json.dumps(store.load('canonical')[1]['mind']))
            memories = len(inhabit.Mind.from_state(taught).vision.memories)
            trials = [(side, d) for side in ('left', 'right') for d in BACK] * 2; rng.shuffle(trials)
            for k, (side, d) in enumerate(trials):
                j = jit()
                for arm in arms:
                    life.mind = inhabit.Mind.from_state(taught)
                    life.mind.look_policy = 'own' if arm == 'covered' else arm; n0 = len(keep)
                    r = episode(life, env, ring_side=side, back=BACK[d], jitter=j, paint='cover' if arm == 'covered' else 'marks')
                    tests.append({'trial': k, 'arm': arm, 'distance': d, **r})
                    if arm != 'covered' and k < 4 and len(keep) > n0:
                        fr = keep[-1]; (out / f'trial{k}_{d}_{arm}.png').write_bytes(png(fr['rgb'], fr['width'], fr['height']))
    finally:
        life.close(); eye.stop()
        if srv:
            srv.stop()
    return {'seed': seed, 'teach': teach, 'tests': tests, 'memories_in_checkpoint': memories, 'eye': {**eye.stats, 'latency_s': None},
            'latency_ms': [round(1000 * x) for x in eye.stats['latency_s']]}


def summarize(res, arms):
    good = [r for r in res if 'error' not in r]
    T = {a: [(r['seed'], t) for r in good for t in r['tests'] if t['arm'] == a] for a in arms}
    cnt = lambda a, d=None: sum(t['chosen_ring'] for _, t in T[a] if d in (None, t['distance']))  # noqa: E731
    lat = sorted(x for r in good for x in r['latency_ms'])
    s = {'seeds': len(good), 'trials_per_distance': len(T[arms[0]]) // 2,
         'ring_chosen': {a: {'far': cnt(a, 'far'), 'near': cnt(a, 'near')} for a in arms},
         'acts': {a: sum(t['acts'] for _, t in T[a]) for a in arms},
         'undecided': sum(not t['decision'] or t['outcome'] not in ('sound', 'silence') for a in arms for _, t in T[a]),
         'teach_sounds_silences': [sum(t['outcome'] == o for r in good for t in r['teach']) for o in ('sound', 'silence')],
         'timeouts': sum(r['eye']['timeouts'] for r in good), 'restarts': sum(r['eye']['restarts'] for r in good),
         'retried_frames': sum(r['eye'].get('retried_frames', 0) for r in good), 'post_failures': sum(r['eye'].get('post_failures', 0) for r in good),
         'latency_ms_p50_p90': [lat[len(lat) // 2], lat[int(len(lat) * .9)]] if lat else None,
         'memories_in_every_checkpoint': all(r['memories_in_checkpoint'] >= 8 for r in good),
         'errors': [r['seed'] for r in res if 'error' in r]}
    clean = not s['errors'] and s['undecided'] == 0 and s['timeouts'] == 0 and s['memories_in_every_checkpoint'] and \
        s['teach_sounds_silences'] == [4 * len(good)] * 2
    n = s['trials_per_distance']
    if arms == ('never',):
        far, near = s['ring_chosen']['never']['far'] / max(1, n), s['ring_chosen']['never']['near'] / max(1, n)
        return {**s, 'usable': clean and n == 32 and 0.60 <= far <= 0.85 and near >= 0.85}
    # what a look would change in each trial, and where she looked
    gain = [int(a['chosen_ring']) - int(v['chosen_ring']) for (_, a), (_, v) in zip(T['always'], T['never'])]
    looked = [bool((t['decision'] or {}).get('look')) for _, t in T['own']]; seeds = [x for x, _ in T['own']]
    dist = [t['distance'] for _, t in T['own']]; rnd = random.Random(0); N = 20_000
    # L1: own minus never on the far trials, sign flips of whole seeds (trials of one seed share a taught mind)
    per = [sum(int(o['chosen_ring']) - int(v['chosen_ring']) for (x, o), (_, v) in zip(T['own'], T['never'])
               if x == sd and o['distance'] == 'far') for sd in sorted(set(seeds))]
    far_gain = sum(per); p1 = (1 + sum(sum(g if rnd.random() < .5 else -g for g in per) >= far_gain for _ in range(N))) / (N + 1)
    # L2: the same number of looks placed at random within each seed
    def paid(lk, keep=lambda i: True): return sum(g for i, (g, x) in enumerate(zip(gain, lk)) if x and keep(i))
    groups = [[i for i, x in enumerate(seeds) if x == sd] for sd in sorted(set(seeds))]
    def shuffled():
        out = looked[:]
        for g in groups:
            v = [looked[i] for i in g]; rnd.shuffle(v)
            for i, x in zip(g, v):
                out[i] = x
        return out
    got = paid(looked); draws = [paid(shuffled()) for _ in range(N)]; p2 = (1 + sum(d >= got for d in draws)) / (N + 1)
    is_far = lambda i: dist[i] == 'far'  # noqa: E731
    looks = {d: sum(x for x, y in zip(looked, dist) if y == d) for d in BACK}
    per100 = {a: round(100 * (cnt(a)) / max(1, s['acts'][a]), 3) for a in arms}
    s.update(looks=looks, far_gain_own_minus_never=far_gain, p_far_gain=round(p1, 5), gain_of_her_looks=got,
             gain_of_random_looks=round(sum(draws) / N, 2), p_placement=round(p2, 5), right_per_100_acts=per100,
             far_only={'gain_per_look_where_she_looked': paid(looked, is_far) / max(1, looks['far']),
                       'gain_per_look_where_she_did_not': paid([not x for x in looked], is_far) / max(1, n - looks['far'])})
    cov = cnt('covered'); s['rule'] = {
        'L1_looks_help': far_gain >= 8 and p1 < 0.05, 'L2_spent_where_it_pays': got > 0 and p2 < 0.05,
        'L3_not_wasted': looks['near'] < n / 2 and per100['own'] >= per100['always'],
        'L4_covered': 0.40 <= cov / (2 * n) <= 0.60 and cnt('own') - cov >= 0.20 * 2 * n, 'L5_integrity': clean and n == 96}
    return s


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d  # noqa: E731
    arms = ('never',) if '--check' in sys.argv else ARMS
    if '--merge' in sys.argv:
        res = sorted((json.loads(p.read_text(encoding='utf-8')) for p in out.glob('seed*/seed.json')), key=lambda r: r['seed'])
    else:
        lo, hi = (int(x) for x in arg('--seeds', '21-44').split('-')); res = []
        for seed in range(lo, hi + 1):
            d = out / f'seed{seed}'; d.mkdir(exist_ok=True); t0 = time.time()
            try:
                r = run_seed(seed, int(arg('--size', '0')), d, arg('--eye', 'godot'), int(arg('--port', '9000')) + seed, arms)
            except Exception as e:  # noqa: BLE001
                r = {'seed': seed, 'error': repr(e)}
            r['wall_s'] = round(time.time() - t0, 1); res.append(r)
            (d / 'seed.json').write_text(json.dumps(r, default=str), encoding='utf-8')
            print(json.dumps({'seed': seed, 'wall_s': r['wall_s'], 'error': r.get('error')}), flush=True)
    s = summarize(res, arms)
    (out / 'summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8'); print(json.dumps(s))


if __name__ == '__main__':
    main()
