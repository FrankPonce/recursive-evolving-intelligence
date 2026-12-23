"""EDEN-1 typed adapter around the original Ex Nihilo continuous world (eden/planet/core.py, senses.py; PROVENANCE.md).

Three views are kept apart:
  truth       `PlanetEnv.world`: the authoritative simulation (catalog `phys`, place names, evaluator fields). Only the
              environment side and the owner's commands touch it.
  agent       `observe()` / `verbs()` / `act(verb, **args)`: the S0 egocentric senses of senses.py (relative positions,
              look, anonymous stable tokens, touch, hearing, light, ground, proprioception). Nothing else reaches REI.
  spectator   `spectator()`: a top-down view for the owner's page (east / north metres around home, every body's look and
              pose, REI's pose, the pond, place labels). Never given to REI.
Owner commands (`place`) are scripted world edits, recorded as such by the host.
"""
import copy
import json
from pathlib import Path

from .core import U, World, cross, div, dot, initial_heading, point, sub
from .landscape import deg, dir_at, offset
from .places import planet_spec
from .senses import Embodiment, ObserverS0

GROVE = (18.0, 16.0)            # grove.rock_low1 / tree1 (lat, lon degrees); the lesson clearing is 22 m west of it
CLEARING = (-22_000, 2_000)     # east, north mm from GROVE: nothing within 9 m (checked at seed 1)
STONE = {'look': {'shape': 'menhir', 'colour': [150, 148, 140], 'radius': 400, 'height': 1_600},
         'phys': {'mass': 2_000_000, 'friction': 1_000, 'movable': False, 'pitch': 4}}
DARK = [70, 72, 80]              # the same stone in the other kind lesson 6 uses: her senses report the colour
CHIME = 14                       # the pitch of the ring stone's chime (a private law of that one body)
POND = (-2.781, 2.021)          # sanctuary.basin1 (lat, lon degrees), a shallow pond in the core's terrain
UNFAMILIAR = {                  # owner-placeable kinds that the landscape never contains (looks REI has never seen)
    'novel_torus': {'look': {'shape': 'torus', 'colour': [180, 90, 210], 'radius': 250, 'height': 350},
                    'phys': {'mass': 4_000, 'friction': 250, 'movable': True, 'pitch': 7}},
    'novel_pillar': {'look': {'shape': 'prism', 'colour': [40, 200, 190], 'radius': 350, 'height': 1_800},
                     'phys': {'mass': 400_000, 'friction': 1_000, 'movable': False, 'pitch': 3}},
}


class PlanetEnv:
    def __init__(self, seed=1, period=4, state=None, salt='S0'):
        self.world = World(state) if state is not None else World.make(seed, places=planet_spec())
        self.salt = salt
        self.body = Embodiment(self.world, 'agent', ObserverS0(salt=salt), period=period)
        self.home = self.world.state['home']['d']

    # ---- the agent's interface (typed observations in REI, actions out of REI) ----------------------------------
    def verbs(self):
        v = self.body.verbs(); v.pop('reset', None); return v   # area reset is an owner / world tool, not a sense-act verb

    def observe(self):
        o = self.body.observe(); o.pop('cost', None); return o

    def act(self, verb, **args):
        o = self.body.act(verb, **args); o.pop('cost', None); return o

    # ---- owner commands (scripted world edits) -------------------------------------------------------------------
    def place(self, kind, east=0, north=0, near='pond'):
        """Put a new body of `kind` (catalog or UNFAMILIAR) east / north mm of `near` ('pond', 'home' or 'agent')."""
        st = self.world.state
        if kind in UNFAMILIAR and kind not in st['catalog']:
            st['catalog'][kind] = copy.deepcopy(UNFAMILIAR[kind])
        if kind not in st['catalog']:
            raise ValueError(f'unknown kind {kind!r}')
        c = {'pond': dir_at(deg(POND[0]), deg(POND[1])), 'home': self.home,
             'agent': st['bodies']['agent']['d']}[near]
        d = offset(c, east, north)
        n = sum(1 for i in st['bodies'] if i.startswith('t'))
        i = f't{n:04d}'
        b = {'id': i, 'comp': kind, 'd': d, 'alt': self.world.terrain(d), 'h': initial_heading(d), 'v': [0, 0, 0], 'vz': 0,
             'held_by': None}
        st['bodies'][i] = b
        st['initial'][i] = {'d': list(d), 'alt': b['alt'], 'h': list(b['h'])}
        st.setdefault('place_names', {})[f'owner.{kind}.{n}'] = [i]
        self.world._static = None; self.world._mov = None
        return i

    # ---- the visual lesson (scripted teacher actions) ----------------------------------------------------------
    def lesson(self, ring_side, paint='marks', jitter=(0, 0, 0), back=0, only=None, mark=None, kind='grey'):
        """Set up one episode: remove earlier lesson stones, put REI at the clearing's start pose (jitter: east, north mm
        and heading steps), and place two identical stones 4 m ahead, 1.4 m left and right, with FRESH identities. The
        stone on `ring_side` ('left'/'right') is painted with a ring and chimes when touched; the other has a slash.
        paint='cover': both marks hidden under the same band (the chime law is unchanged). back: start this many mm
        further away. only: 'ring' or 'slash' presents just that stone. mark:
        (thickness as a share of the stone's height, slant of the slash in degrees); None: the broad one (0.10, 38). kind: 'grey' or 'dark' stones.
        Returns the new body ids."""
        from .core import rotate
        st = self.world.state
        st['catalog'].setdefault('menhir_stone', copy.deepcopy(STONE)); comp = 'menhir_stone'
        if kind == 'dark':
            comp = 'menhir_dark'; st['catalog'].setdefault(comp, {**copy.deepcopy(STONE), 'look': {**STONE['look'], 'colour': list(DARK)}})
        for i in [i for i in st['bodies'] if i.startswith('L')]:
            del st['bodies'][i]; st['initial'].pop(i, None)
        c = offset(dir_at(deg(GROVE[0]), deg(GROVE[1])), *CLEARING)
        start = offset(c, jitter[0], jitter[1] - 3_000 - back)
        h = rotate(initial_heading(start), start, jitter[2])
        a = st['bodies']['agent']
        self.world._drop(a)
        a.update(d=start, alt=self.world.terrain(start), h=h, v=[0, 0, 0], vz=0, intent=0, yaw=0)
        n = st.setdefault('lesson_count', 0); st['lesson_count'] = n + 1
        ids = []
        for side, east in (('left', -1_400), ('right', 1_400)):
            d = offset(c, east, 1_000)
            i = f'L{n:04d}{side[0]}'
            ring = side == ring_side
            if only is not None and only != ('ring' if ring else 'slash'):
                continue
            b = {'id': i, 'comp': comp, 'd': d, 'alt': self.world.terrain(d), 'h': initial_heading(d),
                 'v': [0, 0, 0], 'vz': 0, 'held_by': None, 'paint': 'cover' if paint == 'cover' else
                 ('ring' if ring else 'slash') + ('' if mark is None else f'/{mark[0]}/{0 if ring else mark[1]}')}
            if ring:
                b['phys'] = {'chime': CHIME}
            st['bodies'][i] = b
            st['initial'][i] = {'d': list(d), 'alt': b['alt'], 'h': list(b['h'])}
            ids.append(i)
        self.world._static = None; self.world._mov = None
        return ids

    # ---- spectator (owner page) -------------------------------------------------------------------------------
    def _en(self, d):
        n = initial_heading(self.home); e = div(cross(n, self.home), U); q = sub(point(d), point(self.home))
        return [dot(q, e) // U, dot(q, n) // U]

    def spectator(self, radius_mm=30_000):
        st = self.world.state; out = []
        names = {b: k for k, v in st.get('place_names', {}).items() for b in v}
        for i in sorted(st['bodies']):
            b = st['bodies'][i]; en = self._en(b['d'])
            if abs(en[0]) > radius_mm or abs(en[1]) > radius_mm:
                continue
            lk = self.world.look_of(b)
            out.append({'id': i, 'en': en, 'shape': lk['shape'], 'colour': lk['colour'], 'radius': lk['radius'],
                        'height': lk['height'], 'name': names.get(i, ''), **({'state': b['state']} if 'state' in b else {})})
        a = st['bodies']['agent']
        h = self._en_vec(a['h'])
        return {'tick': st['tick'], 'bodies': out, 'agent': {'en': self._en(a['d']), 'heading': h},
                'pond': {'en': self._en(dir_at(deg(POND[0]), deg(POND[1]))), 'radius': 2_000}, 'radius': radius_mm}

    def _en_vec(self, h):
        n = initial_heading(self.home); e = div(cross(n, self.home), U)
        return [dot(h, e) // (U // 1000), dot(h, n) // (U // 1000)]

    # ---- persistence -------------------------------------------------------------------------------------------
    def state(self):
        return {'world': self.world.state, 'observer': {'salt': self.salt, 'last_tick': self.body._obs.last_tick},
                'period': self.body.period}

    @classmethod
    def from_state(cls, s):
        env = cls(state=copy.deepcopy(s['world']), period=s['period'], salt=s['observer']['salt'])
        env.body._obs.last_tick = s['observer']['last_tick']
        return env

    def state_hash(self):
        return self.world.state_hash()
