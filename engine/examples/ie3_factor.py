"""Headroom check before any abstraction experiment on IE-2's environments: are the organism's own adoptions parts
of later true encodings? Recorded data only (results/ie2-2026-12-04), string matching, nothing executed or timed.

A true encoding is "shortened" by a library if some contiguous run of its steps (length >= 2) equals a library
entry or its inverse. Two matchings: exact parameters, and shape only (primitive and direction; parameters free),
which is what a parameterised abstraction could reuse at best.

  python examples/ie3_factor.py results/ie2-2026-12-04 OUT.json
"""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import eh2a1_build as B  # noqa: E402
import ie3_reach as R  # noqa: E402


def shape(m): return [(n, d) for n, d, _ in m]


def cover(t, lib, exact):
    """Fewest moves that write t as base steps and library entries."""
    n = len(t); best = list(range(n + 1))
    for i in range(1, n + 1):
        best[i] = best[i - 1] + 1
        for m in lib:
            k = len(m)
            if 2 <= k <= i and ((t[i - k:i] == m) if exact else (shape(t[i - k:i]) == shape(m))): best[i] = min(best[i], best[i - k] + 1)
    return best[n]


def main():
    d = Path(sys.argv[1]); E = json.loads((d / 'environments.json').read_text()); M = json.loads((d / 'mechanisms.json').read_text())
    specs = {e['name']: e for e in (E['specs'] if isinstance(E['specs'], list) else E['specs'].values())}; G = E['groups']
    truth = {n: R.inverse(specs[n]['coding']) for g in ('test_A', 'test_B', 'test_D') for n in G[g]}
    truth.update(dict(zip(('bits', 'runs', 'perm', 'grid'), R.HAND)))
    groups = {'test_A': G['test_A'], 'test_B': G['test_B'], 'test_D': G['test_D'], 'test_DEV': ['bits', 'runs', 'perm', 'grid']}
    libs = {k: R.macros(v) for k, v in M['views'].items()}; out = {'libraries': {k: [B.text(m) for m in v] for k, v in libs.items()}, 'groups': {}}
    for mode, exact in (('exact', True), ('shape', False)):
        for g, names in groups.items():
            for k, lib in libs.items():
                saved = {n: len(truth[n]) - cover(truth[n], lib, exact) for n in names}
                out['groups'].setdefault(g, {}).setdefault(mode, {})[k] = {'environments': len(names), 'shortened': sum(v > 0 for v in saved.values()),
                                                                             'steps_saved': sum(saved.values()), 'which': [n for n, v in saved.items() if v]}
    tot = {mode: {k: sum(out['groups'][g][mode][k]['shortened'] for g in groups) for k in libs} for mode in ('exact', 'shape')}
    out['total_shortened_of_24'] = tot; Path(sys.argv[2]).write_text(json.dumps(out, indent=1)); print(json.dumps(tot))


if __name__ == '__main__':
    main()
