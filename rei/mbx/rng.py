"""Versioned deterministic random streams (learning contract §3).

SplitMix64 (Steele, Lea & Flood's generator, as used to seed xoshiro): a 64-bit state advanced by a fixed odd constant
and mixed by two multiply-xorshift rounds. There is no global state: every stream is an object whose state is
checkpointed by its owner. `uniform(m)` uses rejection sampling, so every residue is exactly equally likely.
"""
from __future__ import annotations

RNG_VERSION = 'splitmix64-1'
MASK = (1 << 64) - 1
GAMMA = 0x9E3779B97F4A7C15
M1 = 0xBF58476D1CE4E5B9
M2 = 0x94D049BB133111EB


class SplitMix64:
    __slots__ = ('state',)

    def __init__(self, seed: int):
        self.state = seed & MASK

    def next_u64(self) -> int:
        self.state = (self.state + GAMMA) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * M1) & MASK
        z = ((z ^ (z >> 27)) * M2) & MASK
        return z ^ (z >> 31)

    def uniform(self, m: int) -> int:
        """Uniform integer in [0, m), m >= 1, by rejection (no modulo bias)."""
        if m < 1:
            raise ValueError('uniform: m must be >= 1')
        limit = (1 << 64) - ((1 << 64) % m)
        while True:
            u = self.next_u64()
            if u < limit:
                return u % m

    def bernoulli(self, num: int, den: int) -> bool:
        """True with probability floor(2^64 * num / den) / 2^64 (one draw)."""
        return self.next_u64() < ((1 << 64) * num) // den

    def export(self) -> int:
        return self.state


def derive_seed(*parts) -> int:
    """A 64-bit seed from labeled parts (SHA-256 of their canonical text), for independent named streams."""
    import hashlib
    h = hashlib.sha256('\x1f'.join(str(p) for p in parts).encode()).digest()
    return int.from_bytes(h[:8], 'little')
