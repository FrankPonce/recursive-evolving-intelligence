"""OB1 search engine: guided bottom-up enumeration with a PERSISTENT deferred frontier (no restarts).

Kept in examples/ so the core engine (used by other work) is unchanged. Behaviour with no predicate is identical to
search.Enumerator (same generation order, same observational equivalence).

Modes
  plain     no predicate
  hard      deferred candidates are never released (diagnostic only: empirical hard pruning)
  guide     protected fallback: candidates a mechanism marks unpromising go to a deferred frontier instead of the active
            levels. At a level boundary, once the elapsed share of the budget passes `share`, every deferred item is
            released and the search catches up EXACTLY: for each level already generated, it re-generates candidates
            and executes only those with at least one direct child that was released or created during the catch-up
            (all other combinations were already tried). After the catch-up the search continues unguided. Released
            behaviour is therefore never lost and no work is repeated except generation of skipped combinations.
            Completeness test: tests/test_ob1_engine.py (guided + release reaches the same behaviours as plain).
Two hook points
  pre(q, lvl) -> bool   decides from the candidate's STRUCTURE before executing it (no execution cost)
  post(feats) -> bool   decides from cheap features of its outputs (after the single execution)
Budgets: seconds (wall), cpu seconds (process_time), or a fixed number of executed candidates.
"""
import time
from exnihilo import search
from exnihilo.cosmos import IDENT, infer, dump, digest, outputs, redundant, size

ERR = search.ERR


class Found(Exception):
    pass


class OutOfBudget(Exception):
    pass


class Guided(search.Enumerator):
    def aim(self, ys, mode='plain', pre=None, post=None, featfn=None, share=0.5, release_after=None):
        self.release_after = release_after  # tests: release after this level instead of a budget share
        self.ysig = digest(ys); self.mode = mode; self.pre = pre; self.post = post; self.featfn = featfn; self.share = share
        self.deferred = {}; self.pre_deferred = []; self.released = mode == 'plain'; self.fresh = set(); self.catchup = False
        self.found = None; self.pred_seconds = 0.0; self.n_pre = 0; self.n_post = 0; self.n_exec = 0; self.release_at = None

    # ---- single-execution try (base logic of search.Enumerator._try, plus guidance) ----
    def _try(self, r, q, lvl):
        if self.catchup and not any(id(c) in self.fresh for c in q[1:] if isinstance(c, list)): return
        try:
            if size(q) > self.max_size or (self.prune == 'novelty' and redundant(q)): return
            k = infer(q, self.worlds[r]['kind'], {})
        except ValueError: return
        guided = not self.released and self.mode != 'plain'
        if guided and self.pre is not None:
            t = time.perf_counter(); bad = self.pre(q, lvl); self.pred_seconds += time.perf_counter() - t
            if bad: self.n_pre += 1; self.pre_deferred.append((r, q, k, lvl)); return
        self._exec(r, q, k, lvl, guided)

    def _exec(self, r, q, k, lvl, guided):
        out = outputs(q, self.worlds[r]['train']); self.n += 1; self.n_exec += 1; key = dump(out)
        if digest(out) == self.ysig: self.found = q; raise Found(q)
        if key in self.seen[r]: self._relocate(r, q, k, lvl, key); return
        if guided and self.post is not None:
            t = time.perf_counter(); bad = self.post(self.featfn(q, out, lvl)); self.pred_seconds += time.perf_counter() - t
            if bad:
                self.n_post += 1
                old = self.deferred.get(key)
                if old is None or lvl < old[3]: self.deferred[key] = (r, q, k, lvl, out)  # keep the cheapest representative
                return
        self._admit(r, q, k, lvl, key, out)

    def _relocate(self, r, q, k, lvl, key):
        """Core-enumerator rule (Codex review): a known behaviour reached at a CHEAPER level is moved there, so its
        cheaper representative is available to build on (and, during catch-up, its descendants are regenerated)."""
        if lvl < self.level_of[r].get(key, lvl):
            self.level_of[r][key] = lvl; self.levels[r].setdefault(lvl, []).append((q, k))
            if self.catchup: self.fresh.add(id(q))

    def _admit(self, r, q, k, lvl, key, out):
        self.seen[r].add(key); self.level_of.setdefault(r, {})[key] = lvl; self.levels[r].setdefault(lvl, []).append((q, k))
        # deferred entries are NOT dropped here: a cheaper deferred representative is relocated at release (Codex)
        if self.catchup: self.fresh.add(id(q))
        ok = not any(isinstance(x, dict) and x.get('__undefined__') for x in out)
        self.trials.append({'trial': self.n, 'world': r, 'program': q, 'ok': ok, 'novel': ok, 'signature': digest(out), 'work': {'units': 1}})

    # ---- release and exact catch-up ----
    def release(self, upto):
        """Release every deferred item and catch up levels low+1..upto (upto may be the level in progress)."""
        self.released = True; self.release_at = upto; self.catchup = True; self.fresh = set(); low = None
        try:
            for r, q, k, lvl in self.pre_deferred:  # structurally deferred: never executed yet (counted, budgeted)
                if self._over is not None and self._over(): raise OutOfBudget()
                self._exec_release(r, q, k, lvl); low = lvl if low is None else min(low, lvl)
            for key, (r, q, k, lvl, out) in list(self.deferred.items()):  # executed before: reuse outputs, no re-execution
                if key not in self.seen[r]: self._admit(r, q, k, lvl, key, out)
                else: self._relocate(r, q, k, lvl, key)
                low = lvl if low is None else min(low, lvl)
            self.pre_deferred = []; self.deferred = {}
            if low is not None:
                for L in range(low + 1, upto + 1):
                    for r in sorted(self.worlds):
                        for i, q in enumerate(self._gen(r, L)):
                            if i % 64 == 0 and self._over is not None and self._over(): raise OutOfBudget()  # charged to the same budget
                            self._try(r, q, L)
        finally:
            self.catchup = False; self.fresh = set()

    def _exec_release(self, r, q, k, lvl):
        out = outputs(q, self.worlds[r]['train']); self.n += 1; self.n_exec += 1; key = dump(out)
        if digest(out) == self.ysig: self.found = q; raise Found(q)
        if key not in self.seen[r]: self._admit(r, q, k, lvl, key, out)
        else: self._relocate(r, q, k, lvl, key)

    def _frac(self, t0, c0, seconds, cpu, cands):
        return max((time.perf_counter() - t0) / seconds if seconds else 0, (time.process_time() - c0) / cpu if cpu else 0,
                   self.n_exec / cands if cands else 0)

    # ---- run with three budget types; release hook mid-level and at level boundaries ----
    def go(self, seconds=None, cpu=None, cands=None, max_level=12):
        self._over = None
        if self.pools is None: self.run(0.0, max_level=0)  # build the shared element-function pools (charged separately)
        t0 = time.perf_counter(); c0 = time.process_time(); done = 0
        def over():
            if seconds is not None and time.perf_counter() - t0 >= seconds: return True
            if cpu is not None and time.process_time() - c0 >= cpu: return True
            return cands is not None and self.n_exec >= cands
        self._over = over
        try:
            for lvl in range(1, max_level + 1):
                gens = {r: self._gen(r, lvl) for r in self.worlds}; live = set(self.worlds); complete = True
                while live:
                    if over(): complete = False; break
                    if self.mode == 'guide' and not self.released and self.release_after is None and self._frac(t0, c0, seconds, cpu, cands) >= self.share:
                        self.release(lvl)  # mid-level release (Codex: level-boundary-only release rarely fired); the level's
                        # remaining generator continues; candidates it re-yields with released children are absorbed by OE
                    for r in sorted(live):
                        for _ in range(64):
                            try: q = next(gens[r])
                            except StopIteration: live.discard(r); break
                            self._try(r, q, lvl)
                if not complete: break
                done = lvl; n_before = getattr(self, '_n_admitted', 0); self._n_admitted = len(self.trials)
                stalled = len(self.trials) == n_before  # guidance emptied the active frontier: release now (protected fallback)
                if self.mode == 'guide' and not self.released and (stalled or lvl == max_level):
                    self.release(done); continue
                if self.mode == 'guide' and not self.released:
                    frac = self._frac(t0, c0, seconds, cpu, cands)
                    if (self.release_after is None and frac >= self.share) or (self.release_after is not None and done >= self.release_after): self.release(done)
        except (Found, OutOfBudget): pass
        return {'found': self.found, 'levels_done': done, 'wall': time.perf_counter() - t0, 'cpu': time.process_time() - c0,
                'executed': self.n_exec, 'pre_deferred': self.n_pre, 'post_deferred': self.n_post, 'pred_seconds': self.pred_seconds,
                'released_at': self.release_at, 'kept_behaviours': sum(len(s) for s in self.seen.values())}
