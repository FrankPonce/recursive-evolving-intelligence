"""EDEN first landscape for the world core (W1; 2026-12-06; exploratory). `make_landscape(seed) -> state`.

Integer and deterministic: faceted hills and basins over the whole sphere, a denser first region around home, the
component catalog (each kind defined once, placed many times), and the puzzle stations of the logical world
(`exnihilo/eden/world.py`) standing in the landscape where its ring of places lies. W1 components are physical only
(walker, box, crate, ball, tree, low rock, high rock, column, station); switches, wires, doors, lights, reflectors and
timed emitters are W3. Every placement here was written by us (taught scenery), varied by the seed.
"""
import random

from .core import (DAY, R, U, VERSION, World, add, cos_of_arc, cross, div, initial_heading, length, mul, norm, point, rotate, sub,
                   tdiv, trig)

FINE = 65536                    # angles in 1/FINE turns

CATALOG = {
    'walker': {'look': {'shape': 'column', 'colour': [236, 232, 220], 'radius': 300, 'height': 1600},
               'phys': {'mass': 60_000, 'friction': 300, 'movable': True, 'pitch': 2}},
    'box': {'look': {'shape': 'cube', 'colour': [214, 150, 86], 'radius': 300, 'height': 500},
            'phys': {'mass': 10_000, 'friction': 300, 'movable': True, 'pitch': 5}},
    'crate': {'look': {'shape': 'cube', 'colour': [132, 88, 58], 'radius': 500, 'height': 800},
              'phys': {'mass': 80_000, 'friction': 450, 'movable': True, 'pitch': 2}},
    'ball': {'look': {'shape': 'sphere', 'colour': [222, 70, 64], 'radius': 150, 'height': 300},
             'phys': {'mass': 2_000, 'friction': 20, 'movable': True, 'pitch': 8}},
    'tree': {'look': {'shape': 'cone', 'colour': [72, 152, 96], 'radius': 400, 'height': 5_000},
             'phys': {'mass': 500_000, 'friction': 1000, 'movable': False, 'pitch': 3}},
    'rock_low': {'look': {'shape': 'slab', 'colour': [156, 156, 166], 'radius': 1_000, 'height': 300},
                 'phys': {'mass': 900_000, 'friction': 1000, 'movable': False, 'pitch': 4}},
    'rock_high': {'look': {'shape': 'boulder', 'colour': [128, 130, 142], 'radius': 1_200, 'height': 1_500},
                  'phys': {'mass': 2_000_000, 'friction': 1000, 'movable': False, 'pitch': 3}},
    'column': {'look': {'shape': 'column', 'colour': [228, 218, 196], 'radius': 450, 'height': 3_000},
               'phys': {'mass': 1_500_000, 'friction': 1000, 'movable': False, 'pitch': 4}},
    'station': {'look': {'shape': 'lectern', 'colour': [86, 168, 188], 'radius': 400, 'height': 1_200},
                'phys': {'mass': 400_000, 'friction': 1000, 'movable': False, 'pitch': 6, 'usable': True}},
    # W3: systemic components. Their roles, thresholds and conductivity are physics (evaluator-only); only the look
    # and a few visible states (a lever's pose, a gate open, a glow) can be seen.
    'cell': {'look': {'shape': 'drum', 'colour': [236, 196, 70], 'radius': 300, 'height': 600},
             'phys': {'mass': 50_000, 'friction': 1000, 'movable': False, 'pitch': 4, 'role': 'cell', 'conductive': True}},
    'sunpanel': {'look': {'shape': 'panel', 'colour': [52, 72, 128], 'radius': 500, 'height': 300},
                 'phys': {'mass': 80_000, 'friction': 1000, 'movable': False, 'pitch': 5, 'role': 'sunpanel', 'threshold': 500}},
    'switch': {'look': {'shape': 'lever', 'colour': [196, 70, 64], 'radius': 200, 'height': 1_000},
               'phys': {'mass': 30_000, 'friction': 1000, 'movable': False, 'pitch': 6, 'role': 'switch', 'usable': True}},
    'plate': {'look': {'shape': 'disc', 'colour': [182, 182, 170], 'radius': 600, 'height': 60},
              'phys': {'mass': 200_000, 'friction': 1000, 'movable': False, 'pitch': 3, 'role': 'plate', 'threshold': 50_000}},
    'photocell': {'look': {'shape': 'eye', 'colour': [246, 246, 240], 'radius': 200, 'height': 800},
                  'phys': {'mass': 20_000, 'friction': 1000, 'movable': False, 'pitch': 6, 'role': 'photocell', 'threshold': 600}},
    'gate': {'look': {'shape': 'gate', 'colour': [112, 112, 134], 'radius': 900, 'height': 2_500},
             'phys': {'mass': 900_000, 'friction': 1000, 'movable': False, 'pitch': 3, 'role': 'gate', 'conductive': True}},
    'lamp': {'look': {'shape': 'lantern', 'colour': [250, 238, 204], 'radius': 250, 'height': 2_000},
             'phys': {'mass': 60_000, 'friction': 1000, 'movable': False, 'pitch': 6, 'role': 'lamp', 'conductive': True}},
    'bell': {'look': {'shape': 'bell', 'colour': [204, 172, 84], 'radius': 400, 'height': 1_500},
             'phys': {'mass': 150_000, 'friction': 1000, 'movable': False, 'pitch': 7, 'role': 'bell', 'conductive': True}},
    'chime': {'look': {'shape': 'reed', 'colour': [172, 204, 222], 'radius': 150, 'height': 2_000},
              'phys': {'mass': 10_000, 'friction': 1000, 'movable': False, 'pitch': 9, 'role': 'chime', 'conductive': True}},
    'beacon': {'look': {'shape': 'beacon', 'colour': [250, 122, 82], 'radius': 300, 'height': 1_200},
               'phys': {'mass': 70_000, 'friction': 1000, 'movable': False, 'pitch': 5, 'role': 'beacon', 'conductive': True}},
    'mirror': {'look': {'shape': 'pane', 'colour': [212, 230, 240], 'radius': 350, 'height': 1_200},
               'phys': {'mass': 300_000, 'friction': 1000, 'movable': False, 'pitch': 8, 'role': 'mirror', 'reflective': True,
                        'usable': True}},
    'duskstone': {'look': {'shape': 'monolith', 'colour': [92, 82, 112], 'radius': 700, 'height': 3_500},
                  'phys': {'mass': 3_000_000, 'friction': 1000, 'movable': False, 'pitch': 1, 'role': 'hummer', 'band': [160, 330]}},
    'tablet': {'look': {'shape': 'tablet', 'colour': [236, 226, 202], 'radius': 400, 'height': 1_200},
               'phys': {'mass': 400_000, 'friction': 1000, 'movable': False, 'pitch': 4}},
    # designed places (exnihilo/eden/places.py): sizes may be set per placement; the law is the kind's
    'wall': {'look': {'shape': 'wall', 'colour': [214, 204, 184], 'radius': 300, 'height': 3_000},
             'phys': {'mass': 5_000_000, 'friction': 1000, 'movable': False, 'pitch': 3}},
    'deck': {'look': {'shape': 'deck', 'colour': [168, 128, 88], 'radius': 1_250, 'height': 300},
             'phys': {'mass': 2_000_000, 'friction': 1000, 'movable': False, 'pitch': 4}},
    'plinth': {'look': {'shape': 'plinth', 'colour': [226, 220, 206], 'radius': 400, 'height': 900},
               'phys': {'mass': 600_000, 'friction': 1000, 'movable': False, 'pitch': 4, 'role': 'plate', 'threshold': 2_000}},
    'pan': {'look': {'shape': 'pan', 'colour': [190, 170, 110], 'radius': 450, 'height': 700},
            'phys': {'mass': 100_000, 'friction': 1000, 'movable': False, 'pitch': 6, 'role': 'pan'}},
    'balance': {'look': {'shape': 'balance', 'colour': [150, 120, 70], 'radius': 250, 'height': 1_200},
                'phys': {'mass': 200_000, 'friction': 1000, 'movable': False, 'pitch': 5, 'role': 'balance', 'passes_at': 1}},
    'crank': {'look': {'shape': 'crank', 'colour': [120, 120, 130], 'radius': 250, 'height': 900},
              'phys': {'mass': 80_000, 'friction': 1000, 'movable': False, 'pitch': 6, 'role': 'crank', 'usable': True, 'notch': 32}},
    'gear': {'look': {'shape': 'gear', 'colour': [150, 150, 160], 'radius': 500, 'height': 1_200},
             'phys': {'mass': 150_000, 'friction': 1000, 'movable': False, 'pitch': 6, 'role': 'gear', 'notch': 32}},
    'lens': {'look': {'shape': 'lens', 'colour': [200, 236, 250], 'radius': 400, 'height': 1_600},
             'phys': {'mass': 60_000, 'friction': 1000, 'movable': False, 'pitch': 8, 'transparent': True}},
    # kinds from the Godot planet's places (track D, planet/PLACES_CORE.json)
    'weight': {'look': {'shape': 'weight', 'colour': [96, 96, 104], 'radius': 150, 'height': 150},
               'phys': {'mass': 10_000, 'friction': 400, 'movable': True, 'pitch': 7}},
    'screen': {'look': {'shape': 'screen', 'colour': [40, 46, 58], 'radius': 450, 'height': 1_400},
               'phys': {'mass': 200_000, 'friction': 1000, 'movable': False, 'pitch': 5}},
    'gnomon': {'look': {'shape': 'gnomon', 'colour': [200, 190, 160], 'radius': 900, 'height': 600},
               'phys': {'mass': 800_000, 'friction': 1000, 'movable': False, 'pitch': 4}},
    'monolith_tall': {'look': {'shape': 'monolith_tall', 'colour': [40, 38, 48], 'radius': 1_200, 'height': 10_000},
                      'phys': {'mass': 50_000_000, 'friction': 1000, 'movable': False, 'pitch': 1}},
}
GLYPHS = 24                     # symbols of the planet's script; which symbol names which component varies by seed
SCRIPTED = sorted(['walker', 'box', 'crate', 'ball', 'tree', 'rock_low', 'rock_high', 'column', 'station', 'cell', 'sunpanel',
                   'switch', 'plate', 'photocell', 'gate', 'lamp', 'bell', 'chime', 'beacon', 'mirror', 'duskstone', 'tablet'])
# the kinds the W3 script names (fixed, so adding kinds does not reshuffle a seed's world)
STATE0 = {'switch': {'on': False}, 'gate': {'open': False}, 'lamp': {'glow': False}, 'beacon': {'glow': False},
          'balance': {'tilt': 0}, 'crank': {'angle': 0}, 'gear': {'angle': 0}}


def offset(c, east, north):
    """Direction east and north (mm) of direction c on the surface."""
    n = initial_heading(c); e = div(cross(n, c), U)
    return norm(add(point(c), add(div(mul(e, east), U), div(mul(n, north), U))))


def heading_towards(c, east, north):
    n = initial_heading(c); e = div(cross(n, c), U)
    return norm(add(mul(e, east), mul(n, north)))


def dir_at(lat, lon):
    """Direction for latitude and longitude in 1/FINE turns."""
    cl, sl = trig(lat, FINE); co, so = trig(lon, FINE)
    return norm([tdiv(cl * co, U), tdiv(cl * so, U), sl])


def deg(x): return int(round(x * FINE / 360))


def make_landscape(seed, logical_seed=100, places=None):
    rng = random.Random(f'eden-landscape-{seed}')
    home = dir_at(0, 0)
    def far_from_home(d, mm): return length(sub(point(d), point(home))) > mm
    hills = []
    while len(hills) < 14:                      # whole planet, but none on the home ground
        d = norm([rng.randint(-U, U) for _ in range(3)])
        if not far_from_home(d, 45_000): continue
        r = rng.randint(12_000, 50_000); hills.append([d, cos_of_arc(r), rng.randint(1_500, 9_000)])
    for _ in range(3):                          # basins: water stands where the ground is below 0
        d = dir_at(rng.randint(-deg(40), deg(40)), rng.randint(deg(20), deg(340)))
        hills.append([d, cos_of_arc(rng.randint(15_000, 25_000)), -rng.randint(2_500, 4_000)])
    state = {'version': VERSION, 'seed': seed, 'logical_seed': logical_seed, 'tick': DAY - DAY // 8,   # tick 0 = noon at home; starts mid-morning
             'terrain': {'base': 300, 'hills': hills}, 'catalog': CATALOG, 'bodies': {}, 'initial': {},
             'home': {'d': home, 'h': initial_heading(home)}, 'commands': [], 'sounds': [], 'stations': {},
             'wires': [], 'beams': [], 'beam_hits': [], 'hummers': []}
    w = World(state); placed = []

    def free(d, r):
        P = point(d)
        return w.terrain(d) >= 100 and all(length(sub(P, Q)) > r + q + 1_500 for Q, q in placed)

    raw = []
    def put(comp, d, **extra):
        raw.append((comp, d, extra)); placed.append((point(d), CATALOG[comp]['look']['radius']))

    alphabet = dict(zip(SCRIPTED, rng.sample(range(GLYPHS), len(SCRIPTED))))
    wires = []
    def site(centre, parts, links, tablet=None):
        """Place components at (east, north) mm offsets of a centre and wire them; a tablet names them."""
        ids = {}
        for name, comp, e, n, extra in parts:
            ids[name] = len(raw); put(comp, offset(centre, e, n), **extra)
        for a, b in links: wires.append((ids[a], ids[b]))
        if tablet is not None:
            put('tablet', offset(centre, *tablet), marks=[alphabet[c] for _, c, _, _, _ in parts if c not in ('tablet',)])
        return ids
    # A: a switch powers a gate and a lamp (the plain case of a circuit)
    site(dir_at(-deg(8), deg(4)), [('c', 'cell', 0, -3_000, {}), ('s', 'switch', 2_000, 0, {}), ('g', 'gate', 0, 4_000, {}),
                                   ('l', 'lamp', -2_000, 1_000, {})], [('c', 's'), ('s', 'g'), ('s', 'l')], tablet=(3_500, -1_500))
    # B: sunlight and weight together: a sun panel feeds a plate, the plate a gate; a crate stands nearby
    bc = dir_at(deg(4), -deg(10))
    site(bc, [('p', 'sunpanel', -3_000, -2_000, {}), ('w', 'plate', 0, 0, {}), ('g', 'gate', 0, 5_000, {})],
         [('p', 'w'), ('w', 'g')], tablet=(3_500, -1_500))
    put('crate', offset(bc, 3_000, 2_500))
    # C: a beam, a mirror that turns, a photocell, a bell
    cc = dir_at(deg(9), deg(8))
    site(cc, [('c', 'cell', -5_000, -4_500, {}), ('b', 'beacon', -4_000, -2_500, {'h': heading_towards(cc, 1, 0)}),
              ('m', 'mirror', 2_000, -2_500, {'h': heading_towards(cc, 1, 0)}), ('e', 'photocell', 2_000, 3_000, {}),
              ('r', 'bell', 4_500, 4_000, {})], [('c', 'b'), ('c', 'e'), ('e', 'r')], tablet=(-3_500, 2_000))
    # D: the ruin's scenery (unannounced): the same switch and lamp law, and a stone that hums in low light
    ruin = dir_at(deg(12), deg(-14))
    site(ruin, [('c', 'cell', 4_000, 2_000, {}), ('s', 'switch', 3_000, -2_000, {}), ('l', 'lamp', -3_000, 0, {})],
         [('c', 's'), ('s', 'l')])
    put('duskstone', ruin)
    # E: beside a colonnade (unannounced): a photocell feeds a chime, so it hums while sunlight reaches it
    ec = dir_at(-deg(12), -deg(6))
    for k in (-2_000, 0, 2_000): put('column', offset(ec, -2_000, k))   # a broken colonnade throws morning shade
    site(ec, [('c', 'cell', -2_500, -1_000, {}), ('e', 'photocell', 0, 0, {}), ('h', 'chime', 2_000, -1_000, {})],
                                            [('c', 'e'), ('e', 'h')])
    # stations where the logical world's places are (W4 adapter). REI copy: the logical world (world.py, rules.py) is not
    # imported; its ring of 10 places has fixed positions (6 degrees around home, j / 10 of a turn), reproduced here.
    # Only the evaluator-side label of each station differs ('s<j>' instead of the logical world's panel/mechanism id).
    import math
    for j in range(10):
        a = 2 * math.pi * j / 10
        put('station', dir_at(deg(round(6 * math.sin(a), 3)), deg(round(6 * math.cos(a), 3))), place=f's{j}')
    def scatter(comp, n, lo, hi):
        k = 0
        while k < n:
            d = dir_at(rng.randint(lo[0], hi[0]), rng.randint(lo[1], hi[1]))
            if free(d, CATALOG[comp]['look']['radius']) and far_from_home(d, 4_000): put(comp, d); k += 1
    near = ((-deg(25), -deg(25)), (deg(25), deg(25)))   # the first region, about 90 m around home
    scatter('tree', 40, *near); scatter('rock_low', 8, *near); scatter('rock_high', 10, *near)
    ruin = dir_at(deg(12), deg(-14))                     # a ruin: columns on a ring
    for k in range(8):
        c, s_ = trig(k, 8); put('column', norm(add(point(ruin), [0, tdiv(9_000 * c, U), tdiv(9_000 * s_, U)])))
    scatter('box', 8, (-deg(10), -deg(10)), (deg(10), deg(10))); scatter('crate', 3, (-deg(10), -deg(10)), (deg(10), deg(10)))
    scatter('ball', 4, (-deg(10), -deg(10)), (deg(10), deg(10)))
    scatter('tree', 120, (-deg(80), 0), (deg(80), FINE - 1))   # sparse trees over the rest of the planet
    order = list(range(len(raw))); rng.shuffle(order); name = {}
    for k, n in enumerate(order):
        comp, d, extra = raw[n]; i = f'b{k:04d}'; name[n] = i
        b = {'id': i, 'comp': comp, 'd': d, 'alt': w.terrain(d), 'h': extra.get('h') or initial_heading(d), 'v': [0, 0, 0], 'vz': 0,
             'held_by': None}
        if comp in STATE0: b['state'] = dict(STATE0[comp])
        if 'marks' in extra: b['marks'] = extra['marks']
        state['bodies'][i] = b
        if 'place' in extra: state['stations'][extra['place']] = i
        state['initial'][i] = {'d': list(d), 'alt': b['alt'], 'h': list(b['h']), **({'state': dict(b['state'])} if 'state' in b else {})}
    state['wires'] = sorted(sorted([name[a], name[b]]) for a, b in wires)
    state['hummers'] = sorted(i for i, b in state['bodies'].items() if CATALOG[b['comp']]['phys'].get('role') == 'hummer')
    state['alphabet'] = alphabet                     # evaluator-only: which symbol names which component
    if places is not None:
        from .places import add_places
        add_places(state, places)
    state['bodies']['agent'] = {'id': 'agent', 'comp': 'walker', 'd': list(home), 'alt': w.terrain(home), 'h': initial_heading(home),
                                'v': [0, 0, 0], 'vz': 0, 'held_by': None, 'intent': 0, 'yaw': 0, 'holding': None}
    return state
