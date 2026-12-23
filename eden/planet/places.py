"""Designed places on the EDEN planet (2026-12-06; exploratory): turn a placement list (from the Godot planet, track D)
into components, colliders and terrain of the authoritative core, under the same laws as everything else.

    add_places(state, {'places': [...]})        # after make_landscape; deterministic

Each place: {"name", "kind", "lat", "lon" (degrees), "heading" (degrees clockwise from north, optional),
"size" {"radius", "height", "width", "length", "depth", "thickness" in metres, as relevant}, "wires": [names],
"points": [[lat, lon], ...] (walls, rivers, bridges), "ratios": [[num, den], ...] (gear trains)}.
Latitude and longitude are angles, so they hold on a planet of any radius; sizes are metres.

Kinds: any catalog component (one body), and
  river    a trough along `points` (width, depth): water where the ground falls below 0; deeper than DEEP blocks
  wall     posts along `points` (height, thickness), overlapping into a continuous collider; rooms are walls with gaps
  bridge   a deck across water from points[0] to points[1] (width), its top level with the higher bank
  balance  a balance at the centre with two pans 1 m to its left and right (across its heading)
  gears    a crank at the centre and len(ratios) gears in a line along the heading, each meshed with the one before
Scattered scenery (trees, rocks) that would overlap a placed body is removed. `place_names` (evaluator side; viewers
read it through `landscape()['places']`) maps each name to its body ids: an agent never receives a name.
"""
import json
import random
from pathlib import Path

from .core import U, World, cos_of_arc, length, point, rotate, sub
from .landscape import CATALOG, STATE0, deg, dir_at, initial_heading, offset

SCENERY = ('tree', 'rock_low', 'rock_high')
SURFACES = ('wall', 'deck', 'plinth', 'pan', 'rock_low')   # what a placed thing may be set down on (benches are low walls)


def _dir(lat, lon): return dir_at(deg(lat), deg(lon))


def _heading(d, degrees):
    return rotate(initial_heading(d), d, -int(round((degrees or 0) * 256 / 360)))


def _along(a, b, step):
    """Directions from a to b every `step` mm (both ends included)."""
    n = max(1, length(sub(point(b), point(a))) // step); out = []
    for k in range(n + 1):
        P = point(a); Q = point(b)
        out.append(_norm_between(P, Q, k, n))
    return out


def _norm_between(P, Q, k, n):
    from .core import add, div, mul, norm
    return norm(add(P, div(mul(sub(Q, P), k), n)))


def add_places(state, spec):
    w = World(state); bodies = state['bodies']; names = state.setdefault('place_names', {})
    for key in ('walls', 'bridges', 'balances', 'meshes', 'lenses'): state.setdefault(key, [])
    state['terrain'].setdefault('lines', [])
    counter = [len([i for i in bodies if i.startswith('p')])]

    def body(comp, d, h=None, size=None, alt=None, **extra):
        i = f'p{counter[0]:04d}'; counter[0] += 1
        b = {'id': i, 'comp': comp, 'd': list(d), 'alt': w.terrain(d) if alt is None else alt, 'h': h or initial_heading(d),
             'v': [0, 0, 0], 'vz': 0, 'held_by': None, **extra}
        if size:
            if size.get('radius', 0) > 4_000: raise ValueError('a body wider than a cell (8 m) would escape the spatial index')
            b['size'] = size
        if comp in STATE0: b['state'] = dict(STATE0[comp])
        bodies[i] = b
        state['initial'][i] = {'d': list(b['d']), 'alt': b['alt'], 'h': list(b['h']), **({'state': dict(b['state'])} if 'state' in b else {})}
        if CATALOG[comp]['phys'].get('transparent'): state['lenses'].append(i)
        if CATALOG[comp]['phys'].get('role') == 'hummer': state['hummers'].append(i)
        return i

    def mm(x): return int(round(x * 1000))
    for p in spec['places']:
        kind = p['kind']; size = p.get('size', {}); ids = []
        if kind == 'river':
            pts = [_dir(*q) for q in p['points']]
            for a, b in zip(pts, pts[1:]): state['terrain']['lines'].append([a, b, mm(size.get('width', 4)) // 2, -mm(size.get('depth', 2))])
        elif kind == 'wall':
            pts = [_dir(*q) for q in p['points']]; th = mm(size.get('thickness', 0.6)); ht = mm(size.get('height', 3))
            for a, b in zip(pts, pts[1:]):
                for d in _along(a, b, max(100, th * 7 // 10)): ids.append(body('wall', d, size={'radius': th // 2, 'height': ht}))
            state['walls'].append({'points': pts, 'height': ht, 'thickness': th})
        elif kind == 'bridge':
            a, b = (_dir(*q) for q in p['points'][:2]); wd = mm(size.get('width', 2.5))
            top = max(w.terrain(a), w.terrain(b)); h = _heading(a, 0)
            for d in _along(a, b, max(100, wd // 2)): ids.append(body('deck', d, size={'radius': wd // 2, 'height': 300}, alt=top - 300))
            state['bridges'].append({'points': [a, b], 'width': wd, 'top': top})
        elif kind == 'balance':
            c = _dir(p['lat'], p['lon']); h = _heading(c, p.get('heading'))
            span = mm(size.get('span', 1))
            left = body('pan', offset_h(c, h, -span)); right = body('pan', offset_h(c, h, span))
            ids.append(body('balance', c, h=h, pans=[left, right])); ids += [left, right]; state['balances'].append(ids[0])
        elif kind == 'gears':
            c = _dir(p['lat'], p['lon']); h = _heading(c, p.get('heading')); prev = body('crank', c, h=h); ids.append(prev)
            for k, (num, den) in enumerate(p.get('ratios', [[1, 1]]), 1):
                g = body('gear', forward(c, h, 1_200 * k), h=h); state['meshes'].append([prev, g, num, den]); ids.append(g); prev = g
            ids = ids[-1:] + ids[:-1]          # the last gear (the output) first: it is what wires connect to
        elif kind in ('hill', 'basin'):
            c = _dir(p['lat'], p['lon']); r = mm(size.get('radius', 10)); h = mm(size.get('top', 0)) or -mm(size.get('depth', 1))
            state['terrain']['hills'].append([c, cos_of_arc(r), h if kind == 'hill' else -abs(h)])
        elif kind == 'area':
            state.setdefault('areas', {})[p['name']] = {'d': _dir(p['lat'], p['lon']), 'radius': mm(size.get('radius', 15))}
        elif kind == 'scatter':
            rng = random.Random(f"eden-places-{state['seed']}-{p['name']}"); c = _dir(p['lat'], p['lon']); k = 0; tries = 0
            lo, hi = mm(size.get('clear', 0)), mm(size.get('within', 20))
            while k < p.get('count', 10) and tries < 5_000:
                tries += 1; d = _dir(p['lat'] + rng.uniform(-1, 1) * hi / 3_490, p['lon'] + rng.uniform(-1, 1) * hi / 3_490)
                dist = length(sub(point(d), point(c)))
                if not lo <= dist <= hi or w.terrain(d) < 100: continue
                r = CATALOG[p['what']]['look']['radius']
                if any(length(sub(point(d), point(q['d']))) < r + w.look_of(q)['radius'] + 1_500 for q in bodies.values()
                       if not w.phys_of(q)['movable'] or q['id'] == 'agent'): continue
                ids.append(body(p['what'], d, scatter=True)); k += 1
        else:
            if kind not in CATALOG: raise ValueError(f'unknown kind {kind!r}')
            c = _dir(p['lat'], p['lon']); sz = {k: mm(size[k]) for k in ('radius', 'height') if k in size}
            extra = {'phys': {'mass': int(p['mass'] * 1000)}} if 'mass' in p else {}
            if 'marks' in p: extra['marks'] = list(p['marks'])
            ids.append(body(kind, c, h=_heading(c, p.get('heading')), size=sz or None, **extra))
        names[p['name']] = ids
    for p in spec['places']:
        for other in p.get('wires', []):
            a, b = names[p['name']][0], names[other][0]; pair = sorted([a, b])
            if pair not in state['wires']: state['wires'].append(pair)
    state['wires'].sort()
    placed = [b for i, b in bodies.items() if i.startswith('p') and not b.get('scatter')]
    for i in sorted(bodies):
        b = bodies[i]
        if not i.startswith('b') or b['comp'] not in SCENERY: continue
        r = CATALOG[b['comp']]['look']['radius']
        if any(length(sub(point(b['d']), point(q['d']))) < r + w.look_of(q)['radius'] + 500 for q in placed):
            del bodies[i]; state['initial'].pop(i, None)
    for i in sorted(bodies):                       # tablets placed without marks name the scripted kinds within 6 m
        b = bodies[i]
        if not i.startswith('p') or b['comp'] != 'tablet' or 'marks' in b: continue
        near = sorted({q['comp'] for q in bodies.values() if q is not b and q['comp'] in state['alphabet'] and q['comp'] != 'tablet'
                       and length(sub(point(q['d']), point(b['d']))) <= 6_000})
        b['marks'] = [state['alphabet'][k] for k in near]
    for i in sorted(bodies):                       # placed movables rest on what is under them (a bench, a deck)
        b = bodies[i]
        if i.startswith('p') and w.phys_of(b)['movable']:
            top = w.terrain(b['d'])
            for s in bodies.values():
                if s is not b and s['comp'] in SURFACES and \
                        length(sub(point(b['d']), point(s['d']))) < w.look_of(s)['radius'] + w.look_of(b)['radius'] // 2:
                    top = max(top, s['alt'] + w.look_of(s)['height'])
            b['alt'] = top; state['initial'][i]['alt'] = top
    _separate(w)
    return state


def _separate(w):
    """Placed movable bodies that overlap a static one are moved out along the line between their axes (a fixed
    order, a few passes), and that becomes their starting pose: the world starts at rest, not in a recovery loop."""
    from .core import add, div, mul, norm, tangent
    st = w.state; statics = [b for b in st['bodies'].values() if not w.phys_of(b)['movable']]
    for _ in range(6):
        moved = False
        for i in sorted(st['bodies']):
            b = st['bodies'][i]
            if not w.phys_of(b)['movable'] or i == 'agent': continue
            for s in statics:
                gap = w.look_of(b)['radius'] + w.look_of(s)['radius'] + 20; diff = tangent(sub(point(b['d']), point(s['d'])), b['d'])
                dist = length(diff)
                if dist < gap and b['alt'] < s['alt'] + w.look_of(s)['height'] and s['alt'] < b['alt'] + w.look_of(b)['height']:
                    n = norm(diff) if dist else initial_heading(b['d'])
                    b['d'] = norm(add(point(b['d']), div(mul(n, gap - dist), U))); moved = True
        if not moved: break
    for i, b in st['bodies'].items():
        if w.phys_of(b)['movable'] and i in st['initial']:
            st['initial'][i].update(d=list(b['d']), alt=b['alt'])


PLANET = Path(__file__).with_name('planet_places.json')


def from_planet(spec):
    """The Godot planet's place list (track D, planet/PLACES_CORE.json) in this module's format. Mapped here:
    wall width -> thickness; weight -> a movable `weight` with its mass (5, 10, 20 kg by size); gear_train -> a crank
    and two gears (ratios 2:1 then 1:2); balance pans 0.7 m either side, across a north heading (pans north and
    south of the beam); panel_inactive -> an inert `screen`; tree -> 40 scattered trees 6.1 m to 6 degrees from the
    grove's centre; grove stones get one mark each, naming their height class (three new symbols 24 to 26: a quiet
    regularity to be found); other tablets name the scripted kinds within 6 m."""
    out = []; weights = sorted((p for p in spec['places'] if p['kind'] == 'weight'), key=lambda p: p['size'].get('radius', 0))
    masses = {p['name']: m for p, m in zip(weights, (5, 10, 20))}
    grove = sorted({p['size'].get('height') for p in spec['places'] if p['name'].startswith('grove.tablet')})
    for p in spec['places']:
        q = {k: v for k, v in p.items() if k != 'behaviour'}; k = p['kind']; size = dict(p.get('size', {}))
        if k == 'wall': size['thickness'] = size.pop('width', 0.6)
        elif k == 'weight': q['mass'] = masses[p['name']]
        elif k == 'gear_train': q['kind'] = 'gears'; q['ratios'] = [[2, 1], [1, 2]]
        elif k == 'balance': q['heading'] = 90; size['span'] = 0.7
        elif k == 'panel_inactive': q['kind'] = 'screen'
        elif k == 'tree':
            q.update(kind='scatter', what='tree', count=40); size = {'clear': 6.1, 'within': 6 * 3.49}
        if p['name'].startswith('grove.tablet'): q['marks'] = [24 + grove.index(p['size'].get('height'))]
        q['size'] = size; out.append(q)
    return {'places': out}


def planet_spec():
    """The planet's places as committed here (a copy of planet/PLACES_CORE.json, track D commit 5c2d28a), converted."""
    return from_planet(json.loads(PLANET.read_text(encoding='utf-8')))


def offset_h(c, h, right_mm):
    """Direction `right_mm` to the right of heading h at c."""
    from .core import add, cross, div, mul, norm
    return norm(add(point(c), div(mul(div(cross(h, c), U), right_mm), U)))


def forward(c, h, mm):
    from .core import add, div, mul, norm
    return norm(add(point(c), div(mul(h, mm), U)))
