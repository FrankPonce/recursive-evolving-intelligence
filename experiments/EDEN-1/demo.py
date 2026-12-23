"""EDEN-1 P0 acceptance demo (development). REI in the original Ex Nihilo continuous world (eden/planet).

Scripted (owner) events, marked 'scripted' in the trace: (1) at the start an unfamiliar object is placed at the pond's
edge; (2) only with --screen: once REI walks towards it and is within 6 m, a screen (another unfamiliar, static object)
is placed 2 m ahead of REI on the line to the object. Without it, occlusion comes from the world's own columns and walls. Everything else is REI's: what it looks at, what it investigates, its beliefs about
unseen objects, re-finding the object, and the push rule it acquires.

    py -3.12 -I experiments/EDEN-1/demo.py OUT_DIR [--acts 400] [--seed 1] [--screen]
"""
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from eden.planet.adapter import PlanetEnv  # noqa: E402
from rei import inhabit, worldmodel as WM  # noqa: E402


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    acts = int(sys.argv[sys.argv.index('--acts') + 1]) if '--acts' in sys.argv else 400
    seed = int(sys.argv[sys.argv.index('--seed') + 1]) if '--seed' in sys.argv else 1
    env = PlanetEnv(seed=seed); mind = inhabit.Mind(); trace = []; t0 = time.time()
    torus = env.place('novel_torus', east=0, north=2600, near='pond')
    trace.append({'by': 'scripted', 'kind': 'OWNER_PLACED', 'tick': env.world.state['tick'], 'outputs': {'kind': 'novel_torus', 'where': 'pond edge'}})
    screen = None
    with WM.learning_context():
        obs = env.observe()
        for k in range(acts):
            verb, args, by = mind.step(obs)
            for e in mind.journal:
                trace.append(e)
            mind.journal.clear()
            trace.append({'by': by, 'kind': 'ACT', 'tick': obs['tick'], 'verb': verb, 'args': args,
                          'activity': (mind.activity or {}).get('kind'), 'target': (mind.activity or {}).get('target')})
            obs = env.act(verb, **args)
            sp = env.spectator(); a = sp['agent']['en']
            tb = next(b for b in sp['bodies'] if b['id'] == torus)
            d = math.dist(a, tb['en'])
            target_is_torus = (mind.activity or {}).get('target') and mind.objects.get(mind.activity['target'], {}).get('look', {}).get('shape') == 'torus'
            if '--screen' in sys.argv and screen is None and target_is_torus and d < 6000:
                u = [(tb['en'][0] - a[0]) / d, (tb['en'][1] - a[1]) / d]
                p = [a[0] + 2000 * u[0], a[1] + 2000 * u[1]]
                screen = env.place('novel_pillar', east=round(p[0]), north=round(p[1]), near='home')
                trace.append({'by': 'scripted', 'kind': 'OWNER_PLACED', 'tick': env.world.state['tick'],
                              'outputs': {'kind': 'novel_pillar', 'where': '2 m ahead of REI on the line to the torus'}})
    res = {'acts': acts, 'seed': seed, 'wall_s': round(time.time() - t0, 1), 'stats': mind.stats, 'rules': mind.rules(),
           'world_hash': env.state_hash()}
    (out / 'trace.jsonl').write_text(''.join(json.dumps(e, default=str) + '\n' for e in trace), encoding='utf-8')
    (out / 'result.json').write_text(json.dumps(res, indent=1, default=str), encoding='utf-8')
    for e in trace:
        if e['kind'] != 'ACT':
            print(e.get('tick'), e['by'], e['kind'], e.get('mechanism', ''), json.dumps(e.get('outputs', {}), default=str)[:230])
    print(json.dumps(res, default=str))


if __name__ == '__main__':
    main()
