"""Replaceable self-knowledge rules: which of its own mechanisms the organism tries first (docs/INVENTION_ENGINE.md 28, 29).

A taught learning rule; what it records is the organism's own. It reads only what the organism can see: which
mechanisms it entered on a task and which one (if any) produced the first fit on the VISIBLE cases. It never reads a
hidden case or a reference. Nothing in the engine calls this module; callers choose a version and record it.

Versions
  static-v0          no learning: order by the caller's tie-break key only (the rollback).
  success-count-v1   order by (successes + 1) / (entries + 2), then the caller's key, then the id (28's LEARNED rule).
                     After a task: the mechanism that fitted gains a success, and it and every mechanism entered before
                     it gain an entry; if nothing fitted (or plain search did), every entered mechanism gains an entry.

State is plain JSON (`dump`/`load`), so it persists across sessions and can be inspected, reset or replaced live.
"""
VERSIONS = ('static-v0', 'success-count-v1')


class Record:
    def __init__(self, version='success-count-v1', stats=None):
        if version not in VERSIONS: raise ValueError(f'unknown version {version}')
        self.version = version; self.stats = {k: list(v) for k, v in (stats or {}).items()}

    def estimate(self, mid):
        s, n = self.stats.get(mid, [0, 0]); return (s + 1) / (n + 2)

    def order(self, mids, key=lambda m: 0):
        """Mechanism ids in the order to try them. `key(mid)` is the caller's tie-break (smaller first)."""
        if self.version == 'static-v0': return sorted(mids, key=lambda m: (key(m), m))
        return sorted(mids, key=lambda m: (-self.estimate(m), key(m), m))

    def update(self, entered, used):
        """`entered`: ids in the order tried; `used`: the id that fitted the visible cases, 'raw', or None."""
        if self.version == 'static-v0': return
        for m in entered: self.stats.setdefault(m, [0, 0])
        if used and used != 'raw' and used in entered:
            self.stats[used][0] += 1
            for m in entered[:entered.index(used) + 1]: self.stats[m][1] += 1
        else:
            for m in entered: self.stats[m][1] += 1

    def dump(self): return {'version': self.version, 'stats': self.stats}

    @classmethod
    def load(cls, d): return cls(d['version'], d['stats'])
