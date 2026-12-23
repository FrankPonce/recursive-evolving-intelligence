"""COMPASS-1 value pool: batched, read-only access to a native search's intermediate values for learned scorers.

A scorer (MBX's BUSTLE-style property-signature batching, a future CrossBeam operand selector) reads the WHOLE pool of a
search in one native call instead of one Python callback per value:

    pool = ValuePool.of(enumerator)          # a rei.native_factorial enumerator after (part of) its search
    pool.n, pool.m                           # entries (kept programs), inputs
    pool.signature(i)                        # bytes, one property byte per input (PROPS bits) vs that input's target
    pool.signatures                          # bytes, n x m, row-major: numpy.frombuffer(..., uint8).reshape(n, m)
    pool.encoding(i, j)                      # the value-store encoding of entry i on input j (b'' = undefined);
                                             # equal bytes <=> equal values (hashing, dedup, embedding tables)
    pool.levels, pool.kinds                  # per entry
    pool.programs()                          # the entries' programs (one more native call)

Scorer protocol (deterministic dispatch first; learned later):  score_batch(pool) -> sequence of n floats.
The scheduler's CandidateStream (rei/scheduler.Candidate) carries finished candidates; the pool carries the search's
intermediate values: both are host-independent data, the property computation itself is pure Rust (native pool.rs).
"""
from __future__ import annotations

PROPS = {'undefined': 1, 'kind': 1 << 1, 'equal': 1 << 2, 'length': 1 << 3, 'near': 1 << 4, 'in_target': 1 << 5,
         'target_in': 1 << 6, 'empty': 1 << 7}


class ValuePool:
    def __init__(self, search, lo=0, hi=None, programs=False):
        args = (lo,) if hi is None else (lo, hi)
        entries, sig, blob, off, progs = search.pool_export(*args, programs=programs)
        self._search, self._lo, self._hi = search, lo, hi
        self.entries, self.signatures, self.blob, self.offsets = entries, sig, blob, off
        self.n = len(entries)
        self.m = (len(off) - 1) // self.n if self.n else 0
        self.levels = [e[0] for e in entries]
        self.kinds = [e[1] for e in entries]
        self._programs = progs or None

    @classmethod
    def of(cls, enumerator, lo=0, hi=None, programs=False):
        ne = getattr(enumerator, '_ne', None)
        if ne is None:
            raise ValueError('value pool: the enumerator did not run natively')
        return cls(ne, lo, hi, programs)

    def signature(self, i):
        return self.signatures[i * self.m:(i + 1) * self.m]

    def encoding(self, i, j):
        k = i * self.m + j
        return self.blob[self.offsets[k]:self.offsets[k + 1]]

    def programs(self):
        if self._programs is None:
            args = (self._lo,) if self._hi is None else (self._lo, self._hi)
            self._programs = self._search.pool_export(*args, programs=True)[4]
        return self._programs

    def score(self, scorer):
        """one batched call of a learned scorer; returns its n scores"""
        s = list(scorer.score_batch(self))
        if len(s) != self.n:
            raise ValueError(f'scorer returned {len(s)} scores for {self.n} entries')
        return s


def props_py(v, t, undefined=False):
    """Python reference of the native property byte (tests): v the value (None with undefined=True), t the target"""
    from exnihilo.cosmos import dump, kind
    if undefined:
        return PROPS['undefined']
    b = 0
    ln = lambda x: len(x) if isinstance(x, (list, str, dict)) else None
    if ln(v) == 0:
        b |= PROPS['empty']
    if t is None:
        return b
    if kind(v) == kind(t): b |= PROPS['kind']
    if dump(v) == dump(t): b |= PROPS['equal']
    if ln(v) is not None and ln(v) == ln(t): b |= PROPS['length']
    isnum = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if isnum(v) and isnum(t) and abs(v - t) <= 1: b |= PROPS['near']

    def occurs(x, inside):
        if isinstance(inside, list):
            return any(dump(e) == dump(x) for e in inside)
        return isinstance(inside, str) and isinstance(x, str) and x != '' and x in inside
    if occurs(v, t): b |= PROPS['in_target']
    if occurs(t, v): b |= PROPS['target_in']
    return b
