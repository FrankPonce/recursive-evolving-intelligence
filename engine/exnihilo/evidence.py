"""Evidence guard (docs/INVENTION_ENGINE.md 69): accept a fitted program only if the visible outputs carry enough
information to rule out a chance fit among the candidates the search examined; otherwise abstain.

bits(cases): a boolean output carries 1 bit; a number log2(span + 1), span being the spread of the visible numeric outputs
(at least 1 bit); a list carries log2(length span + 1) for its length plus, per element, log2(element span + 1), spans taken
over all visible lists. A chance fit among N candidates is plausible while bits < log2(N); `margin` adds safety.
"""
import math


def _num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)


def bits(cases):
    outs = [c['output'] for c in cases]
    if not outs: return 0.0
    if all(isinstance(o, bool) for o in outs): return float(len(outs))
    if all(_num(o) for o in outs):
        span = max(outs) - min(outs); return len(outs) * max(1.0, math.log2(span + 1))
    if all(isinstance(o, list) for o in outs):
        lens = [len(o) for o in outs]; elems = [e for o in outs for e in o if _num(e)]
        lb = math.log2(max(lens) - min(lens) + 1) if lens else 0.0
        eb = max(1.0, math.log2(max(elems) - min(elems) + 1)) if elems else 0.0
        return sum(lb + len(o) * eb for o in outs)
    return float(len(outs))                                                  # mixed kinds: one bit each, conservatively


def accept(cases, examined, margin=4.0):
    """True when the visible evidence outweighs the search's multiple comparisons."""
    return bits(cases) >= math.log2(max(1, examined)) + margin
