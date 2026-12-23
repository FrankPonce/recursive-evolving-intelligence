"""EDEN perception and embodiment (W1; 2026-12-06; exploratory). The observer is a layer separate from the world and
replaceable (stages S0 to S5 of docs/EDEN_WORLD.md section 7); the world's laws never change to suit it.

`ObserverS0`: structured egocentric senses, computed from the world state, never from the catalog's `phys` or from
any evaluator-only field. Everything is relative to the body (forward, right, up in mm along its gaze), so nothing
says where the body is on the planet:
  self     tick (its own clock), speed forward/right and vertical, height above the ground under it, whether its feet
           are in water, the look of what it holds
  seen     bodies in range (VIEW_MM) and in the field of view (60 degrees either side of the gaze), not hidden by
           terrain or by a static body: relative position, radius, height, shape, colour, an anonymous stable id
  touch    bodies in contact (within 30 mm): relative position
  wires    cables where they meet a seen body: both ends named when both are seen, else the seen end and the
           direction the cable leaves in (the unseen end is never named)
  heard    sounds since the last observation, in hearing range, also from behind occluders, as a listener hears
           them: pitch, rough loudness (1 to 5), direction in eighths of a turn (0 ahead, 2 right)
  cost     candidates in range and cone, and sight lines tested (the occlusion work this observation took)
Bodies are named by tokens private to the observer (a salted hash of the world's id): stable, but the world's
numbering never shows. Same world state and pose give the same observation.
  light    light level at the body (0 to 1000): the sun's elevation, and shadow when a static body lies towards it
  ground   terrain height relative to the feet at nine points ahead (2, 5, 10 m; 3 m left, centre, right)

`Embodiment(world, body, observer, period)`: what an organism gets. `verbs()`, `act(verb, **args)` (queues the verb
and advances the world `period` ticks; returns the observation), `observe()`. It exposes nothing else of the world.
`act('travel', to=token)` goes beside a static landmark this organism has itself seen (named by its own token); the
world keeps the record of seen landmarks and refuses any other. `home` always works.

`History(path)`: append-only JSON lines. One for the world (events per tick; evaluator side) and one for the
organism (its observations and actions), so any experiment can be reconstructed and the two never mix.
"""
import hashlib
import json
from math import isqrt
from pathlib import Path

from .core import (DAY, U, VERBS, add, cross, div, dot, dump, length, mul, norm, point, rotate, sub, tangent, tdiv)

VIEW_MM = 40_000
HEAR_MM = 60_000
MARKS_MM = 6_000
EYE = 1_500


def loudness(x):
    """Rough loudness, as a listener would judge it: 1 (faint) to 5 (loud)."""
    return 1 + (x >= 50) + (x >= 150) + (x >= 400) + (x >= 1000)


def sector(f, r):
    """Direction relative to the gaze in eighths of a turn: 0 ahead, 2 right, 4 behind, 6 left."""
    if f == r == 0: return 0
    a = abs(r) * 1000 // max(1, abs(f)) if abs(f) >= abs(r) else 1000 + (1000 - abs(f) * 1000 // max(1, abs(r)))
    k = 0 if a < 414 else 1 if a < 1586 else 2                       # tan(22.5) = 0.414; 1586 = 1000 + (1000 - 414)
    k = k if f >= 0 else 4 - k
    return k if r >= 0 else (8 - k) % 8


class ObserverS0:
    stage = 'S0'
    version = 2

    def __init__(self, salt='S0'):
        self.last_tick = None; self.salt = salt; self.issued = {}; self.last_ids = []; self.cost = 0

    def token(self, body_id):
        """A stable anonymous name for a body, private to this observer (the world's numbering never shows)."""
        t = 'o' + hashlib.sha256(f'{self.salt}:{body_id}'.encode()).hexdigest()[:10]
        self.issued[t] = body_id; return t

    def resolve(self, token):
        """The body behind a token this observer has issued (for the embodiment's verbs), else None."""
        return self.issued.get(token)

    def _frame(self, w, b):
        gaze = rotate(b['h'], b['d'], b.get('yaw', 0)); right = div(cross(gaze, b['d']), U)
        return point(b['d'], b['alt'] + EYE), gaze, right

    def _rel(self, E, gaze, right, up, Q):
        diff = sub(Q, E); return [tdiv(dot(diff, gaze), U), tdiv(dot(diff, right), U), tdiv(dot(diff, up), U)]

    def _blocked(self, w, A, B, skip):
        self.cost += 1; return w.occluded(A, B, skip)

    def light(self, w, b): return w.light(b)

    def observe(self, w, body):
        b = w.state['bodies'][body]; E, gaze, right = self._frame(w, b); up = b['d']
        P = point(b['d']); self.cost = 0; cand = 0
        seen = []
        far = (VIEW_MM + 5_000) ** 2
        ahead = add(P, div(mul(gaze, VIEW_MM), U))
        pool = set(w.statics_along(add(P, div(mul(gaze, -VIEW_MM // 4), U)), ahead))   # statics near the view, coarse
        pool |= {i for i, s in w.state['bodies'].items() if w.phys_of(s)['movable']}
        for j in sorted(pool):                          # candidates; distance first (cheap)
            s = w.state['bodies'][j]
            if j == body or s['held_by'] == body: continue
            q = sub(point(s['d']), P)
            if q[0] * q[0] + q[1] * q[1] + q[2] * q[2] > far: continue
            lk = w.look_of(s); Q = point(s['d'], s['alt'] + lk['height'] // 2); f, r, u = self._rel(E, gaze, right, up, Q)
            dist = isqrt(f * f + r * r)
            if dist > VIEW_MM or f <= 0 or abs(r) * 1000 > f * 1732: continue
            cand += 1
            if self._blocked(w, E, Q, {j, body}): continue
            x = {'id': j, 'at': [f, r, u], 'radius': lk['radius'], 'height': lk['height'], 'shape': lk['shape'], 'colour': list(lk['colour'])}
            if 'state' in s: x['state'] = dict(s['state'])                  # visible: a lever's pose, a gate open, a glow
            if 'marks' in s and dist <= MARKS_MM: x['marks'] = list(s['marks'])   # inscriptions are read up close
            seen.append((dist, x))
        seen = [x for _, x in sorted(seen, key=lambda t: (t[0], t[1]['id']))][:48]
        ids = {x['id'] for x in seen}; self.last_ids = sorted(ids)
        wires = []                                     # a cable is seen where it meets a seen body: both ends, or a stub
        for a, c in w.state['wires']:
            if a in ids and c in ids: wires.append({'ends': sorted([self.token(a), self.token(c)])})
            elif a in ids or c in ids:
                near_, far_ = (a, c) if a in ids else (c, a)
                f, r, _ = self._rel(E, gaze, right, up, point(w.state['bodies'][far_]['d'])); n = max(1, isqrt(f * f + r * r))
                F, Rr, _ = self._rel(E, gaze, right, up, point(w.state['bodies'][near_]['d']))
                g, h = f - F, r - Rr; m = max(1, isqrt(g * g + h * h))
                wires.append({'ends': [self.token(near_)], 'leaves': [tdiv(g * 1000, m), tdiv(h * 1000, m)]})
        wires.sort(key=dump)
        for x in seen: x['id'] = self.token(x['id'])
        touch = []
        rb = w.look_of(b)['radius']
        for j in w.near(P):
            s = w.state['bodies'][j]
            if j == body or s['held_by'] is not None: continue
            lk = w.look_of(s)
            if not (b['alt'] <= s['alt'] + lk['height'] and s['alt'] <= b['alt'] + w.look_of(b)['height']): continue
            if length(tangent(sub(point(s['d']), P), b['d'])) <= rb + lk['radius'] + 30:
                f, r, _ = self._rel(E, gaze, right, up, point(s['d'])); touch.append({'id': self.token(j), 'at': [f, r]})
        heard = []
        for s in w.state['sounds']:
            if self.last_tick is not None and s['tick'] <= self.last_tick: continue
            Q = point(s['d'], s['alt']); dist = length(sub(Q, E))
            if dist > HEAR_MM: continue
            f, r, _ = self._rel(E, gaze, right, up, Q)        # sound carries around occluders: direction and rough loudness only
            heard.append({'pitch': s['pitch'], 'loud': loudness(s['energy'] * 1000 // (1000 + dist // 10)), 'dir': sector(f, r)})
        ground = []
        for ahead in (2_000, 5_000, 10_000):
            for side in (-3_000, 0, 3_000):
                Q = add(P, add(div(mul(b['h'], ahead), U), div(mul(div(cross(b['h'], b['d']), U), side), U)))
                ground.append(w.terrain(norm(Q)) - b['alt'])
        held = b.get('holding')
        self.last_tick = w.state['tick']
        return {'stage': self.stage, 'tick': w.state['tick'],
                'self': {'speed': [tdiv(dot(b['v'], b['h']), U), tdiv(dot(b['v'], div(cross(b['h'], b['d']), U)), U)],
                         'vz': b['vz'], 'above_ground': b['alt'] - w.support(b, b['d']), 'wet': w.terrain(b['d']) < 0,
                         'gaze': b.get('yaw', 0),
                         'holding': None if held is None else {k: w.look_of(w.state['bodies'][held])[k] for k in ('shape', 'colour', 'radius', 'height')}},
                'seen': seen, 'wires': wires, 'touch': touch, 'heard': heard, 'light': self.light(w, b), 'ground': ground,
                'cost': {'candidates': cand, 'sight_lines': self.cost}}


class History:
    def __init__(self, path):
        self.path = Path(path) if path else None

    def write(self, obj):
        if self.path is None: return
        with open(self.path, 'a', encoding='utf-8', newline='\n') as f: f.write(dump(obj) + '\n')


class Embodiment:
    """The organism's handle on the world: verbs and senses only."""

    def __init__(self, world, body='agent', observer=None, period=4, world_history=None, body_history=None):
        self._w = world; self._body = body; self._obs = observer or ObserverS0(); self.period = period
        self._wh = History(world_history); self._bh = History(body_history)

    def verbs(self): return {v: list(a) for v, a in VERBS.items()}

    def observe(self):
        o = self._obs.observe(self._w, self._body); self._w.discover(self._body, self._obs.last_ids)
        self._bh.write({'observation': o}); return o

    def act(self, verb, **args):
        if verb == 'travel':                       # to a landmark this organism has itself seen, named by its own token
            target = self._obs.resolve(args.get('to')) if set(args) == {'to'} else None
            if target is None: raise ValueError('travel: not a landmark this organism has seen')
            args = {'to': target}
        self._w.command(self._body, verb, **args); self._bh.write({'tick': self._w.state['tick'], 'act': {'verb': verb, **args}})
        for _ in range(self.period):
            ev = self._w.tick()
            if ev: self._wh.write({'tick': self._w.state['tick'], 'events': ev})
        return self.observe()
