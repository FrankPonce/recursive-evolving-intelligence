"""EDEN-1 P0: REI inhabiting a continuous world through egocentric object percepts (environment-independent).

Typed observation in (the 'egocentric object percept' schema; any environment may produce it):
    {'tick': int, 'self': {'speed': [fwd, right], ...}, 'seen': [{'id': token, 'at': [fwd, right, up] (mm from the eye
     along the gaze), 'radius', 'height', 'shape', 'colour', 'state'?}], 'touch': [{'id', 'at'}], 'heard': [...]}
Actions out: (verb, args) from the environment's `verbs()` (here: move fwd, turn steps, push, wait).
REI never sees the environment's code, catalog, physics or names; tokens are anonymous and stable.

What REI learns, all from its own observations:
  * a self-motion model: radians of view rotation per turn step (from how seen things move after its own turns);
  * object permanence: a belief about every object it has seen, carried by the measured motion of the scene (a rigid
    2D fit over objects seen before and after an act); an unseen object is classed occluded (and by which object),
    out of view, or missing; on re-finding it the prediction error is recorded;
  * an interaction rule: whether a push displaces an object, as an executable program over its look, from competing
    hypotheses synthesized by REI's synthesizers (rei/worldmodel.py Component: LANG-2b, COND, COVER, COVER-4),
    eliminated / revised by outcomes. Objects to push are chosen by hypothesis disagreement + unseen looks (ACTIVE-1).
Taught (labelled 'taught' in every trace): the motor skills approach / detour / stop / push-and-watch, and the
activity menu (scan, investigate an object). Choices among them are REI's ('agent'). No puzzle strategy is encoded.
"""
import json
import math
import random
import time

import numpy as np

from rei import engine as _engine  # noqa: F401  (engine/ on sys.path)
from rei import worldmodel as WM
from rei.perception import project
from rei.vision import learner, learner_from_state

FOV = math.radians(60)
VIEW = 40_000
SAME_POS = 150          # mm: belief bookkeeping (moved on its own)
PUSH_MOVED = 25         # mm: displacement relative to the scene that counts as moved by a push
WALK = 1000


def _bearing(at): return math.atan2(at[1], at[0])
def _dist(at): return math.hypot(at[0], at[1])


def _fit(pairs):
    """Rigid 2D transform (rotation th, translation t) mapping before -> after positions; least squares (Procrustes)."""
    n = len(pairs)
    ax = sum(p[0][0] for p in pairs) / n; ay = sum(p[0][1] for p in pairs) / n
    bx = sum(p[1][0] for p in pairs) / n; by = sum(p[1][1] for p in pairs) / n
    s = c = 0.0
    for (p, q) in pairs:
        px, py, qx, qy = p[0] - ax, p[1] - ay, q[0] - bx, q[1] - by
        c += px * qx + py * qy; s += px * qy - py * qx
    th = math.atan2(s, c)
    return th, (bx - (ax * math.cos(th) - ay * math.sin(th)), by - (ax * math.sin(th) + ay * math.cos(th)))


def _apply(T, p):
    th, (tx, ty) = T
    return [p[0] * math.cos(th) - p[1] * math.sin(th) + tx, p[0] * math.sin(th) + p[1] * math.cos(th) + ty]


class Mind:
    VERSION = 1

    def __init__(self):
        self.objects = {}           # token -> memory
        self.symbols = {}           # shape -> small int (order of first sight: REI's own coding)
        self.push = WM.Component('push_moves', ['shape', 'radius', 'height'], synths=('cover', 'rank'), finite=True)
        # shape is REI's own code for a category, so only decision-tree synthesizers (equality / threshold tests, no
        # arithmetic on codes) propose push rules; every distinct look is a table entry (finite regime)
        self.turn_samples = []      # radians per step, measured
        self.journal = []           # events to emit (drained by the host)
        self.activity = None        # {'kind', 'target', 'phase', 'by', ...}
        self.last = None            # previous observation
        self.last_act = None
        self.blocked = 0
        self.order = 0
        self.stats = {'acts': 0, 'refound': 0, 'lost': 0, 'pushes': 0}
        self.prior = None           # related prior knowledge (a schema from another world), shown to viewers
        self.look_policy = 'own'    # 'own': her estimate decides; 'never' / 'always': experiment controls only
        self.look = None            # a closer look in progress: what she saw first and why she went
        self.look_shift = [0.3, 2]  # how much a closer look has changed her top-two gap: [mean, count] (prior 0.3, 2)
        self.vision = learner('incremental', encoder='full')   # learns from her eye frames what touching a region of the image does
        self.menu = ('investigate', 'touch', 'look', 'scan')   # the taught activity menu (a lesson may narrow it: scripted)
        self.frame = None           # the visual observation consumed at the current decision (generic, rei/perception.py)
        self.decision = None        # the visual evidence behind the current choice (for the journal and her panel)
        self.rng = random.Random(0)  # breaks exact ties between equally valued choices
        self.vision_cpu = 0.0       # process seconds spent encoding / predicting / learning from images

    # ------------------------------------------------------------------------------------------------ journal
    def emit(self, kind, by='agent', **kw):
        self.order += 1
        self.journal.append({'schema': 'rei-observe-v1', 'order': self.order, 'kind': kind, 'by': by,
                             'tick': (self.last or {}).get('tick'), **kw})

    # ------------------------------------------------------------------------------------------------ perception
    def _look(self, s):
        return {'shape': s['shape'], 'colour': list(s['colour']), 'radius': s['radius'], 'height': s['height']}

    def _code(self, shape):
        if shape not in self.symbols:
            self.symbols[shape] = len(self.symbols)
        return self.symbols[shape]

    def turn_rate(self):
        if len(self.turn_samples) < 3:
            return None
        v = sorted(self.turn_samples); return v[len(v) // 2]

    def perceive(self, obs):
        """Update beliefs from one observation (after the last act)."""
        seen = {s['id']: s for s in obs['seen']}
        prev = self.last
        T = None
        if prev is not None:
            pairs = [(self.objects[t]['at'], seen[t]['at'][:2]) for t in seen
                     if t in self.objects and self.objects[t]['status'] == 'visible' and not self.objects[t].get('moved_recently')]
            if len(pairs) >= 3:
                T = _fit(pairs)
                for _ in range(2):            # drop things that moved on their own (outliers) and refit
                    keep = [p for p in pairs if math.dist(_apply(T, p[0]), p[1]) < 300]
                    if len(keep) >= 3 and len(keep) < len(pairs):
                        pairs = keep; T = _fit(pairs)
                spread = max(math.dist(p[1], q[1]) for p in pairs for q in pairs)
                rms = math.sqrt(sum(math.dist(_apply(T, p[0]), p[1]) ** 2 for p in pairs) / len(pairs))
                if spread < 2000 or rms > 250:  # ill-conditioned (a few close things, e.g. facing a wall)
                    T = None
            fit_ok = T is not None
            if T is None:                     # fall back to the self-motion model: learned turn rate, felt speed
                T = self._predicted_motion(prev, obs)
            if fit_ok and self.last_act and self.last_act[0] == 'turn' and self.last_act[1].get('steps'):
                if abs(T[1][0]) + abs(T[1][1]) < 400:   # a turn on the spot: the scene rotated by -rate * steps
                    self.turn_samples.append(-T[0] / self.last_act[1]['steps'])
                    if len(self.turn_samples) == 3:
                        self.emit('KNOWLEDGE_ACQUIRED', mechanism='self-motion', rule='turn',
                                  outputs={'rad_per_step': round(self.turn_rate(), 5),
                                           'steps_per_turn': round(2 * math.pi / abs(self.turn_rate()), 1)},
                                  inputs={'samples': len(self.turn_samples)})
        for t, mem in self.objects.items():                 # carry beliefs of unseen things by the scene's motion
            if t not in seen and T is not None:
                mem['at'] = _apply(T, mem['at'])
        for t, s in seen.items():
            at = s['at'][:2]
            mem = self.objects.get(t)
            if mem is None:
                novel_shape = s['shape'] not in self.symbols
                self._code(s['shape'])
                self.objects[t] = {'look': self._look(s), 'at': list(at), 'status': 'visible', 'first': obs['tick'],
                                   'last': obs['tick'], 'n': 1, 'pushed': None}
                if novel_shape and prev is not None:
                    self.emit('MEMORY_ACTIVATED', mechanism='perception', outputs={'event': 'new object, unfamiliar look',
                              'token': t, 'look': self._look(s), 'at_mm': [round(at[0]), round(at[1])]})
                continue
            if mem['status'] != 'visible':
                err = math.dist(mem['at'], at)
                self.stats['refound'] += 1
                self.emit('PREDICTION_FAILED' if err > 1000 else 'KNOWLEDGE_REUSED', mechanism='object permanence',
                          outputs={'event': 'refound', 'token': t, 'was': mem['status'], 'occluder': mem.get('occluder'),
                                   'belief_mm': [round(mem['at'][0]), round(mem['at'][1])], 'seen_mm': at,
                                   'error_mm': round(err), 'unseen_ticks': obs['tick'] - mem['last']})
            moved = T is not None and mem['status'] == 'visible' and math.dist(_apply(T, mem['at']), at) > SAME_POS
            mem.update(at=list(at), status='visible', last=obs['tick'], n=mem['n'] + 1, occluder=None)
            mem['moved_recently'] = bool(moved)
        for t, mem in self.objects.items():                 # every remembered thing not seen now: why not?
            if t in seen:
                continue
            was = mem['status']
            mem['status'], mem['occluder'] = self._why_unseen(mem, seen)
            if was == 'visible' and (t == (self.activity or {}).get('target') or self._interesting(mem)) \
                    and mem['status'] != 'out_of_view':
                self.stats['lost'] += 1
                self.emit('MEMORY_RETRIEVED', mechanism='object permanence',
                          outputs={'event': 'lost from view', 'token': t, 'status': mem['status'], 'occluder': mem['occluder'],
                                   'occluder_look': self.objects[mem['occluder']]['look'] if mem['occluder'] else None,
                                   'belief_mm': [round(mem['at'][0]), round(mem['at'][1])]})
        self.last = obs

    def _displacement(self, a):
        """How far the pushed thing moved relative to the scene (the other things seen before and after the push)."""
        mem = self.objects.get(a['target'])
        if mem is None or mem['status'] != 'visible':
            return None
        pairs = [(a['scene'][t], self.objects[t]['at']) for t in a['scene'] if self.objects[t]['status'] == 'visible']
        if len(pairs) >= 3:
            T = _fit(pairs)
            keep = [p for p in pairs if math.dist(_apply(T, p[0]), p[1]) < 100]
            if len(keep) >= 3:
                T = _fit(keep)
            return math.dist(_apply(T, a['before']), mem['at'])
        if pairs:                                      # one or two references: translation only (no turn while pushing)
            tx = sum(q[0] - p[0] for p, q in pairs) / len(pairs); ty = sum(q[1] - p[1] for p, q in pairs) / len(pairs)
            return math.dist([a['before'][0] + tx, a['before'][1] + ty], mem['at'])
        return math.dist(a['before'], mem['at'])

    def _predicted_motion(self, prev, obs):
        """The scene's motion predicted from REI's own self-model: rotation = -(learned rad per step) * steps of a turn,
        translation = minus the felt forward / sideways speed times the ticks elapsed (mean of before and after)."""
        th = 0.0
        if self.last_act and self.last_act[0] == 'turn' and self.turn_rate() is not None:
            th = -self.turn_rate() * self.last_act[1].get('steps', 0)
        dt = obs['tick'] - prev['tick']
        f = (prev['self']['speed'][0] + obs['self']['speed'][0]) / 2 * dt
        r = (prev['self']['speed'][1] + obs['self']['speed'][1]) / 2 * dt
        return (th, (-f, -r))

    def _why_unseen(self, mem, seen):
        f, r = mem['at']; d = math.hypot(f, r)
        if d > VIEW or f <= 0 or abs(math.atan2(r, f)) > FOV:
            return 'out_of_view', None
        b = math.atan2(r, f)
        best = None
        for t, s in seen.items():
            sd = _dist(s['at'])
            if sd < d and abs(_bearing(s['at']) - b) < math.atan2(s['radius'] + mem['look']['radius'] * 0.5, max(sd, 1)):
                if best is None or sd < best[0]:
                    best = (sd, t)
        return ('occluded', best[1]) if best else ('missing', None)

    def _interesting(self, mem):
        return mem['pushed'] is None and self.push.unseen(self._row(mem))

    def _row(self, mem):
        lk = mem['look']; return {'shape': self._code(lk['shape']), 'radius': lk['radius'], 'height': lk['height']}

    # ------------------------------------------------------------------------------------------------ choosing
    def value(self, t, mem):
        """ACTIVE-1 value of investigating (pushing) object t, with each term's contribution: disagreement of the
        push-rule hypotheses on its look, + 1 if that look was never pushed, + rarity of its look, - walking cost."""
        if mem['pushed'] is not None or mem['status'] == 'missing':
            return 0.0, {}
        row = self._row(mem)
        preds = self.push.predict_all(row)
        ent = 0.0
        if len(preds) > 1:
            n = len(preds)
            for v in set(map(repr, preds)):
                p = sum(1 for x in preds if repr(x) == v) / n; ent -= p * math.log2(p)
        same = sum(1 for m in self.objects.values() if m['look']['shape'] == mem['look']['shape'])
        terms = {'disagreement': round(ent, 3), 'never_pushed_look': 1.0 if self.push.unseen(row) else 0.0,
                 'rarity': round(1.0 / same, 3), 'walking_cost': round(-_dist(mem['at']) / 25_000, 3)}
        return sum(terms.values()), terms

    WHY = {'disagreement': 'my push hypotheses disagree about what it will do',
           'never_pushed_look': "I've never pushed something with this appearance",
           'rarity': 'few things I know look like it',
           'expected_sound': 'I expect touching it to make a sound',
           'visual_novelty': "I've never touched anything that looks like this"}

    def _why(self, terms):
        pos = {k: v for k, v in terms.items() if v > 0}
        if not pos:
            return 'nothing scored above zero'
        top = max(pos, key=pos.get)
        return f"{self.WHY.get(top, top)} ({', '.join(f'{k} {v:+.2f}' for k, v in terms.items())})"

    def touch_candidates(self):
        """Visual choice: every object within 6 m whose region lies in the consumed frame, valued by the learner."""
        obs, fr = self.last, self.frame
        if fr is None or obs is None or fr.get('timestamp') != obs.get('tick'):
            return []
        c0 = time.process_time(); out = []
        for s in obs['seen']:
            if _dist(s['at']) > 6_000 or self.objects.get(s['id'], {}).get('touched'):
                continue
            box = project(fr, s)
            if box is None or box[2] - box[0] < 3 or box[3] - box[1] < 6 or box[0] < 0 or box[1] < 0 or \
                    box[2] > fr['width'] or box[3] > fr['height']:
                continue                                # only objects fully in view
            z = self.vision.encode(fr, box); p = self.vision.predict(z); nov = self.vision.novelty(z)
            terms = {'expected_sound': round(p, 3), 'visual_novelty': round(0.4 * nov, 3),   # a look never acted on is
                                                                                         # worth trying (generalizations
                                                                                         # from other looks are not evidence)
                     'walking_cost': round(-_dist(s['at']) / 25_000, 3)}
            out.append({'token': s['id'], 'box': box, 'p_sound': round(p, 3), 'novelty': round(nov, 3),
                        'value': round(sum(terms.values()), 3), 'terms': terms, 'z': z})
        self.vision_cpu += time.process_time() - c0
        return out

    def wants_frame(self):
        """True at a decision point: the host should attach a frame of the current tick to the next observation."""
        a = self.activity
        return 'touch' in self.menu and (a is None or a.get('done') is True or a.get('want_view') is True)

    LOOK_NEAREST = 2_500        # mm: closer than this, things off to the side are seen too much at an angle to compare
    LOOK_COST = 0.05            # value of the acts a closer look takes (about 10 of them)

    def look_value(self, cands):
        """What a closer look is worth before touching: she compares her top two options. If their gap is smaller than
        closer looks have moved such gaps so far (her own running mean), a look may change the choice; the expected
        gain is half the difference, minus the walking cost. An untrained predictor cannot be changed by a view."""
        if 'look' not in self.menu or len(cands) < 2 or self.look is not None:
            return None
        a, b = sorted(cands, key=lambda c: (-c['value'], c['token']))[:2]
        gap = a['value'] - b['value']; shift = self.look_shift[0]
        worth = round(0.5 * max(0.0, shift - gap) - self.LOOK_COST, 4)
        go = {'own': worth > 0 and len(self.vision.memories) > 0, 'always': True, 'never': False}[self.look_policy]
        at = [self.objects[c['token']]['at'] for c in (a, b) if c['token'] in self.objects]
        if len(at) == 2 and math.hypot(at[0][0] + at[1][0], at[0][1] + at[1][1]) / 2 < self.LOOK_NEAREST + 300:
            go = False                                       # already about as close as a look would take her
        return {'pair': [a['token'], b['token']], 'gap': round(gap, 4), 'expected_shift': round(shift, 4), 'worth': worth, 'go': go}

    def _after_look(self, cands):
        """The closer view next to the first one; what it changed updates how much she expects from looks."""
        lk, self.look = self.look, None
        by = {c['token']: c for c in cands}; a, b = lk['pair']
        rec = {**lk, 'closer': [{k: v for k, v in c.items() if k not in ('z', 'terms')} for c in cands],
               'closer_frame_id': self.frame['id'] if self.frame else None, 'complete': a in by and b in by}
        if rec['complete']:
            rec['gap_after'] = round(by[a]['value'] - by[b]['value'], 4)
            change = abs(rec['gap_after'] - lk['gap']); m, n = self.look_shift
            self.look_shift = [(m * n + change) / (n + 1), n + 1]
            rec.update(change=round(change, 4), new_expected_shift=round(self.look_shift[0], 4))
        return rec

    def choose(self):
        """Pick the next activity (REI's choice among the taught menu), with the contribution of each value term."""
        if self.turn_rate() is None:
            return {'kind': 'scan', 'left': 6, 'by': 'agent', 'why': 'self-motion unknown: turning teaches the turn rate'}
        opts = []
        if 'investigate' in self.menu:
            for t, m in self.objects.items():
                v, terms = self.value(t, m)
                if v > 0:
                    opts.append((v, 'investigate', t, terms, None))
        if 'touch' in self.menu:
            cands = self.touch_candidates()
            looked = self._after_look(cands) if self.look is not None else None
            lv = self.look_value(cands) if looked is None else None
            if lv and lv['go'] and all(o[0] <= max(c['value'] for c in cands) for o in opts):   # touching is what is at stake
                first = [{k: v for k, v in c.items() if k not in ('z', 'terms')} for c in cands]
                self.look = {**lv, 'first': first, 'first_frame_id': self.frame['id'], 'first_choice': lv['pair'][0],
                             'views': {c['token']: [float(x) for x in c['z']] for c in cands}}
                self.emit('CANDIDATE_SELECTED', mechanism='look closer', inputs={'frame_id': self.frame['id'],
                          'timestamp': self.frame['timestamp']}, outputs={**lv, 'first': first},
                          rule='half of (expected change of the gap - gap) - cost of walking > 0')
                return {'kind': 'look', 'target': lv['pair'][0], 'phase': 'walk', 'by': 'agent', 'value': lv['worth'],
                        'why': f"I can't tell these two apart well enough (gap {lv['gap']:.2f}); a closer look has changed such "
                               f"gaps by {lv['expected_shift']:.2f} so far", 'pair': lv['pair'], 'steps': 0}
            for c in cands:
                opts.append((c['value'], 'touch', c['token'], c['terms'], c))
            if cands:
                self.decision = {'frame_id': self.frame['id'], 'timestamp': self.frame['timestamp'], 'source': self.frame['source'],
                                 'candidates': [{k: v for k, v in c.items() if k != 'z'} for c in cands],
                                 'look': {k: v for k, v in looked.items() if k != 'views'} if looked else None,
                                 'look_value': lv}
        if opts:
            best = max(o[0] for o in opts)
            tied = sorted([o for o in opts if best - o[0] < 0.05], key=lambda o: (o[1], o[2]))
            v, kind, t, terms, c = tied[self.rng.randrange(len(tied))] if len(tied) > 1 else tied[0]
            rule = 'max value over the activity menu' + (f'; {len(tied)} within 0.05: seeded coin' if len(tied) > 1 else '')
            if kind == 'touch':
                self.decision.update(chosen=t, rule=rule)
                views = [[float(x) for x in c['z']]]
                if looked:
                    self.decision['look']['changed_choice'] = t != looked['first_choice']
                    if t in looked['views']:
                        views.insert(0, looked['views'][t])
                self.emit('CANDIDATE_SELECTED', mechanism='vision', inputs={'frame_id': self.frame['id'],
                          'timestamp': self.frame['timestamp']}, outputs=dict(self.decision), rule=rule)
                return {'kind': 'touch', 'target': t, 'phase': 'touch_approach', 'by': 'agent', 'value': round(v, 3),
                        'terms': terms, 'why': self._why(terms), 'z': [float(x) for x in c['z']], 'views': views, 'p_sound': c['p_sound'],
                        'frame_id': self.frame['id'], 'timestamp': self.frame['timestamp'], 'heard': 0}
            return {'kind': 'investigate', 'target': t, 'phase': 'approach', 'by': 'agent', 'value': round(v, 3),
                    'terms': terms, 'why': self._why(terms)}
        return {'kind': 'scan', 'left': 4, 'by': 'agent', 'why': 'nothing informative in memory: look around'}

    # ------------------------------------------------------------------------------------------------ acting
    def step(self, obs):
        """One decision: perceive, keep or change activity, return (verb, args, by)."""
        self.frame = obs.get('vision')
        self.perceive(obs)
        a = self.activity
        if a is None or a.get('done'):
            a = self.activity = self.choose()
            self.emit('STRATEGY_STARTED', mechanism='activity selection', outputs={k: v for k, v in a.items() if k not in ('by', 'z', 'views')},
                      rule='max value over the activity menu')
        verb = self._skill(obs, a)
        if a.get('done'):
            self.emit('STRATEGY_FINISHED', by='taught', mechanism='activity', outputs={'kind': a['kind'], 'target': a.get('target'),
                                                                                       'result': a.get('result')})
        self.stats['acts'] += 1
        self.last_act = verb
        return verb

    def _turn_steps(self, angle):
        rate = self.turn_rate() or (2 * math.pi / 256)
        return max(-64, min(64, round(angle / rate)))

    def _skill(self, obs, a):
        sp = obs['self']['speed'][0]
        if a['kind'] == 'scan':
            a['left'] -= 1
            if a['left'] <= 0:
                a['done'] = True; a['result'] = 'scanned'
            return ('turn', {'steps': 16}, 'taught')
        mem = self.objects.get(a['target'])
        if a['kind'] == 'touch':
            return self._touch(obs, a, mem, sp)
        if a['kind'] == 'look':
            return self._look_closer(a)
        if a['phase'] == 'approach':
            if mem is None or mem['status'] == 'missing':
                a['done'] = True; a['result'] = 'lost'; return ('move', {'fwd': 0}, 'taught')
            f, r = mem['at']; d = math.hypot(f, r); b = math.atan2(r, f)
            reach = mem['look']['radius'] + 300 + 550
            if d <= reach and abs(b) < math.radians(12):
                a['phase'] = 'settle'; a['wait'] = 0; return ('move', {'fwd': 0}, 'taught')
            if a.get('detour', 0) > 0:
                a['detour'] -= 1
                return ('move', {'fwd': WALK}, 'taught')
            if self.last_act and self.last_act[0] == 'move' and self.last_act[1]['fwd'] > 0 and sp < 8 and d > reach:
                self.blocked += 1
            else:
                self.blocked = 0
            if self.blocked >= 2:                      # blocked: step aside (towards the side the target lies on)
                self.blocked = 0; a['detour'] = 3
                self.emit('STRATEGY_STARTED', by='taught', mechanism='detour', outputs={'target': a['target'], 'reason': 'blocked'})
                return ('turn', {'steps': self._turn_steps(math.radians(60) * (1 if r >= 0 else -1))}, 'taught')
            if abs(b) > math.radians(8):
                return ('turn', {'steps': self._turn_steps(b)}, 'taught')
            return ('move', {'fwd': WALK if d > reach + 1500 else 400}, 'taught')
        if a['phase'] == 'settle':                     # wait until standing still, then push
            a['wait'] += 1
            if abs(sp) <= 1 or a['wait'] > 6:
                row = self._row(mem); preds = self.push.predict_all(row)
                a['before'] = list(mem['at']); a['phase'] = 'watch'; a['watch'] = 3
                a['scene'] = {t: list(m['at']) for t, m in self.objects.items() if m['status'] == 'visible' and t != a['target']}
                self.emit('HYPOTHESES_DISAGREE' if len(set(map(repr, preds))) > 1 else 'PROBE_GENERATED',
                          mechanism='push_moves', inputs={'token': a['target'], 'look': mem['look']},
                          outputs={'predictions': preds, 'hypotheses': len(self.push.hyps)})
                self.stats['pushes'] += 1
                return ('push', {}, 'taught')
            return ('wait', {}, 'taught')
        if a['phase'] == 'watch':
            a['watch'] -= 1
            if a['watch'] > 0:
                return ('wait', {}, 'taught')
            disp = self._displacement(a)
            if disp is None:                           # not seen after the push: the outcome is unknown, not evidence
                mem['pushed'] = 'unknown'; a['done'] = True; a['result'] = 'outcome not seen'
                self.emit('SOLUTION_VERIFIED', by='taught', mechanism='push outcome',
                          outputs={'token': a['target'], 'look': mem['look'], 'moved': None, 'reason': 'not seen after the push'})
                return ('wait', {}, 'taught')
            moved = int(disp > PUSH_MOVED)
            mem['pushed'] = moved
            before = len(self.push.hyps); log0 = len(self.push.log)
            self.push.add(self._row(mem), moved)
            for kind, detail in self.push.log[log0:]:
                self.emit('MODEL_REVISED' if kind in ('revision', 'eliminated') else 'KNOWLEDGE_ACQUIRED', mechanism='push_moves',
                          outputs={'what': kind, 'detail': detail, 'rule': self.rules()['push_moves']})
            self.emit('SOLUTION_VERIFIED', by='taught', mechanism='push outcome',
                      outputs={'token': a['target'], 'look': mem['look'], 'moved': moved,
                               'displacement_mm': None if disp is None else round(disp), 'hypotheses_before': before,
                               'hypotheses_after': len(self.push.hyps)})
            a['done'] = True; a['result'] = 'moved' if moved else 'did not move'
            return ('wait', {}, 'taught')
        a['done'] = True
        return ('wait', {}, 'taught')

    def context(self):
        """Learning runs inside REI's language and a work meter with a virtual clock (deterministic deadlines)."""
        return WM.learning_context()

    def summary(self):
        """REI's state for viewers, generated from its computational state: activity, hypotheses, evidence, plans."""
        a = self.activity or {}
        tgt = self.objects.get(a.get('target')) if a.get('target') else None
        p = self.push
        nxt = None
        if tgt is not None and a.get('kind') == 'investigate':
            preds = self.push.predict_all(self._row(tgt))
            nxt = {'experiment': f"push the {tgt['look']['shape']} (r {tgt['look']['radius']}, h {tgt['look']['height']})",
                   'predictions': preds, 'look_never_pushed': self.push.unseen(self._row(tgt))}
        return {'activity': {k: a.get(k) for k in ('kind', 'target', 'phase', 'why', 'value')}, 'next_experiment': nxt,
                'prior_knowledge': self.prior,
                'target_look': tgt['look'] if tgt else None, 'target_status': tgt['status'] if tgt else None,
                'push_rule': WM.pretty(p.hyps[0], p.vars) if p.hyps else None, 'push_competitors': len(p.hyps),
                'push_evidence': len(p.rows), 'symbols': self.symbols, 'turn_rate': self.turn_rate(),
                'objects': {'known': len(self.objects), 'visible': sum(m['status'] == 'visible' for m in self.objects.values()),
                            'occluded': sum(m['status'] == 'occluded' for m in self.objects.values())},
                'beliefs': [{'id': t, 'at': [round(m['at'][0]), round(m['at'][1])], 'status': m['status'], 'shape': m['look']['shape'],
                             'radius': m['look']['radius']} for t, m in self.objects.items()
                            if m['status'] != 'out_of_view' and math.hypot(*m['at']) < 30_000][:200],
                'stats': self.stats, 'decision': self.decision, 'visual_memories': len(self.vision.memories),
                'vision_cpu_s': round(self.vision_cpu, 3), 'why': a.get('why'), 'terms': a.get('terms')}

    def _look_closer(self, a):
        """Taught skill: walk toward the middle of the two things in question until twice as close, but not nearer
        than LOOK_NEAREST, facing it."""
        ms = [self.objects.get(t) for t in a['pair']]
        if any(m is None or m['status'] == 'missing' for m in ms) or a['steps'] > 30:
            a['done'] = True; a['result'] = 'could not get closer'
            return ('move', {'fwd': 0}, 'taught')
        f = sum(m['at'][0] for m in ms) / 2; r = sum(m['at'][1] for m in ms) / 2
        d = math.hypot(f, r); b = math.atan2(r, f); a.setdefault('from', d); a['steps'] += 1
        if d <= max(a['from'] / 2, self.LOOK_NEAREST):
            if abs(b) > math.radians(6):
                return ('turn', {'steps': self._turn_steps(b)}, 'taught')
            a['done'] = True; a['result'] = f"looked from {round(a['from'])} mm, now {round(d)} mm"
            return ('move', {'fwd': 0}, 'taught')
        if abs(b) > math.radians(6):
            return ('turn', {'steps': self._turn_steps(b)}, 'taught')
        return ('move', {'fwd': 600}, 'taught')

    def _touch(self, obs, a, mem, sp):
        """Taught skill: walk to the chosen object until touch reports contact, listen, learn the outcome."""
        if any(h['loud'] >= 4 and h['dir'] in (7, 0, 1) for h in obs['heard']):
            a['heard'] = 1                               # a loud sound from ahead while touching it
        touching = any(t['id'] == a['target'] for t in obs['touch'])
        if a['phase'] == 'touch_approach':
            a['steps'] = a.get('steps', 0) + 1
            if a.get('want_view'):                       # the second view she asked for on the way
                a['want_view'] = False
                s = next((x for x in obs['seen'] if x['id'] == a['target']), None)
                box = project(self.frame, s) if s and self.frame and self.frame.get('timestamp') == obs['tick'] else None
                if box and box[0] >= 0 and box[1] >= 0 and box[2] <= self.frame['width'] and box[3] <= self.frame['height']:
                    a['views'].append([float(x) for x in self.vision.encode(self.frame, box)])
            elif not a.get('asked_view') and mem is not None and math.hypot(*mem['at'][:2]) < 2_400:
                a['asked_view'] = a['want_view'] = True   # keep a close view too: views of one thing share its outcome
            if touching and not a.get('pressed'):        # touch is felt from 3 cm away: one more step makes real contact
                a['pressed'] = True
                return ('move', {'fwd': 600}, 'taught')
            if touching or a['steps'] > 60 or mem is None or mem['status'] == 'missing':
                a['phase'] = 'listen'; a['wait'] = 2; a['touched'] = touching; a['want_view'] = False
                return ('move', {'fwd': 0}, 'taught')
            f, r = mem['at']; b = math.atan2(r, f)
            if abs(b) > math.radians(6) and math.hypot(f, r) > 900:
                return ('turn', {'steps': self._turn_steps(b)}, 'taught')
            return ('move', {'fwd': 600}, 'taught')
        a['wait'] -= 1
        if a['wait'] > 0:
            return ('wait', {}, 'taught')
        c0 = time.process_time()
        y = a['heard']; before = self.vision.predict(np.asarray(a['z']))
        if a.get('touched'):
            for z in a.get('views') or [a['z']]:
                self.vision.learn(np.asarray(z), y, frame=a['frame_id'], timestamp=a['timestamp'], region=a['target'])
            if mem is not None:
                mem['touched'] = True
        self.vision_cpu += time.process_time() - c0
        self.emit('SOLUTION_VERIFIED', by='taught', mechanism='touch outcome',
                  outputs={'token': a['target'], 'touched': a.get('touched'), 'sound': y, 'predicted_p_sound': round(before, 3),
                           'frame_id': a['frame_id'], 'timestamp': a['timestamp'], 'visual_memories': len(self.vision.memories)})
        if a.get('touched') and abs(before - y) > 0.5:
            self.emit('PREDICTION_FAILED', mechanism='vision', outputs={'token': a['target'], 'predicted_p_sound': round(before, 3),
                                                                         'sound': y, 'frame_id': a['frame_id']})
        a['done'] = True; a['result'] = ('sound' if y else 'silence') if a.get('touched') else 'not reached'
        return ('wait', {}, 'taught')

    # ------------------------------------------------------------------------------------------------ knowledge
    def rules(self):
        from exnihilo.cosmos import dump
        p = self.push
        return {'push_moves': {'program': dump(p.hyps[0]) if p.hyps else None, 'competitors': len(p.hyps), 'rows': len(p.rows),
                               'symbols': dict(self.symbols)},
                'turn': {'rad_per_step': self.turn_rate(), 'samples': len(self.turn_samples)}}

    # ------------------------------------------------------------------------------------------------ persistence
    def to_state(self):
        from exnihilo.cosmos import dump
        p = self.push
        return {'version': self.VERSION, 'objects': self.objects, 'symbols': self.symbols, 'turn_samples': self.turn_samples,
                'push': {'rows': p.rows, 'targets': p.targets, 'hyps': [json.loads(dump(h)) for h in p.hyps], 'log': p.log},
                'activity': self.activity, 'last': self.last, 'last_act': self.last_act, 'blocked': self.blocked,
                'order': self.order, 'stats': self.stats, 'prior': self.prior, 'vision': self.vision.to_state(),
                'look_policy': self.look_policy, 'look': self.look, 'look_shift': self.look_shift,
                'menu': list(self.menu), 'rng': list(self.rng.getstate()[1]) + [self.rng.getstate()[2]],
                'decision': self.decision, 'vision_cpu': self.vision_cpu}

    @classmethod
    def from_state(cls, s):
        if s.get('version') != cls.VERSION:
            raise ValueError('mind version')
        s = json.loads(json.dumps(s))              # a restored mind never shares state with the one it came from
        m = cls()
        m.objects = s['objects']; m.symbols = s['symbols']; m.turn_samples = s['turn_samples']
        m.push.rows = s['push']['rows']; m.push.targets = s['push']['targets']; m.push.log = [tuple(x) for x in s['push']['log']]
        m.push.hyps = [_load(h) for h in s['push']['hyps']]
        m.activity = s['activity']; m.last = s['last']
        m.last_act = tuple(s['last_act']) if s['last_act'] else None
        m.blocked = s['blocked']; m.order = s['order']; m.stats = s['stats']; m.prior = s.get('prior')
        m.look_policy = s.get('look_policy', 'own'); m.look = s.get('look'); m.look_shift = list(s.get('look_shift', [0.3, 2]))
        if 'vision' in s:
            m.vision = learner_from_state(s['vision']); m.menu = tuple(s['menu']); m.decision = s.get('decision')
            m.rng.setstate((3, tuple(s['rng'][:-1]), s['rng'][-1])); m.vision_cpu = s.get('vision_cpu', 0.0)
        return m


def _load(h):
    """A program from its JSON form (lists all the way down, as cosmos.execute takes them)."""
    return h
