"""Exact fixed-point arithmetic (learning contract §3).

Q12: the real value v is represented by the integer round(v * 4096). Every division uses `rhaz` (round half away
from zero), defined on integers only, so Python and a future Rust port produce identical results. Floats never enter
a learned quantity; existing float scores from REI are converted exactly through their binary value (`q12_float`).
"""
from __future__ import annotations

from fractions import Fraction

Q = 4096                 # 1.0
W_MAX = 2 * Q            # weights live in [-2, 2]


def rhaz(n: int, d: int) -> int:
    """Round half away from zero of n / d, for integers n and d > 0."""
    if d <= 0:
        raise ValueError('rhaz: denominator must be positive')
    if n >= 0:
        return (2 * n + d) // (2 * d)
    return -((2 * (-n) + d) // (2 * d))


def clamp(v: int, lo: int, hi: int) -> int:
    return lo if v < lo else hi if v > hi else v


def q12(v) -> int:
    """Q12 of an exact value: int or Fraction (round half away from zero)."""
    if isinstance(v, bool):
        v = int(v)
    if isinstance(v, int):
        return v * Q
    if isinstance(v, Fraction):
        return rhaz(v.numerator * Q, v.denominator)
    raise TypeError(f'q12: exact int or Fraction expected, got {type(v).__name__}')


def q12_float(x: float) -> int:
    """Deterministic Q12 of an existing IEEE-754 double (e.g. REI's float similarity): the exact binary value of the
    double, rounded half away from zero. The float itself must come from a deterministic computation."""
    return q12(Fraction(x))


def frac_of(x) -> Fraction:
    """Exact rational of a numeric value (int, or float through its exact binary value). Booleans are rejected."""
    if isinstance(x, bool):
        raise TypeError('boolean is not a number here')
    if isinstance(x, int):
        return Fraction(x)
    if isinstance(x, float):
        return Fraction(x)
    if isinstance(x, Fraction):
        return x
    raise TypeError(f'not a number: {type(x).__name__}')


def cnt(x, c: int) -> Fraction:
    """Bounded count transform x / (x + c), x >= 0, c > 0."""
    x = Fraction(x)
    if x < 0:
        raise ValueError('cnt: negative count')
    return x / (x + c)


def sclip(v: Fraction) -> Fraction:
    return Fraction(-1) if v < -1 else Fraction(1) if v > 1 else v


def rank_score(r: int, n: int) -> Fraction:
    """1 - r / (n - 1) for a zero-indexed rank r among n (n = 1: 1)."""
    if n <= 1:
        return Fraction(1)
    return 1 - Fraction(r, n - 1)
