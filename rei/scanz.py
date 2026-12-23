"""CS-1 language extension: e_zscan, a scan with an initial accumulator over two aligned sequences (2026-12-21).

    e_zscan(f, init, pairs) = [s0, s1, ..., sm]   s0 = init;  s(i+1) = f([s(i), a(i), b(i)]) for pairs[i] = [a(i), b(i)]
    (pairs is typically zip(a, b); the kernel caps a node at 3 arguments, so the two streams arrive zipped and the
    operator opens each pair for the body, which REI's language cannot do itself)

Why it is needed (the smallest general extension for the rolling-sum update law). The update law of a fixed-width
rolling sum, next = current - outgoing + incoming, is a running state that reads TWO elements per step (the incoming
x[i+k] and the outgoing x[i]) and starts from a computed value (the first window's sum). REI's language has no such loop:
  * e_scan2 / e_scan2h / e_fold2 start from [0, 0] or the first element and read ONE element per step;
  * stepping over zip(a, b) does not help: a body receives [s0, s1, pair] and cannot open the pair, because d_head /
    d_last are declared to return numbers (selecting a row is a type error; development-track proposal 1.2);
  * the prefix-difference form (window = P[i+k-1] - P[i-1] with P = d_scan(x)) IS expressible with REI-best's e_mapn over
    zip, but it is not the update law and it is not available to REI's own components.
e_zscan is general (any binary-input running state with a seed: rolling sums, running differences between two series,
exponential smoothing with integer weights, counting changes between aligned streams), and it is ONE new operator.
Every comparison arm of CS-1 runs with it installed (`installed()`); the pinned enumerator builds higher-order calls with
one data argument only, so search does not propose e_zscan on its own: only a taught or hand-installed procedure uses it.

Types (seqtypes): ('Tup[s,a,b]' -> s:SCALAR, args s, Seq[Tup[a,b]]) -> Seq[s]. Kernel kinds: body input list, body
output number, args (number, list), result list. Each state must be a bounded number (ValueError otherwise).
The body is evaluated through the kernel's evaluator, so every step is charged as node visits (fuel 256 per execution
applies, as for every higher-order operator).
"""
from __future__ import annotations

import contextlib

from rei import engine as _engine  # noqa: F401
from exnihilo import cosmos  # noqa: E402


def _num(v):
    if type(v) not in (int, float) or abs(v) > 1e12: raise ValueError('zscan state must be a bounded number')
    return v


def _zscan(f, init, pairs):
    if not isinstance(pairs, list) or not all(isinstance(p, list) and len(p) == 2 for p in pairs):
        raise ValueError('zscan needs a sequence of pairs')
    s = _num(init); out = [s]
    for x, y in pairs:
        s = _num(f([s, x, y])); out.append(s)
    return out


SPECS = {'e_zscan': ('list', 'number', ('number', 'list'), 'list', _zscan)}


@contextlib.contextmanager
def installed():
    added = []
    try:
        for name, spec in SPECS.items():
            if name in cosmos.HIGHER:
                if cosmos.HIGHER[name][4] is not spec[4]: raise ValueError(f'name taken: {name}')
                continue
            if name in cosmos.OPS: raise ValueError(f'name taken: {name}')
            cosmos.HIGHER[name] = spec; added.append(name)
        yield
    finally:
        for n in added: cosmos.HIGHER.pop(n, None)
