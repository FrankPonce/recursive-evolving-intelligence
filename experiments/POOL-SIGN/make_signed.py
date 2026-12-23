"""POOL-SIGN: 12 tasks whose elements (or intermediate values) can be negative. DESCRIPTIVE ONLY: written by the author of
the mechanism, sign-heavy by construction, and not part of the frozen rule (PREREG.md). Committed before the mechanism.

    python -I experiments/POOL-SIGN/make_signed.py experiments/POOL-SIGN/tasks/signed.jsonl
"""
import json, random, sys
from pathlib import Path

d = lambda x: [b - a for a, b in zip(x, x[1:])]  # noqa: E731
FAM = {'sum-abs': lambda x: sum(map(abs, x)), 'max-abs': lambda x: max(map(abs, x)), 'count-negative': lambda x: sum(v < 0 for v in x),
       'clip-negative': lambda x: [max(v, 0) for v in x], 'sum-positive-part': lambda x: sum(max(v, 0) for v in x),
       'abs-reversed': lambda x: [abs(v) for v in x[::-1]], 'keep-abs-over-5': lambda x: [v for v in x if abs(v) > 5],
       'positives-sorted': lambda x: sorted(v for v in x if v > 0), 'sign': lambda x: [(v > 0) - (v < 0) for v in x],
       'distinct-abs': lambda x: len({abs(v) for v in x}), 'abs-differences': lambda x: [abs(v) for v in d(x)],
       'max-abs-difference': lambda x: max(abs(v) for v in d(x))}


def main(out):
    rng = random.Random(20261223); rows = []
    for name, f in FAM.items():
        lo = 0 if 'difference' in name else -12              # differences: negative only in between
        xs = []
        while len(xs) < 25:
            x = [rng.randint(lo, 12) for _ in range(rng.randint(3, 9))]
            if x not in xs: xs.append(x)
        cs = [{'input': x, 'output': f(x)} for x in xs]
        rows.append({'id': f'signed-{name}', 'cases': cs[:5], 'hidden': cs[5:]})
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main(sys.argv[1])
