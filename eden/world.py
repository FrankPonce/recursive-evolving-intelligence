"""EDEN-0: a lightweight deterministic symbolic microworld (COGNITION-1 / EDEN-0, 2026-12-21). Independent of `rei`.

Interface (the only thing an agent may use):
    env = World(level, family_seed); env.reset(layout_seed) -> observation
    env.observe() -> observation          env.available_actions() -> [0..A-1]
    env.step(action) -> (observation, outcome)        outcome: {'goal': 0/1}
    env.snapshot() / env.restore(snap)    env.replay(actions) (deterministic)
An observation is a typed, neutral structure (no names of objects or rules):
    {'agent': [x, y], 'grid': [[code, ...], ...] (rows y, columns x), 'scalars': [int, ...]}
Cell codes are neutral integers. The meaning of codes, of action ids and of state changes is PRIVATE to the world and
differs between world families (family_seed); layouts differ between layout seeds inside a family.

Private physics of a family (never exposed):
  - action ids 0..3 are a random permutation of the four unit displacements;
  - movement into a cell is blocked when the cell's code is in the family's blocking set (and off the grid);
  - E2: entering a cell with the family's switch code toggles a persistent bit (scalar 0), and gate cells render as the
    family's "open gate" code while the bit is 1, otherwise as the "closed gate" code (which blocks).
  - EB (a different mechanism, for concept transfer): a column of water cells (always blocking) splits the grid with the
    target on the far side; one cell of the column is a bridge that renders 'down' (blocking) until the bit is 1 and
    'up' (passable) after; entering the family's plate cell SETS the bit to 1 (a latch, not a toggle). Seven roles.
Levels: E0 movement (no obstacles), E1 obstacles, E2 switch + gate (persistent state), EB plate + bridge. The goal of a layout is to reach
the cell holding the family's target code (the target is visible in the grid; reaching it is outcome goal = 1).
Codes are permuted per family too, so "which code blocks" must be discovered, not assumed.
"""
from __future__ import annotations

import copy
import random

W, H = 6, 6
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
ROLES = ('free', 'target', 'switch', 'gate_open', 'wall', 'gate_closed')     # private role names (never observed)
ROLES_B = ('free', 'target', 'plate', 'bridge_up', 'wall', 'bridge_down', 'water')


class World:
    def __init__(self, level='E2', family_seed=0):
        if level not in ('E0', 'E1', 'E2', 'EB'):
            raise ValueError('levels E0-E2 and EB are implemented')
        self.level = level
        rng = random.Random(10_000 + family_seed)
        self._act = DIRS[:]; rng.shuffle(self._act)                         # action id -> displacement (private)
        roles = ROLES_B if level == 'EB' else ROLES
        codes = list(range(len(roles))); rng.shuffle(codes)
        self._code = dict(zip(roles, codes))                                # role -> neutral code (private)
        self._block = {self._code['wall'], self._code['gate_closed']} if level != 'EB' else \
            {self._code['wall'], self._code['bridge_down'], self._code['water']}
        self.family_seed = family_seed
        self._s = None

    # ---- generation ------------------------------------------------------------------------------------------------
    def reset(self, layout_seed=0):
        rng = random.Random(20_000 + 97 * self.family_seed + layout_seed)
        while level_b := (self.level == 'EB'):
            cx = rng.randrange(2, W - 2); by = rng.randrange(H)               # the channel column and its bridge row
            left = [(x, y) for y in range(H) for x in range(cx)]; right = [(x, y) for y in range(H) for x in range(cx + 1, W)]
            rng.shuffle(left); rng.shuffle(right)
            if rng.random() < 0.5:
                left, right = right, left
            agent, plate, target = left[0], left[1], right[0]
            walls = set(left[2:4]) | set(right[1:3])
            s = {'agent': list(agent), 'target': target, 'walls': walls, 'switch': plate, 'gates': set(),
                 'water': {(cx, y) for y in range(H) if y != by}, 'bridge': (cx, by), 'bit': 0}
            self._s = s
            if self._solvable():
                return self.observe()
            layout_seed += 1000
            rng = random.Random(20_000 + 97 * self.family_seed + layout_seed)
        while True:
            cells = [(x, y) for y in range(H) for x in range(W)]
            rng.shuffle(cells)
            agent, target = cells[0], cells[1]
            walls = set(cells[2:2 + (7 if self.level in ('E1', 'E2') else 0)])
            sw, gates = None, set()
            if self.level == 'E2':
                sw = cells[9]
                # a gate cell that separates the target: the target's free neighbours become gates
                gates = {(target[0] + dx, target[1] + dy) for dx, dy in DIRS
                         if 0 <= target[0] + dx < W and 0 <= target[1] + dy < H} - {agent, sw}
                walls -= gates
            s = {'agent': list(agent), 'target': target, 'walls': walls, 'switch': sw, 'gates': gates, 'bit': 0}
            self._s = s
            if self._solvable():
                return self.observe()
            layout_seed += 1000
            rng = random.Random(20_000 + 97 * self.family_seed + layout_seed)

    def _solvable(self):
        from collections import deque
        s0 = self.snapshot()
        start = (tuple(self._s['agent']), self._s['bit'])
        seen, q = {start}, deque([start])
        ok = False
        while q:
            (p, bit) = q.popleft()
            self._s['agent'], self._s['bit'] = list(p), bit
            for a in range(4):
                snap = self.snapshot()
                _, out = self.step(a)
                k = (tuple(self._s['agent']), self._s['bit'])
                if out['goal']:
                    ok = True
                if k not in seen:
                    seen.add(k); q.append(k)
                self.restore(snap)
        self.restore(s0)
        return ok

    # ---- interface -------------------------------------------------------------------------------------------------
    def _cell(self, x, y):
        s, c = self._s, self._code
        if self.level == 'EB':
            if (x, y) == s['target']:
                return c['target']
            if (x, y) in s['walls']:
                return c['wall']
            if (x, y) == s['switch']:
                return c['plate']
            if (x, y) in s['water']:
                return c['water']
            if (x, y) == s['bridge']:
                return c['bridge_up'] if s['bit'] else c['bridge_down']
            return c['free']
        if (x, y) == s['target']:
            return c['target']
        if (x, y) in s['walls']:
            return c['wall']
        if (x, y) == s['switch']:
            return c['switch']
        if (x, y) in s['gates']:
            return c['gate_open'] if s['bit'] else c['gate_closed']
        return c['free']

    def observe(self):
        s = self._s
        return {'agent': list(s['agent']), 'grid': [[self._cell(x, y) for x in range(W)] for y in range(H)],
                'scalars': [s['bit']]}

    def available_actions(self):
        return [0, 1, 2, 3]

    def step(self, action):
        if action not in (0, 1, 2, 3):
            raise ValueError('unknown action')
        s = self._s
        dx, dy = self._act[action]
        x, y = s['agent'][0] + dx, s['agent'][1] + dy
        if 0 <= x < W and 0 <= y < H and self._cell(x, y) not in self._block:
            s['agent'] = [x, y]
            if self.level == 'E2' and (x, y) == s['switch']:
                s['bit'] = 1 - s['bit']
            elif self.level == 'EB' and (x, y) == s['switch']:
                s['bit'] = 1
        return self.observe(), {'goal': int(tuple(s['agent']) == s['target'])}

    def snapshot(self):
        return copy.deepcopy(self._s)

    def restore(self, snap):
        self._s = copy.deepcopy(snap)

    def replay(self, layout_seed, actions):
        obs = self.reset(layout_seed); trace = []
        for a in actions:
            obs2, out = self.step(a); trace.append((obs, a, obs2, out)); obs = obs2
        return trace

    def render(self):
        """Optional text inspector (neutral codes only)."""
        o = self.observe(); ax, ay = o['agent']
        return '\n'.join(' '.join('@' if (x, y) == (ax, ay) else str(o['grid'][y][x]) for x in range(W)) for y in range(H))
