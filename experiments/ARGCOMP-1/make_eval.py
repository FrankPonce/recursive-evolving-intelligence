"""ARGCOMP-1 fresh evaluation tasks (authored and frozen BEFORE the argument-preserving composition mechanism is built;
2026-12-22). Distinct from CS-1's tasks (experiments/CS-1/tasks/eval.jsonl, which are for debugging only here).

Structured specifications only: declared seqtypes types plus visible examples; no English, names or pattern tags reach
the solver (the runner strips 'id' and 'family'). Windows satisfy 1 <= k <= len(xs). Per task: 5 visible cases, 25 fresh
hidden cases (lengths 1..48, negative elements), 4 scaling cases (lengths 16, 32, 64, 128; never shown to the solver).

Families (A = one argument of a width-k window procedure is transformed element-wise while k is carried unchanged,
possibly followed by a reduction; B = distractor: the same transforms, but a window-sum procedure gives the wrong answer):
  A-abs        sums of |x| over each length-k window                                   Pack[Seq[Int],Int] -> Seq[Int]
  A-double     sums of 2x over each length-k window                                    Pack[Seq[Int],Int] -> Seq[Int]
  A-evens      number of even elements in each length-k window                         Pack[Seq[Int],Int] -> Seq[Int]
  A-pos        number of positive elements in each length-k window                     Pack[Seq[Int],Int] -> Seq[Int]
  A-mod3       sums of (x mod 3) over each length-k window                             Pack[Seq[Int],Int] -> Seq[Int]
  A-maxabs     largest length-k window sum of |x|                                      Pack[Seq[Int],Int] -> Int
  A-minsq      smallest length-k window sum of squares                                 Pack[Seq[Int],Int] -> Int
  A-posmax     most positive elements in any length-k window                           Pack[Seq[Int],Int] -> Int
  A-upper      number of uppercase letters in each length-k substring                  Pack[Str,Int] -> Seq[Int]
  A-spaces     most spaces in any length-k substring                                   Pack[Str,Int] -> Int
  B-sqmax      largest square in each length-k window                                  Pack[Seq[Int],Int] -> Seq[Int]
  B-absblocks  sums of |x| over consecutive NON-overlapping blocks of width k            Pack[Seq[Int],Int] -> Seq[Int]
  B-evenprefix running count of even elements (prefix, no window)                      Seq[Int] -> Seq[Int]
  B-abstotal   sum of |x| over the whole list                                          Seq[Int] -> Int

    python -I experiments/ARGCOMP-1/make_eval.py experiments/ARGCOMP-1/tasks/eval.jsonl
"""
import json
import random
import sys
from pathlib import Path


def win(xs, k): return [xs[i:i + k] for i in range(len(xs) - k + 1)]


FAM = {
    'A-abs': ('Pack[Seq[Int],Int]', 'Seq[Int]', lambda xs, k: [sum(abs(v) for v in w) for w in win(xs, k)]),
    'A-double': ('Pack[Seq[Int],Int]', 'Seq[Int]', lambda xs, k: [sum(2 * v for v in w) for w in win(xs, k)]),
    'A-evens': ('Pack[Seq[Int],Int]', 'Seq[Int]', lambda xs, k: [sum(v % 2 == 0 for v in w) for w in win(xs, k)]),
    'A-pos': ('Pack[Seq[Int],Int]', 'Seq[Int]', lambda xs, k: [sum(v > 0 for v in w) for w in win(xs, k)]),
    'A-mod3': ('Pack[Seq[Int],Int]', 'Seq[Int]', lambda xs, k: [sum(v % 3 for v in w) for w in win(xs, k)]),
    'A-maxabs': ('Pack[Seq[Int],Int]', 'Int', lambda xs, k: max(sum(abs(v) for v in w) for w in win(xs, k))),
    'A-minsq': ('Pack[Seq[Int],Int]', 'Int', lambda xs, k: min(sum(v * v for v in w) for w in win(xs, k))),
    'A-posmax': ('Pack[Seq[Int],Int]', 'Int', lambda xs, k: max(sum(v > 0 for v in w) for w in win(xs, k))),
    'A-upper': ('Pack[Str,Int]', 'Seq[Int]', lambda s, k: [sum(c.isupper() for c in w) for w in win(s, k)]),
    'A-spaces': ('Pack[Str,Int]', 'Int', lambda s, k: max(sum(c == ' ' for c in w) for w in win(s, k))),
    'B-sqmax': ('Pack[Seq[Int],Int]', 'Seq[Int]', lambda xs, k: [max(v * v for v in w) for w in win(xs, k)]),
    'B-absblocks': ('Pack[Seq[Int],Int]', 'Seq[Int]', lambda xs, k: [sum(abs(v) for v in xs[i:i + k]) for i in range(0, len(xs), k)]),
    'B-evenprefix': ('Seq[Int]', 'Seq[Int]', lambda xs: [sum(v % 2 == 0 for v in xs[:i + 1]) for i in range(len(xs))]),
    'B-abstotal': ('Seq[Int]', 'Int', lambda xs: sum(abs(v) for v in xs)),
}


def gen_input(rng, fam, n):
    tin = FAM[fam][0]
    if tin == 'Pack[Str,Int]':
        return [''.join(rng.choice('abXYzQ  mN7k') for _ in range(n)), rng.randint(1, n)]
    xs = [rng.randint(-11, 11) for _ in range(n)]
    return xs if tin == 'Seq[Int]' else [xs, rng.randint(1, n)]


def call(fam, x):
    f = FAM[fam][2]
    return f(x) if FAM[fam][0] == 'Seq[Int]' else f(x[0], x[1])


def main(out):
    rng = random.Random(20261222)
    rows = []
    for fam in FAM:
        seen, vis, hid = set(), [], []
        while len(vis) < 5:
            x = gen_input(rng, fam, rng.randint(3, 8)); key = json.dumps(x)
            if key not in seen: seen.add(key); vis.append(x)
        while len(hid) < 25:
            x = gen_input(rng, fam, rng.randint(1, 48)); key = json.dumps(x)
            if key not in seen: seen.add(key); hid.append(x)
        scale = []
        for n in (16, 32, 64, 128):
            x = gen_input(rng, fam, n)
            if FAM[fam][0] != 'Seq[Int]': x = [x[0], 3 if n % 32 else n // 2]
            scale.append(x)
        rows.append({'id': f'ac1-{fam}', 'family': fam, 'types': {'scheme': 'seqtypes-v0', 'in': FAM[fam][0], 'out': FAM[fam][1]},
                     'cases': [{'input': x, 'output': call(fam, x)} for x in vis],
                     'hidden': [{'input': x, 'output': call(fam, x)} for x in hid],
                     'scaling': [{'input': x, 'output': call(fam, x)} for x in scale]})
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        for r in rows: f.write(json.dumps(r) + '\n')
    print(len(rows), 'tasks ->', out)


if __name__ == '__main__':
    main(sys.argv[1])
