"""CS-1 evaluation tasks (authored and frozen BEFORE the rolling-sums lesson path is built; 2026-12-21).

Unfamiliar problems given only as structured specifications: declared seqtypes types plus visible examples (no English,
no task names or pattern tags reach the solver; the 'id' and 'family' fields are for scoring only and are stripped by
the runner). Fixed-width windows always satisfy 1 <= k <= len(xs). Each task: 5 visible cases, 25 fresh hidden cases
(lengths up to 48, negative elements), and 4 scaling cases (lengths 16, 32, 64, 128 with k = 3 and k = len // 2) used
only to measure execution work of found programs (never shown to the solver, not part of hidden correctness).

Families (C = a rolling sum helps; D = distractor: a rolling sum gives the wrong answer):
  C-maxsum      max of the length-k window sums                                        Pack[Seq[Int],Int] -> Int
  C-minsum      min of the length-k window sums                                        Pack[Seq[Int],Int] -> Int
  C-count10     number of length-k windows whose sum exceeds 10                        Pack[Seq[Int],Int] -> Int
  C-count0      number of length-k windows whose sum is positive                       Pack[Seq[Int],Int] -> Int
  C-argmax      earliest start index of the highest-sum length-k window                Pack[Seq[Int],Int] -> Int
  C-vowels      most vowels (aeiou) in any length-k substring                          Pack[Str,Int] -> Int
  C-digits      number of digits in each length-k substring                            Pack[Str,Int] -> Seq[Int]
  C-avg         floor average of each length-k window                                  Pack[Seq[Int],Int] -> Seq[Int]
  C-sq          sums of squares of each length-k window                                Pack[Seq[Int],Int] -> Seq[Int]
  C-k3          sums of each length-3 window (k fixed, one argument)                   Seq[Int] -> Seq[Int]
  D-winmax      maximum of each length-k window                                        Pack[Seq[Int],Int] -> Seq[Int]
  D-blocks      sums of consecutive NON-overlapping blocks of width k (last may be short) Pack[Seq[Int],Int] -> Seq[Int]
  D-prefix      running totals (prefix sums)                                           Seq[Int] -> Seq[Int]
  D-maxsub      best sum of any non-empty contiguous run (any length)                  Seq[Int] -> Int
  D-distinct    number of distinct values in each length-k window                      Pack[Seq[Int],Int] -> Seq[Int]

    python -I experiments/CS-1/make_eval.py experiments/CS-1/tasks/eval.jsonl
"""
import json
import random
import sys
from pathlib import Path

VOW = set('aeiou')


def windows(xs, k): return [xs[i:i + k] for i in range(len(xs) - k + 1)]


def maxsub(xs):
    best = cur = xs[0]
    for v in xs[1:]:
        cur = max(v, cur + v); best = max(best, cur)
    return best


FAM = {
    'C-maxsum': ('Pack[Seq[Int],Int]', 'Int', lambda xs, k: max(sum(w) for w in windows(xs, k))),
    'C-minsum': ('Pack[Seq[Int],Int]', 'Int', lambda xs, k: min(sum(w) for w in windows(xs, k))),
    'C-count10': ('Pack[Seq[Int],Int]', 'Int', lambda xs, k: sum(sum(w) > 10 for w in windows(xs, k))),
    'C-count0': ('Pack[Seq[Int],Int]', 'Int', lambda xs, k: sum(sum(w) > 0 for w in windows(xs, k))),
    'C-argmax': ('Pack[Seq[Int],Int]', 'Int', lambda xs, k: (lambda s: s.index(max(s)))([sum(w) for w in windows(xs, k)])),
    'C-vowels': ('Pack[Str,Int]', 'Int', lambda s, k: max(sum(c in VOW for c in w) for w in windows(s, k))),
    'C-digits': ('Pack[Str,Int]', 'Seq[Int]', lambda s, k: [sum(c.isdigit() for c in w) for w in windows(s, k)]),
    'C-avg': ('Pack[Seq[Int],Int]', 'Seq[Int]', lambda xs, k: [sum(w) // k for w in windows(xs, k)]),
    'C-sq': ('Pack[Seq[Int],Int]', 'Seq[Int]', lambda xs, k: [sum(v * v for v in w) for w in windows(xs, k)]),
    'C-k3': ('Seq[Int]', 'Seq[Int]', lambda xs: [sum(w) for w in windows(xs, 3)]),
    'D-winmax': ('Pack[Seq[Int],Int]', 'Seq[Int]', lambda xs, k: [max(w) for w in windows(xs, k)]),
    'D-blocks': ('Pack[Seq[Int],Int]', 'Seq[Int]', lambda xs, k: [sum(xs[i:i + k]) for i in range(0, len(xs), k)]),
    'D-prefix': ('Seq[Int]', 'Seq[Int]', lambda xs: [sum(xs[:i + 1]) for i in range(len(xs))]),
    'D-maxsub': ('Seq[Int]', 'Int', maxsub),
    'D-distinct': ('Pack[Seq[Int],Int]', 'Seq[Int]', lambda xs, k: [len(set(w)) for w in windows(xs, k)]),
}


def gen_input(rng, fam, n):
    tin = FAM[fam][0]
    if tin == 'Pack[Str,Int]':
        s = ''.join(rng.choice('abcdeiouxyz0123 ') for _ in range(n)); return [s, rng.randint(1, n)]
    xs = [rng.randint(-9, 12) for _ in range(n)]
    if fam == 'D-distinct': xs = [rng.randint(0, 4) for _ in range(n)]
    if tin == 'Seq[Int]': return xs if fam != 'C-k3' or n >= 3 else xs + [1, 2, 3]
    return [xs, rng.randint(1, n)]


def call(fam, x):
    f = FAM[fam][2]
    return f(x) if FAM[fam][0] == 'Seq[Int]' else f(x[0], x[1])


def main(out):
    rng = random.Random(20261221)
    rows = []
    for fam in FAM:
        seen, vis, hid = set(), [], []
        while len(vis) < 5:
            x = gen_input(rng, fam, rng.randint(3, 8)); k = json.dumps(x)
            if k not in seen: seen.add(k); vis.append(x)
        while len(hid) < 25:
            x = gen_input(rng, fam, rng.randint(1, 48)); k = json.dumps(x)
            if k not in seen: seen.add(k); hid.append(x)
        scale = []
        for n in (16, 32, 64, 128):
            x = gen_input(rng, fam, n)
            if isinstance(x, list) and len(x) == 2 and isinstance(x[1], int) and FAM[fam][0] != 'Seq[Int]':
                x = [x[0], 3 if n % 32 else n // 2]
            scale.append(x)
        rows.append({'id': f'cs1-{fam}', 'family': fam, 'types': {'scheme': 'seqtypes-v0', 'in': FAM[fam][0], 'out': FAM[fam][1]},
                     'cases': [{'input': x, 'output': call(fam, x)} for x in vis],
                     'hidden': [{'input': x, 'output': call(fam, x)} for x in hid],
                     'scaling': [{'input': x, 'output': call(fam, x)} for x in scale]})
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        for r in rows: f.write(json.dumps(r) + '\n')
    print(len(rows), 'tasks ->', out)


if __name__ == '__main__':
    main(sys.argv[1])
