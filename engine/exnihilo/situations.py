"""Situation-level ideas (Gen 30): an idea must close a loop from perceiving a situation to changing it.

A loop is (domain, sense capability, act capability): something in the world is perceived (vision, speech, physical
sensing, location, live data, streams) and something in the world changes (people reached, money moved, devices actuated,
an agent acts, an assistant speaks, an immersive scene responds). Interpretation (LLMs, models, retrieval) may sit between,
but it is not the idea: a loop without perception or without action does not change anyone's situation.

Novelty is judged at the level of the KIND of loop: `role_new` loops pair a sense ROLE with an act ROLE that no project in
that domain had ever connected before the cutoff (swapping Twilio for Vapi is not new; a camera that moves money is).
Generators: role_new, loop_adjacent (techs established in the domain, never combined anywhere), and the control
loop_frequency (unbuilt loops sampled by independence expectation). Uses only data before the cutoff; never reads prizes.
"""
import math
import random
from collections import Counter, defaultdict
from itertools import product

from .imagination import ROLE_OF, profile, key

SENSE = {'perceive_vision', 'speech_to_text', 'sense_physical', 'locate', 'external_data', 'realtime_stream'}
ACT = {'reach_people', 'move_money', 'actuate_physical', 'act_agent', 'text_to_speech', 'voice_assistant', 'immersive_3d', 'ledger_trust'}
GENERATORS = ('role_new', 'loop_adjacent', 'loop_frequency')


def loops_of(domains, caps):
    s = [c for c in caps if ROLE_OF[c] in SENSE]; a = [c for c in caps if ROLE_OF[c] in ACT]
    for d in domains:
        for x, y in product(s, a): yield (d, x, y)


class Situations:
    def __init__(self, rows, cutoff):
        self.tag_dom, self.loop_dom, self.loop_all, self.roles_dom = defaultdict(Counter), defaultdict(Counter), Counter(), defaultdict(Counter)
        recent, older = Counter(), Counter()
        for r in rows:
            if r['n'] >= cutoff: continue
            doms, caps = profile(r)
            pairs = [(x, y) for _, x, y in loops_of(['_'], caps)]
            self.loop_all.update(pairs)
            for d in doms:
                self.tag_dom[d].update(caps); self.loop_dom[d].update(pairs)
                self.roles_dom[d].update({(ROLE_OF[x], ROLE_OF[y]) for x, y in pairs})
            age = cutoff - r['n']
            if age < 365: recent.update(caps)
            elif age < 730: older.update(caps)
        rs, os_ = sum(recent.values()) or 1, sum(older.values()) or 1
        self.growth = {t: math.log(((recent[t] + 1) / rs) / ((older[t] + 1) / os_)) for t in ROLE_OF}

    def generate(self, kind, k=20, seed=0):
        rng = random.Random(f'{seed}:{kind}'); out = set()
        for d in sorted(self.tag_dom):
            out |= {(d, x, y) for x, y in self.one(d, kind, k, rng)}
        return out

    def one(self, d, kind, k, rng):
        td, g = self.tag_dom[d], self.growth
        sense = [t for t in td if ROLE_OF[t] in SENSE and td[t] >= 2]; act = [t for t in td if ROLE_OF[t] in ACT and td[t] >= 2]
        unbuilt = [(x, y) for x, y in product(sense, act) if self.loop_dom[d][(x, y)] == 0]
        if kind == 'role_new':
            best = {}
            for x, y in unbuilt:
                rk = (ROLE_OF[x], ROLE_OF[y])
                if self.roles_dom[d][rk]: continue                     # this KIND of loop already exists in the domain
                score = math.log(td[x]) + math.log(td[y]) + g[x] + g[y]
                if rk not in best or score > best[rk][0]: best[rk] = (score, (x, y))
            return [p for _, p in sorted(best.values(), reverse=True)[:k]]
        if kind == 'loop_adjacent':
            scored = sorted(((math.log(td[x]) + math.log(td[y]) + g[x] + g[y], (x, y)) for x, y in unbuilt
                             if td[x] >= 3 and td[y] >= 3 and self.loop_all[(x, y)] == 0), reverse=True)
            out, per = [], Counter()
            for _, (x, y) in scored:
                if per[x] < 3 and per[y] < 3: out.append((x, y)); per[x] += 1; per[y] += 1
                if len(out) == k: break
            return out
        if kind == 'loop_frequency':
            if not unbuilt: return []
            w = [td[x] * td[y] for x, y in unbuilt]; out = set()
            for _ in range(k * 20):
                out.add(rng.choices(unbuilt, w)[0])
                if len(out) == k: break
            return sorted(out)
        raise ValueError(kind)


def describe(loop):
    d, x, y = loop
    return (f"{d.replace('_', ' ')}: when {x} ({ROLE_OF[x].replace('_', ' ')}) perceives a situation, "
            f"{y} ({ROLE_OF[y].replace('_', ' ')}) changes it")
