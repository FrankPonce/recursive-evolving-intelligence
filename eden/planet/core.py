"""EDEN world core (W1 of docs/EDEN_WORLD.md; 2026-12-06; exploratory): a continuous, walkable planet surface stepped
by a world clock. Authoritative, headless, deterministic: every quantity that decides an event is an integer
(fixed point), so the same seed and the same commands give the same state hash on any machine. Rendering (Godot, the
browser) draws `snapshot()` and never holds state of its own; the clock is independent of any frame rate.

Space. A sphere of radius R (mm). A position is a direction `d` (integer 3-vector of length U) and an altitude `alt`
(mm above sea level) of a body's bottom. Terrain height is a function of direction: faceted hills and basins (cones,
the low-poly look in geometry). Water stands at altitude 0; ground deeper than DEEP under water cannot be entered.
Gravity is radial: down is towards the centre everywhere.

Bodies are upright cylinders (radius, height) of a component defined once in the catalog and placed many times. A
component has a `look` (shape, colour, size: what can be seen) and `phys` (mass, friction, movable, pitch, usable:
evaluator-only; an organism learns them only by their effects).

Laws, one set everywhere, applied every tick in a fixed order:
  1. commands (grasp, release, push, use, turn, look, home, reset) given since the last tick, by body id
  2. walking: an agent on the ground accelerates towards its intended velocity along its heading
  3. friction on the ground (more in shallow water); momentum is kept in the air
  4. motion along the surface; the ground is the terrain or the top of a body below; a step higher than STEP blocks;
     deep water blocks; off the ground, gravity
  5. collision between upright cylinders: static bodies push movable ones out; movable ones share the overlap by
     mass and exchange momentum along the contact normal (inelastic); impacts make sounds
  6. held bodies are carried in front of the holder
  7. recovery: a body found inside the ground or a static body is put back (agents home, objects to their start)

Time. TPS ticks per second, DAY ticks per day. The sun's direction turns about the planet's axis; light at a point
depends on the sun's elevation and on shadows cast by static bodies.

Interface. `World.make(seed)` or `World(state)`; `command(body, verb, **args)`; `tick(n)`; `snapshot()`;
`landscape()`; `save`/`load`/`state_hash`. Organisms do not use this class: they get an `Embodiment`
(exnihilo/eden/senses.py), which exposes verbs and an observer and nothing else.
"""
import copy
import hashlib
import json
from math import isqrt
from pathlib import Path

VERSION = 1
U = 1 << 30                      # unit length of direction vectors
R = 200_000                      # planet radius, mm (sea level)
TPS = 20                         # ticks per second
DAY = 24_000                     # ticks per day (20 minutes)
GRAV = 25                        # mm per tick per tick
WALK = 75                        # mm per tick at full walking intent (1.5 m/s)
ACC = 400                        # per-mille of the gap to the intended velocity closed per tick
STEP = 350                       # mm a body can step up
DEEP = -600                      # ground lower than this under water cannot be entered
REACH = 700                      # mm beyond the two radii
CARRY = 30_000                   # g, the most an agent can lift
PUSH = 300_000                   # g * mm/tick, the impulse of one push
CELL = 4_000                     # mm, spatial hash cell
AREA = 15_000                    # mm, radius of an area reset
LAMP_MM = 8_000                  # reach of a powered lamp's light
BEAM_STEP, BEAM_STEPS = 250, 240 # a beam is traced in 25 cm steps up to 60 m
HUM = 40                         # ticks between hums of a humming body
RECENT = 4_000                   # ticks of events kept for events_since (viewers)
BIG = 16_000                     # mm, coarse cell for static bodies along segments (sight, shade, beams)
VERBS = {'move': ('fwd',), 'turn': ('steps',), 'look': ('steps',), 'grasp': (), 'release': (), 'push': (), 'use': (),
         'wait': (), 'home': (), 'reset': (), 'travel': ('to',)}
SIN = (0, 26350943, 52686014, 78989349, 105245103, 131437462, 157550647, 183568930, 209476638, 235258165, 260897982,
       286380643, 311690799, 336813204, 361732726, 386434353, 410903207, 435124548, 459083786, 482766489, 506158392,
       529245404, 552013618, 574449320, 596538995, 618269338, 639627258, 660599890, 681174602, 701339000, 721080937,
       740388522, 759250125, 777654384, 795590213, 813046808, 830013654, 846480531, 862437520, 877875009, 892783698,
       907154608, 920979082, 934248793, 946955747, 959092290, 970651112, 981625251, 992008094, 1001793390, 1010975242,
       1019548121, 1027506862, 1034846671, 1041563127, 1047652185, 1053110176, 1057933813, 1062120190, 1065666786,
       1068571464, 1070832474, 1072448455, 1073418433, 1073741824)   # round(sin(i * pi / 128) * U), i = 0..64; fixed


def dump(x): return json.dumps(x, sort_keys=True, separators=(',', ':'))


# ---------------------------------------------------------------------------------------------- integer geometry
def tdiv(a, b):
    """Integer division rounding towards zero (the same on every machine)."""
    q = abs(a) // abs(b); return q if (a >= 0) == (b > 0) else -q


def add(a, b): return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
def sub(a, b): return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
def mul(a, k): return [a[0] * k, a[1] * k, a[2] * k]
def div(a, k): return [tdiv(a[0], k), tdiv(a[1], k), tdiv(a[2], k)]
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
def length(a): return isqrt(dot(a, a))


def norm(a, L=U):
    n = length(a); return [0, 0, 0] if n == 0 else [tdiv(x * L, n) for x in a]


def tangent(v, d):
    """v without its component along the unit direction d."""
    return sub(v, div(mul(d, tdiv(dot(v, d), U)), U))


def point(d, alt=0):
    """Cartesian position (mm) of direction d at altitude alt."""
    return div(mul(d, R + alt), U)


def sin256(k):
    """sin(2 pi k / 256) * U for an integer k."""
    k %= 256
    if k <= 64: return SIN[k]
    if k <= 128: return SIN[128 - k]
    return -sin256(k - 128)


def cos256(k): return sin256(k + 64)


def trig(t, period):
    """(cos, sin) * U of 2 pi t / period, by linear interpolation of the fixed table (integer)."""
    x = (t % period) * 256; k, r = divmod(x, period)
    def lerp(f): return f(k) + tdiv((f(k + 1) - f(k)) * r, period)
    return lerp(cos256), lerp(sin256)


def cos_of_arc(r_mm):
    """cos(r / R) * U by its series (exact integer arithmetic)."""
    return U - tdiv(U * r_mm * r_mm, 2 * R * R) + tdiv(U * r_mm ** 4, 24 * R ** 4)


def rotate(h, d, k):
    """Heading h turned by k/256 of a full turn about the up direction d (positive: to the left)."""
    left = div(cross(d, h), U)
    return norm(tangent(div(add(mul(h, cos256(k)), mul(left, sin256(k))), U), d))


def initial_heading(d):
    n = tangent([0, 0, U], d)
    if length(n) < U // 1000: n = tangent([U, 0, 0], d)
    return norm(n)


def direction(lat_k, lon_k):
    """Unit direction for latitude and longitude given in 1/256 turns (integer, fractions allowed by period)."""
    cl, sl = cos256(lat_k), sin256(lat_k); co, so = cos256(lon_k), sin256(lon_k)
    return norm([tdiv(cl * co, U), tdiv(cl * so, U), sl])


# ---------------------------------------------------------------------------------------------- the world
class World:
    def __init__(self, state):
        if state.get('version') != VERSION: raise ValueError('world core version')
        self.state = state; self.events = []; self._static = None; self._mov = None; self.recent = []

    @classmethod
    def make(cls, seed, places=None):
        from .landscape import make_landscape
        return cls(make_landscape(seed, places=places))

    # -------------------------------------------------------------- terrain and space
    def terrain(self, d):
        h = self.state['terrain']['base']
        for c, cr, top in self.state['terrain']['hills']:
            x = dot(d, c) // U
            if x > cr: h += tdiv(top * (x - cr), U - cr)
        lines = self.state['terrain'].get('lines')
        if lines:                                    # troughs (rivers) and ridges along straight segments
            P = point(d)
            for a, b, half, depth in lines:
                A = point(a); AB = sub(point(b), A); n = dot(AB, AB)
                t = 0 if n == 0 else min(n, max(0, dot(sub(P, A), AB)))
                dist = length(sub(P, add(A, div(mul(AB, t), n)))) if n else length(sub(P, A))
                if dist < half: h += tdiv(depth * min(1000, 2 * 1000 * (half - dist) // half), 1000)   # flat bed, sloped banks
        return h

    def look_of(self, b):
        lk = self.state['catalog'][b['comp']]['look']
        return {**lk, **b['size']} if 'size' in b else lk       # a placement may size a kind; its law stays the kind's
    def role(self, b): return self.state['catalog'][b['comp']]['phys'].get('role')
    def solid(self, b): return not b.get('state', {}).get('open')
    def phys_of(self, b):
        ph = self.state['catalog'][b['comp']]['phys']
        return {**ph, **b['phys']} if 'phys' in b else ph       # a placement may set a mass; the law stays the kind's

    def _key(self, P): return (P[0] // CELL, P[1] // CELL, P[2] // CELL)

    def _statics(self):
        if self._static is None:
            self._static = {}
            for i in sorted(self.state['bodies']):
                b = self.state['bodies'][i]
                if not self.phys_of(b)['movable']: self._static.setdefault(self._key(point(b['d'])), []).append(i)
        return self._static

    def near(self, P, movable=True, statics=True, span=1):
        """Ids of bodies whose cell is within `span` cells of point P (sea-level cartesian), sorted."""
        k = self._key(P); out = []
        if statics:
            st = self._statics()
            for dx in range(-span, span + 1):
                for dy in range(-span, span + 1):
                    for dz in range(-span, span + 1): out += st.get((k[0] + dx, k[1] + dy, k[2] + dz), [])
        if movable:
            if self._mov is None:
                self._mov = {}
                for i in sorted(self.state['bodies']):
                    b = self.state['bodies'][i]
                    if self.phys_of(b)['movable']: self._mov.setdefault(self._key(point(b['d'])), []).append(i)
            for dx in range(-span, span + 1):
                for dy in range(-span, span + 1):
                    for dz in range(-span, span + 1): out += self._mov.get((k[0] + dx, k[1] + dy, k[2] + dz), [])
        return sorted(set(out))

    def statics_along(self, A, B):
        """Ids of static bodies whose cell (CELL) is within one cell of a point of the segment A, B sampled every half
        cell, sorted: a superset of the static bodies the segment can touch (every body is narrower than a cell)."""
        st = self._statics(); keys = set(); D = sub(B, A); n = max(1, length(D) // (CELL // 2))
        for k in range(n + 1):
            P = point(norm(add(A, div(mul(D, k), n)))); c = (P[0] // CELL, P[1] // CELL, P[2] // CELL)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1): keys.add((c[0] + dx, c[1] + dy, c[2] + dz))
        return sorted(i for key in keys for i in st.get(key, ()))

    def support(self, b, d):
        """Ground under body b at direction d: terrain, or the top of a body it stands above."""
        g = self.terrain(d); P = point(d); r = self.look_of(b)['radius']
        for j in self.near(P):
            s = self.state['bodies'][j]
            if s is b or s['held_by'] is not None or not self.solid(s): continue
            top = s['alt'] + self.look_of(s)['height']
            if top <= b['alt'] + STEP and top > g and length(sub(P, point(s['d']))) < self.look_of(s)['radius'] + r // 2:   # centre over its top
                g = top
        return g

    def landscape(self):
        """What a viewer needs to draw the ground (all observable): radius, water level, the terrain's facets."""
        t = self.state['terrain']
        return {'radius': R, 'unit': U, 'water': 0, 'deep': DEEP, 'base': t['base'], 'hills': t['hills'],
                'lines': t.get('lines', []),
                'formula': 'h(d) = base + sum over hills (c, cr, top) of top * (d.c/U - cr) / (U - cr) where d.c/U > cr '
                           '+ sum over lines (a, b, half, depth) of depth * min(1, 2 (half - dist) / half) where dist < half; '
                           'dist = distance (mm) from the point at sea level to the chord from a to b at sea level',
                'places': dict(self.state.get('place_names', {}))}

    # -------------------------------------------------------------- commands
    def command(self, body, verb, **args):
        """Queue a verb for an agent body; it takes effect at the start of the next tick."""
        b = self.state['bodies'].get(body)
        if b is None or 'intent' not in b: raise ValueError('not an agent body')
        if verb not in VERBS or set(args) != set(VERBS[verb]): raise ValueError('verb')
        if verb == 'move' and not (type(args['fwd']) is int and -1000 <= args['fwd'] <= 1000): raise ValueError('fwd')
        if verb in ('turn', 'look') and not (type(args['steps']) is int and -64 <= args['steps'] <= 64): raise ValueError('steps')
        if verb == 'travel' and args['to'] not in b.get('discovered', []): raise ValueError('travel: not discovered by this body')
        self.state['commands'].append({'body': body, 'verb': verb, **args})

    def _event(self, e, **kw): self.events.append({'e': e, 'tick': self.state['tick'], **kw})

    def _sound(self, at_d, alt, pitch, energy, source):
        if energy > 0:
            self.state['sounds'].append({'tick': self.state['tick'], 'd': list(at_d), 'alt': alt, 'pitch': pitch,
                                         'energy': energy, 'source': source})

    def _front(self, b, extra=REACH):
        """Bodies within reach in front of b, nearest first."""
        P = point(b['d']); out = []
        for j in self.near(P):
            s = self.state['bodies'][j]
            if s is b or s['held_by'] is not None: continue
            diff = tangent(sub(point(s['d']), P), b['d']); dist = length(diff)
            reach = self.look_of(b)['radius'] + self.look_of(s)['radius'] + extra
            if dist <= reach and dot(diff, b['h']) > 0 and s['alt'] <= b['alt'] + self.look_of(b)['height'] and \
                    s['alt'] + self.look_of(s)['height'] >= b['alt'] - STEP:
                out.append((dist, j))
        return [self.state['bodies'][j] for _, j in sorted(out)]

    def _apply(self, c):
        b = self.state['bodies'][c['body']]; v = c['verb']; held = b.get('holding')
        if v == 'move': b['intent'] = c['fwd']
        elif v == 'turn': b['h'] = rotate(b['h'], b['d'], c['steps'])
        elif v == 'look': b['yaw'] = c['steps']
        elif v == 'grasp':
            got = [s for s in self._front(b) if self.phys_of(s)['movable'] and 'intent' not in s and self.phys_of(s)['mass'] <= CARRY]
            if held is not None or not got: return self._event('nothing', body=b['id'], verb=v)
            s = got[0]; s['held_by'] = b['id']; b['holding'] = s['id']; self._event('grasped', body=b['id'], thing=s['id'])
        elif v == 'release':
            if held is None: return self._event('nothing', body=b['id'], verb=v)
            s = self.state['bodies'][held]; s['held_by'] = None; b['holding'] = None; s['v'] = list(b['v']); s['vz'] = 0
            self._event('released', body=b['id'], thing=s['id'])
        elif v == 'push':
            got = [s for s in self._front(b) if self.phys_of(s)['movable']]
            if not got: return self._event('nothing', body=b['id'], verb=v)
            s = got[0]; m = self.phys_of(s)['mass']
            s['v'] = add(s['v'], div(mul(b['h'], PUSH // m), U)); self._event('pushed', body=b['id'], thing=s['id'])
        elif v == 'use':
            got = [s for s in self._front(b) if self.phys_of(s).get('usable')]
            if not got: return self._event('nothing', body=b['id'], verb=v)
            s = got[0]; r = self.role(s)
            if r == 'switch': s['state']['on'] = not s['state']['on']
            elif r == 'mirror': s['h'] = rotate(s['h'], s['d'], 16)
            elif r == 'crank': s['turn'] = s.get('turn', 0) + 4; s['state']['angle'] = s['turn'] % 64
            self._event('used', body=b['id'], thing=s['id'])
        elif v == 'wait': pass
        elif v == 'home':
            self._drop(b); self._teleport_home(b); self._event('teleported', body=b['id'])
        elif v == 'travel':
            m = self.state['bodies'][c['to']]; r = self.look_of(m)['radius'] + self.look_of(b)['radius'] + 700
            for k in range(0, 256, 32):                        # the first free spot around the landmark, in a fixed order
                h = rotate(initial_heading(m['d']), m['d'], k); d = norm(sub(point(m['d']), div(mul(h, r), U)))
                if self.terrain(d) >= DEEP and not any(self.solid(s) and length(sub(point(s['d']), point(d))) <
                                                       self.look_of(s)['radius'] + self.look_of(b)['radius'] for s in
                                                       (self.state['bodies'][j] for j in self.near(point(d))) if s is not b):
                    self._drop(b); b.update(d=d, alt=self.terrain(d), h=h, v=[0, 0, 0], vz=0, intent=0)
                    return self._event('travelled', body=b['id'], to=m['id'])
            self._event('nothing', body=b['id'], verb=v)
        elif v == 'reset':
            P = point(b['d']); n = 0
            for i in sorted(self.state['bodies']):
                s = self.state['bodies'][i]; ini = self.state['initial'].get(i)
                if ini is None or 'intent' in s or not self.phys_of(s)['movable']: continue
                if min(length(sub(point(s['d']), P)), length(sub(point(ini['d']), P))) > AREA: continue
                if s['held_by'] is not None: self.state['bodies'][s['held_by']]['holding'] = None
                self._restore(s); n += 1
            for i in sorted(self.state['bodies']):
                s = self.state['bodies'][i]; ini = self.state['initial'].get(i)
                if ini and 'state' in ini and not self.phys_of(s)['movable'] and length(sub(point(s['d']), P)) <= AREA:
                    s['state'] = dict(ini['state']); s['h'] = list(ini['h']); s.pop('turn', None); n += 1
            self._event('area_reset', body=b['id'], things=n)

    def discover(self, body, ids):
        """Record static bodies a body has seen (its landmarks for `travel`; kept with the world so it persists)."""
        b = self.state['bodies'][body]; known = set(b.get('discovered', []))
        new = {i for i in ids if i in self.state['bodies'] and not self.phys_of(self.state['bodies'][i])['movable']} - known
        if new: b['discovered'] = sorted(known | new)

    def _drop(self, b):
        if b.get('holding') is None: return
        s = self.state['bodies'][b['holding']]; b['holding'] = None; self._restore(s)
        self._event('returned', thing=s['id'])

    def _restore(self, s):
        ini = self.state['initial'][s['id']]
        s.update(d=list(ini['d']), alt=ini['alt'], h=list(ini['h']), v=[0, 0, 0], vz=0, held_by=None)
        if 'state' in ini: s['state'] = dict(ini['state'])

    def _teleport_home(self, b):
        h = self.state['home']; b.update(d=list(h['d']), alt=self.terrain(h['d']), h=list(h['h']), v=[0, 0, 0], vz=0, intent=0)

    # -------------------------------------------------------------- the step
    def tick(self, n=1):
        """Advance the world n ticks. Returns the events of these ticks (world history; evaluator side)."""
        out = []
        for _ in range(n):
            self.events = []; self._tick(); out += self.events
            if self.events:                         # recent events for viewers (not part of the state; not saved)
                self.recent.append((self.state['tick'], list(self.events)))
                while self.recent and self.recent[0][0] <= self.state['tick'] - RECENT: self.recent.pop(0)
        return out

    def events_since(self, tick):
        """World events after `tick`, from the last RECENT ticks this World object has stepped (for live viewers)."""
        return [e for t, ev in self.recent if t > tick for e in ev]

    def _tick(self):
        st = self.state; st['tick'] += 1; bodies = st['bodies']; self._mov = None   # movable hash: rebuilt once per tick
        # (a body moves far less than a cell in one tick, and queries look one cell around)
        st['sounds'] = [s for s in st['sounds'] if s['tick'] > st['tick'] - 2 * TPS]
        cmds = st['commands']; st['commands'] = []
        for c in cmds: self._apply(c)
        self._mov = None
        movers = [bodies[i] for i in sorted(bodies) if self.phys_of(bodies[i])['movable'] and bodies[i]['held_by'] is None]
        before = {b['id']: (b['d'], b['alt']) for b in movers}
        for b in movers: self._move(b)
        # only bodies that moved, or that something moving touches, take part in collisions (asleep otherwise):
        # a pair is resolved from its awake side, once; the outcome equals testing every pair, since two resting
        # bodies never overlap (placements start separated and only motion makes overlaps)
        self._awake = {b['id'] for b in movers if (b['d'], b['alt']) != before[b['id']] or b['v'] != [0, 0, 0] or b['vz'] != 0}
        for _ in range(2):
            for b in movers:
                if b['id'] in self._awake: self._collide(b)
        for b in movers:
            if b.get('holding') is not None: self._carry(b)
        for b in movers: self._recover(b)
        self._mov = None
        self._components()

    def _move(self, b):
        ph = self.phys_of(b); g = self.support(b, b['d']); ground = b['alt'] <= g and b['vz'] == 0
        wet = self.terrain(b['d']) < 0
        if ground:
            if 'intent' in b:
                target = div(mul(b['h'], tdiv(WALK * b['intent'], 1000 * (2 if wet else 1))), U)   # wading halves speed
                b['v'] = add(b['v'], div(mul(sub(target, b['v']), ACC), 1000))
            else:
                f = ph['friction'] + (200 if wet else 0)
                b['v'] = div(mul(b['v'], 1000 - min(f, 1000)), 1000)
            if max(abs(x) for x in b['v']) < 2: b['v'] = [0, 0, 0]
        if b['v'] == [0, 0, 0] and ground and b['alt'] == g: return
        d2 = b['d'] if b['v'] == [0, 0, 0] else norm(add(point(b['d']), b['v']))
        g2 = self.support(b, d2)
        if d2 != b['d'] and ((ground and g2 - b['alt'] > STEP) or (self.terrain(d2) < DEEP and g2 == self.terrain(d2))):
            self._event('blocked', thing=b['id']); d2 = b['d']; b['v'] = [0, 0, 0]; g2 = g
        if ground and abs(g2 - b['alt']) <= STEP: b['alt'] = g2
        else:
            b['vz'] -= GRAV; b['alt'] += b['vz']
            if b['alt'] <= g2:
                impact = -b['vz']; b['alt'] = g2; b['vz'] = 0
                if impact > 30:
                    self._event('landed', thing=b['id'], speed=impact)
                    self._sound(d2, g2, ph['pitch'], tdiv(impact * isqrt(ph['mass']), 100), b['id'])
        b['v'] = tangent(b['v'], d2); b['h'] = norm(tangent(b['h'], d2)); b['d'] = d2

    def _collide(self, b):
        rb = self.look_of(b)['radius']; hb = self.look_of(b)['height']; mb = self.phys_of(b)['mass']
        for j in self.near(point(b['d'])):
            s = self.state['bodies'][j]
            if s is b or s['held_by'] is not None or not self.solid(s) or                     (self.phys_of(s)['movable'] and s['id'] < b['id'] and s['id'] in self._awake): continue
            ls = self.look_of(s)
            if not (b['alt'] < s['alt'] + ls['height'] and s['alt'] < b['alt'] + hb): continue
            Pb, Ps = point(b['d']), point(s['d']); diff = tangent(sub(Pb, Ps), b['d']); dist = length(diff)
            over = rb + ls['radius'] - dist
            if over <= 0: continue
            n = norm(diff) if dist > 0 else b['h']
            if not self.phys_of(s)['movable']:
                b['d'] = norm(add(Pb, div(mul(n, over), U))); vn = tdiv(dot(b['v'], n), U)
                if vn < 0:
                    b['v'] = sub(b['v'], div(mul(n, vn), U))
                    if -vn > 20: self._contact(b, s, -vn)
            else:
                ms = self.phys_of(s)['mass']
                b['d'] = norm(add(Pb, div(mul(n, tdiv(over * ms, mb + ms)), U)))
                s['d'] = norm(sub(Ps, div(mul(n, tdiv(over * mb, mb + ms)), U)))
                self._awake.add(s['id'])                     # pushed: it takes part from now on
                vn = tdiv(dot(sub(b['v'], s['v']), n), U)
                if vn < 0:
                    b['v'] = sub(b['v'], div(mul(n, tdiv(vn * ms, mb + ms)), U))
                    s['v'] = add(s['v'], div(mul(n, tdiv(vn * mb, mb + ms)), U))
                    if -vn > 20: self._contact(b, s, -vn)

    def _contact(self, b, s, speed):
        self._event('contact', thing=b['id'], other=s['id'], speed=speed)
        pb, ps = self.phys_of(b), self.phys_of(s)
        if ps.get('chime') and 'intent' in b:          # REI copy: a body with the private law 'chime' rings when touched
            self._event('chimed', thing=s['id'], body=b['id'])
            self._sound(s['d'], s['alt'], ps['chime'], 3_000, s['id'])
        self._sound(b['d'], b['alt'], max(pb['pitch'], ps['pitch']), tdiv(speed * isqrt(min(pb['mass'], ps['mass'])), 100), b['id'])

    def _carry(self, b):
        s = self.state['bodies'][b['holding']]
        off = self.look_of(b)['radius'] + self.look_of(s)['radius'] + 100
        s.update(d=norm(add(point(b['d']), div(mul(b['h'], off), U))), alt=b['alt'] + 1_000, v=list(b['v']), vz=0, h=list(b['h']))

    def _recover(self, b):
        t = self.terrain(b['d']); bad = b['alt'] < t - 100 or (t < DEEP and self.support(b, b['d']) == t)
        if not bad:
            P = point(b['d']); r = self.look_of(b)['radius']
            for j in self.near(P, movable=False):
                s = self.state['bodies'][j]; ls = self.look_of(s)
                if self.solid(s) and b['alt'] < s['alt'] + ls['height'] and s['alt'] < b['alt'] + self.look_of(b)['height'] and \
                        length(tangent(sub(P, point(s['d'])), b['d'])) < (r + ls['radius']) // 2:
                    bad = True; break
        if bad:
            if 'intent' in b: self._drop(b); self._teleport_home(b)
            else: self._restore(b)
            self._event('recovered', thing=b['id'])

    # -------------------------------------------------------------- light, beams, circuits, hums (W3)
    def occluded(self, A, B, skip):
        """True when terrain or a solid static body lies on the straight segment from point A to point B (mm,
        cartesian). Bodies are tested exactly: the interval where the segment is inside a body's radius around its
        vertical axis, then the segment's altitude over that interval against the body's height. Terrain is sampled
        every 2 m."""
        D = sub(B, A); L = length(D)
        if L == 0: return False
        for j in self.statics_along(A, B):
            if j in skip: continue
            s = self.state['bodies'][j]
            if not self.solid(s) or self.phys_of(s).get('transparent'): continue
            if self._crosses(A, D, s): return True
        for k in range(1, max(1, L // 2_000)):
            S = add(A, div(mul(D, k * 2_000), L))
            if self.terrain(norm(S)) > length(S) - R: return True
        return False

    def _crosses(self, A, D, s):
        """True when the segment A, A + D passes through body s (an upright cylinder), exactly."""
        lk = self.look_of(s); r = lk['radius']; C = point(s['d'])
        u = s['d']; Ah = tangent(sub(A, C), u); Dh = tangent(D, u)
        qa = dot(Dh, Dh); qb = 2 * dot(Ah, Dh); qc = dot(Ah, Ah) - r * r
        if qa == 0:
            if qc >= 0: return False
            t1, t2 = 0, 1000
        else:
            disc = qb * qb - 4 * qa * qc
            if disc <= 0: return False
            sq = isqrt(disc); t1 = max(0, tdiv((-qb - sq) * 1000, 2 * qa)); t2 = min(1000, tdiv((-qb + sq) * 1000, 2 * qa))
            if t1 > t2: return False
        a1 = length(add(A, div(mul(D, t1), 1000))) - R; a2 = length(add(A, div(mul(D, t2), 1000))) - R
        return max(a1, a2) >= s['alt'] and min(a1, a2) <= s['alt'] + lk['height']

    def light(self, b):
        """Light level 0..1000 at body b: the sun by its elevation (shade when a solid static body lies towards it,
        starlight at night), powered lamps within LAMP_MM, and a beam that reaches b."""
        sun = self.sun(); e = tdiv(dot(b['d'], sun), U)
        if e <= 0: lvl = 40
        else:
            A = point(b['d'], b['alt'] + self.look_of(b)['height'] // 2 + 200); B = add(A, div(mul(sun, 30_000), U))
            lvl = 150 if self.occluded(A, B, {b['id']}) else 150 + tdiv(850 * e, U)
            if lvl > 150 and any(self._crosses(A, sub(B, A), self.state['bodies'][j]) for j in self.state.get('lenses', [])):
                lvl = 150 + 2 * tdiv(850 * e, U)      # a lens between the sun and b concentrates sunlight
        P = point(b['d'])
        if getattr(self, '_lamps', None) is None:
            self._lamps = [i for i in sorted(self.state['bodies']) if self.role(self.state['bodies'][i]) == 'lamp']
        for j in self._lamps:
            s = self.state['bodies'][j]
            if s['state']['glow']:
                dist = length(sub(point(s['d']), P))
                if dist < LAMP_MM: lvl += (LAMP_MM - dist) * 600 // LAMP_MM
        if b['id'] in self.state['beam_hits']: lvl += 800
        return min(lvl, 1000)

    def pressure(self, plate):
        """Mass (g) resting on a plate: bodies standing on its top within its radius."""
        top = plate['alt'] + self.look_of(plate)['height']; P = point(plate['d']); m = 0
        for j in self.near(P, statics=False):
            s = self.state['bodies'][j]
            if s['held_by'] is None and s['alt'] == top and length(sub(point(s['d']), P)) < self.look_of(plate)['radius']:
                m += self.phys_of(s)['mass']
        return m

    def _trace(self, c, alt, way, skip):
        """One straight beam segment from direction c at altitude alt along the tangent `way`, as a great circle: in the
        gnomonic plane at c a great circle is a straight line, so cylinders are tested analytically (integer). Returns
        (body hit or None, direction where it stops)."""
        e1 = norm(tangent(way, c)); e2 = div(cross(c, e1), U); reach = BEAM_STEP * BEAM_STEPS; best = None
        end_pt = point(norm(add(mul(c, R), mul(e1, reach))))
        cands = self.statics_along(point(c), end_pt) + [i for i, b in sorted(self.state['bodies'].items()) if self.phys_of(b)['movable']]
        for j in sorted(set(cands)):
            t = self.state['bodies'][j]
            if j in skip or t['held_by'] is not None or not self.solid(t): continue
            lt = self.look_of(t)
            if not t['alt'] <= alt <= t['alt'] + lt['height']: continue
            dc = dot(t['d'], c)
            if dc <= 0: continue
            X = tdiv(R * dot(t['d'], e1), dc); Y = tdiv(R * dot(t['d'], e2), dc); r = lt['radius']
            if X <= 0 or abs(Y) >= r or X - r > reach: continue
            if self.phys_of(t).get('reflective'):     # a mirror is the plane through its centre, facing its heading
                nx = dot(t['h'], e1); ny = dot(t['h'], e2)
                if nx == 0: continue
                hx = X + tdiv(Y * ny, nx)
                if (hx - X) ** 2 + Y * Y >= r * r: continue
            else: hx = X - isqrt(r * r - Y * Y)
            if hx > 0 and (best is None or (hx, j) < best[:2]): best = (hx, j)
        end = best[0] if best else reach
        def at(x): return norm(add(mul(c, R), mul(e1, x)))
        for x in range(2_000, end, 2_000):
            if self.terrain(at(x)) > alt: return None, at(x)
        return (self.state['bodies'][best[1]] if best else None), at(end)

    def _beams(self):
        """Every glowing beacon's beam, reflected by mirrors (about the mirror's facing), up to 8 reflections."""
        st = self.state; hits = set(); paths = []
        for i in sorted(st['bodies']):
            src = st['bodies'][i]
            if self.role(src) != 'beacon' or not src['state']['glow']: continue
            alt = src['alt'] + self.look_of(src)['height'] // 2; c = src['d']; way = src['h']; skip = {i}
            path = [point(c, alt)]
            for _ in range(9):
                hit, end = self._trace(c, alt, way, skip); path.append(point(end, alt))
                if hit is None: break
                if not self.phys_of(hit).get('reflective'): hits.add(hit['id']); break
                way = norm(tangent(sub(point(end), point(c)), end)); n = norm(tangent(hit['h'], end))
                way = norm(sub(way, div(mul(n, 2 * tdiv(dot(way, n), U)), U))); c = end; skip = {hit['id']}
            paths.append(path)
        st['beam_hits'] = sorted(hits); st['beams'] = paths

    def _mechanics(self):
        """Balances tilt towards the heavier pan; meshed gears turn with their driver by the mesh's ratio (opposite
        sense), angles in 1/64 turn."""
        st = self.state; bodies = st['bodies']
        for i in st.get('balances', []):
            s = bodies[i]; a, b = s['pans']; d = self.pressure(bodies[a]) - self.pressure(bodies[b])
            t = (d > 0) - (d < 0)
            if t != s['state']['tilt']: s['state']['tilt'] = t; self._event('tilted', thing=i, tilt=t)
        meshes = st.get('meshes', [])
        if meshes:
            done = {i for i, b in bodies.items() if self.role(b) == 'crank'}; changed = True
            while changed:
                changed = False
                for a, b, num, den in meshes:
                    if a in done and b not in done:
                        turn = -bodies[a].get('turn', 0) * num // den; g = bodies[b]   # cumulative turn; angle = turn mod 64
                        if turn != g.get('turn', 0):
                            g['turn'] = turn; g['state']['angle'] = turn % 64; self._event('turned', thing=b, angle=turn % 64)
                        done.add(b); changed = True

    def _occupied(self, g):
        P = point(g['d']); lg = self.look_of(g)
        for j in self.near(P, statics=False):
            s = self.state['bodies'][j]; ls = self.look_of(s)
            if s['alt'] < g['alt'] + lg['height'] and g['alt'] < s['alt'] + ls['height'] and \
                    length(tangent(sub(point(s['d']), P), g['d'])) < lg['radius'] + ls['radius']:
                return True
        return False

    def _components(self):
        """Circuits: power flows from active sources along wires through every element that passes. A cell always
        passes; a sun panel and a photocell pass when the light on them reaches their threshold; a plate when the mass
        on it does; a switch when it is on; loads pass. Powered loads act: gates open (never closing on a body), lamps
        and beacons glow, bells ring when power rises, chimes hum. Unwired hummers hum while their light is in a band."""
        st = self.state; bodies = st['bodies']; tick = st['tick']; self._beams(); self._mechanics()
        adj = {}
        for a, b in st['wires']: adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
        memo = {}
        def passes(i):
            if i not in memo:
                s = bodies[i]; r = self.role(s); ph = self.phys_of(s)
                if r == 'switch': memo[i] = s['state']['on']
                elif r == 'balance': memo[i] = s['state']['tilt'] == ph['passes_at']
                elif r in ('gear', 'crank'): memo[i] = s['state']['angle'] == ph.get('notch', 0)
                elif r == 'plate': memo[i] = self.pressure(s) >= ph['threshold']
                elif r in ('photocell', 'sunpanel'): memo[i] = self.light(s) >= ph['threshold']
                else: memo[i] = bool(ph.get('conductive'))
            return memo[i]
        powered = [i for i in sorted(adj) if self.role(bodies[i]) in ('cell', 'sunpanel') and passes(i)]
        seen = set(powered); queue = list(powered)
        while queue:
            i = queue.pop(0)
            for j in sorted(adj[i]):
                if j not in seen and passes(j): seen.add(j); queue.append(j)
        for i in sorted(adj):
            s = bodies[i]; r = self.role(s); on = i in seen
            if r == 'gate' and on != s['state']['open']:
                if not on and self._occupied(s): continue
                s['state']['open'] = on; self._event('opened' if on else 'closed', thing=i)
                self._sound(s['d'], s['alt'], self.phys_of(s)['pitch'], 300, i)
            elif r in ('lamp', 'beacon') and on != s['state']['glow']:
                s['state']['glow'] = on; self._event('glowing' if on else 'dark', thing=i)
            elif r == 'bell':
                if on and not s.get('pw'): self._event('rang', thing=i); self._sound(s['d'], s['alt'], self.phys_of(s)['pitch'], 700, i)
                s['pw'] = on
            elif r == 'chime' and on and tick % HUM == 0:
                self._event('hummed', thing=i); self._sound(s['d'], s['alt'], self.phys_of(s)['pitch'], 300, i)
        if tick % HUM == 0:
            for i in st['hummers']:
                s = bodies[i]; lo, hi = self.phys_of(s)['band']
                if lo <= self.light(s) <= hi:
                    self._event('hummed', thing=i); self._sound(s['d'], s['alt'], self.phys_of(s)['pitch'], 500, i)

    # -------------------------------------------------------------- views for renderers and persistence
    def sun(self):
        c, s = trig(self.state['tick'], DAY); return [c, s, 0]

    def snapshot(self):
        """Every body's pose and visible state, the clock and the sun; no evaluator-only field. Callable every tick."""
        st = self.state; bodies = []
        for i in sorted(st['bodies']):
            b = st['bodies'][i]; lk = self.look_of(b)
            bodies.append({'id': i, 'shape': lk['shape'], 'colour': lk['colour'], 'radius': lk['radius'], 'height': lk['height'],
                           'pos': point(b['d'], b['alt']), 'up': div(b['d'], U // 1000), 'heading': div(b['h'], U // 1000),
                           'held_by': b['held_by'], **({'state': dict(b['state'])} if 'state' in b else {}),
                           **({'marks': list(b['marks'])} if 'marks' in b else {}),
                           **({'paint': b['paint']} if 'paint' in b else {})})   # REI copy: drawn only (images)
        return {'tick': st['tick'], 'day': DAY, 'tps': TPS, 'sun': div(self.sun(), U // 1000), 'bodies': bodies,
                'wires': [list(w) for w in st['wires']], 'beams': [[list(p) for p in path] for path in st['beams']],
                'walls': [{'points': [point(d) for d in wl['points']], 'height': wl['height'], 'thickness': wl['thickness']}
                          for wl in st.get('walls', [])],
                'bridges': [{'points': [point(d, br['top']) for d in br['points']], 'width': br['width'], 'top': br['top']}
                            for br in st.get('bridges', [])],
                'mechanisms': [{'balance': i, 'pans': list(st['bodies'][i]['pans'])} for i in st.get('balances', [])] +
                              [{'mesh': [a, b], 'ratio': [num, den]} for a, b, num, den in st.get('meshes', [])],
                'events': list(self.events)}

    def save(self, path): Path(path).write_text(dump(self.state), encoding='utf-8')

    @classmethod
    def load(cls, path): return cls(json.loads(Path(path).read_text(encoding='utf-8')))

    def state_hash(self): return hashlib.sha256(dump(self.state).encode()).hexdigest()[:16]

    def copy(self): return World(copy.deepcopy(self.state))
