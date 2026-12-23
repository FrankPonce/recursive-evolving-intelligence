"""The older Rust text writer (enumerators, searches, scans, native operators) writes what Python writes, also for DEL and for
floats exactly halfway between two texts of the same length."""
import math
import random
import struct
import unittest

from rei import engine  # noqa: F401
from exnihilo import cosmos
from rei import seqops
from tests.native_build import needs_native


def tie(f):
    """is f exactly between two texts as long as its own?"""
    from decimal import Decimal
    shown, exact = (Decimal(x).normalize().as_tuple().digits if isinstance(x, str) else Decimal(x).as_tuple().digits for x in (repr(f), f))
    while exact[-1] == 0 and len(exact) > 1: exact = exact[:-1]
    return len(exact) == len(shown) + 1 and exact[-1] == 5


def floats():
    r = random.Random(5)
    for sign in (1, -1):
        yield from (sign * f for f in (2222406270557316.25, 2222406270557316.75, 2.0**-24, 2.0**-25, 0.0, 1.0, 0.1, 1e15, 1e16, 1e17, 1e22, 1e23, 5e-324, 1.7976931348623157e308, 500000000000.03125, 999999999999.96875))
        for whole in range(2**50, 2**51, 2**50 // 500):
            for part in (0.25, 0.75): yield sign * (whole + r.randrange(1000) + part)
        for _ in range(2000): yield sign * (5 * 10**11 + r.randrange(4 * 10**11) + (2 * r.randrange(16) + 1) / 32)       # within REI's number bound
    yield from (math.ldexp(1.0, e) for e in range(-1074, 1024))
    for e in range(-60, 60):
        for _ in range(100): z = r.randrange(53); yield math.ldexp((2**52 | r.getrandbits(52)) >> z << z, e - 52)
    n = 0
    while n < 20000:
        f = struct.unpack('d', r.randbytes(8))[0]
        if math.isfinite(f): n += 1; yield f


@needs_native
class OldTextWriter(unittest.TestCase):
    def setUp(self):
        from rei.native_enum import rei_native
        self.rn = rei_native; self.K = rei_native.Kernel(cosmos.OPS, cosmos.HIGHER)

    def test_floats(self):
        ties = within = 0
        for f in floats():
            self.assertEqual(self.K.dump([f]), cosmos.dump_python([f])); t = tie(f); ties += t; within += t and abs(f) <= 1e12
        self.assertGreater(ties, 3000); self.assertGreater(within, 1000)

    def test_text(self):
        for i in [*range(0x3000), 0xfffd, 0xffff, 0x1f600, 0x10ffff]:
            for x in (chr(i), 'a' + chr(i) + 'b', {chr(i): 1}): self.assertEqual(self.K.dump(x), cosmos.dump_python(x), i)

    def test_operators(self):
        for x in ('\x7f', ['a\x7f', 500000000000.03125], 999999999999.96875, 5.5):
            got = self.K.execute_one(['render', ['input']], x); self.assertEqual(got[:2], (0, cosmos.dump_python(x)))
        for f in (500000000000.03125, 999999999999.96875, 2222406270557316.25, 2.0**-24, -0.5): self.assertEqual(self.rn.seqop('d_fmt', [f]), seqops._fmt(f))


if __name__ == '__main__': unittest.main()
