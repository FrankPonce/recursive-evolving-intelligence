"""LIQUID-1 observation streams in EDEN-1's egocentric object percept schema.

A frame is what REI receives after an act, plus the act that led to it (REI's own previous action):
    {'tick': int, 'self': {'speed': [fwd, right]}, 'seen': [{'id', 'at': [fwd, right, up], 'radius'}], 'act': [verb, args]}
Positions are mm relative to the eye along the gaze (forward, right), exactly as rei/inhabit.py consumes them.

Two sources:
  planet_stream(seed, acts)  EDEN-1's planet (eden/planet: the original Ex Nihilo world), driven by REI's own EDEN-1 mind
                             (rei/inhabit.Mind: scan / investigate / approach / push). Real occlusions by terrain and
                             bodies; objects are almost all static.
  kinematic_stream(seed, ...) a controlled 2D world emitting the same schema: static and moving objects (constant
                             velocity, turning, bouncing), occlusion by nearer bodies, a 60-degree field of view, regular or
                             irregular observation intervals, and proprioception with a per-episode bias and noise (so
                             integrating self-motion accumulates error). The world's state never reaches the frames.
Layouts: the seed decides the layout; train / validation / test use disjoint seed ranges (unfamiliar layouts).
"""
from __future__ import annotations

import math
import random

FOV = math.radians(60)
VIEW = 40_000
TURN_RATE = 2 * math.pi / 64          # radians per turn step in the kinematic world (unknown to the learner)


# ---- the kinematic world -------------------------------------------------------------------------------------------------
def kinematic_stream(seed, frames=200, irregular=False, moving_share=0.3, n_objects=(18, 34), proprio_bias=(0.85, 1.15),
                     arena=12_000):
    r = random.Random(f'liquid-kin-{seed}')
    ax, ay, ah = 0.0, 0.0, r.uniform(-math.pi, math.pi)
    bias = r.uniform(*proprio_bias)                      # proprioception reports speed * bias (+ noise)
    objs = []
    for i in range(r.randint(*n_objects)):
        rad = r.choice([150, 250, 400, 600, 900])
        kind = 'static'
        if r.random() < moving_share:
            kind = r.choice(['linear', 'turning', 'bouncing'])
        ang, dist = r.uniform(-math.pi, math.pi), r.uniform(2_000, arena)
        o = {'id': f'k{seed}-{i}', 'x': ax + dist * math.cos(ang), 'y': ay + dist * math.sin(ang), 'radius': rad,
             'kind': kind, 'v': r.uniform(40, 250) if kind != 'static' else 0.0, 'h': r.uniform(-math.pi, math.pi),
             'w': r.uniform(-0.06, 0.06) if kind == 'turning' else 0.0}
        objs.append(o)
    out, tick, act = [], 0, ['wait', {}]
    speed_f = 0.0
    for _ in range(frames):
        dt = r.choice([1, 1, 2, 3, 5, 8]) if irregular else 1
        # REI-like behavior: bouts of turning, walking and waiting
        u = r.random()
        if u < 0.35:
            act = ['turn', {'steps': r.choice([-4, -2, -1, 1, 2, 4])}]
        elif u < 0.85:
            act = ['move', {'fwd': 1}]
        else:
            act = ['wait', {}]
        for _s in range(dt):
            tick += 1
            if act[0] == 'turn':
                ah += TURN_RATE * act[1]['steps'] / dt
                speed_f = 0.0
            elif act[0] == 'move':
                speed_f = 300.0
                nx, ny = ax + speed_f * math.cos(ah), ay + speed_f * math.sin(ah)
                if math.hypot(nx, ny) < arena * 1.2:
                    ax, ay = nx, ny
                else:
                    ah += math.pi / 2
            else:
                speed_f = 0.0
            for o in objs:
                if o['kind'] == 'static':
                    continue
                o['h'] += o['w']
                o['x'] += o['v'] * math.cos(o['h']); o['y'] += o['v'] * math.sin(o['h'])
                if o['kind'] == 'bouncing' and math.hypot(o['x'], o['y']) > arena:
                    o['h'] += math.pi
                elif math.hypot(o['x'], o['y']) > arena * 1.5:
                    o['h'] += math.pi
        rel = []
        ch, sh = math.cos(ah), math.sin(ah)
        for o in objs:
            dx, dy = o['x'] - ax, o['y'] - ay
            f, rt = dx * ch + dy * sh, dx * sh - dy * ch           # forward, right
            rel.append((o, f, rt, math.hypot(f, rt)))
        seen = []
        for o, f, rt, d in rel:
            if f <= 0 or d > VIEW or abs(math.atan2(rt, f)) > FOV:
                continue
            b = math.atan2(rt, f)
            hidden = any(d2 < d and abs(math.atan2(r2, f2) - b) < math.atan2(o2['radius'] + o['radius'] * 0.5, max(d2, 1))
                         for o2, f2, r2, d2 in rel if o2 is not o and f2 > 0)
            if not hidden:
                seen.append({'id': o['id'], 'at': [round(f + r.gauss(0, 5)), round(rt + r.gauss(0, 5)), 0],
                             'radius': o['radius']})
        ps = speed_f * bias + r.gauss(0, 10)
        out.append({'tick': tick, 'self': {'speed': [round(ps), 0]}, 'seen': seen, 'act': act,
                    '_truth': {o['id']: o['kind'] for o in objs}})          # evaluator-only label (never a model input)
    return out


# ---- EDEN-1's planet, REI's own exploration ---------------------------------------------------------------------------
def planet_stream(seed=1, acts=300, start=None):
    """REI's EDEN-1 mind exploring the planet for `acts` acts from home (or after travelling `start` random turns and
    walks). Frames carry only the S0 senses REI already receives (tick, self speed, seen) and REI's own act."""
    from eden.planet.adapter import PlanetEnv
    from rei import inhabit
    env = PlanetEnv(seed=seed)
    mind = inhabit.Mind()
    r = random.Random(f'liquid-planet-{seed}')
    obs = env.observe()
    for _ in range(start or 0):                           # a different starting place (unfamiliar view of the layout)
        obs = env.act('turn', steps=r.choice([-8, 8])) if r.random() < 0.5 else env.act('move', fwd=1)
    out = [{'tick': obs['tick'], 'self': {'speed': obs['self']['speed']},
            'seen': [{'id': s['id'], 'at': s['at'], 'radius': s['radius']} for s in obs['seen']], 'act': ['wait', {}]}]
    with mind.context():
        for _ in range(acts):
            verb, args, _by = mind.step(obs)
            obs = env.act(verb, **args)
            out.append({'tick': obs['tick'], 'self': {'speed': obs['self']['speed']},
                        'seen': [{'id': s['id'], 'at': s['at'], 'radius': s['radius']} for s in obs['seen']],
                        'act': [verb, args]})
    return out
