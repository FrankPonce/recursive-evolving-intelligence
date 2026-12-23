"""CROSS-1 strings_dev (development material, synthetic): string tasks whose concepts mirror REI's integer-list dev
families (structure, filters, runs, positions, equality, simple compositions), so the int -> string transfer pair can
run. Raw values plus a seqtypes-v0 'types' tag; harnesses that pass only 'cases' still work (rei.lang_str's raw-value
entry declares and encodes them). Deterministic (seed fixed); never use as evaluation material.

    python -I experiments/LANG-STR/make_strings_dev.py data/cross1/strings_dev.jsonl
"""
import json
import random
import sys
from itertools import groupby
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rei import seqtypes as ST  # noqa: E402

ALPHA = 'aabbcdeeffghiklmnooprsstuxyzAEBXZ0123456789  '


def word(rng, lo=0, hi=12, pool=ALPHA):
    return ''.join(rng.choice(pool) for _ in range(rng.randint(lo, hi)))


def runs_text(rng):
    return ''.join(rng.choice('aabbcxyz') * rng.randint(1, 3) for _ in range(rng.randint(1, 6)))


def sentence(rng):
    return ' '.join(word(rng, 1, 6, 'abcdefghijklmnopqrstuvwxyz') for _ in range(rng.randint(1, 5)))


def dedup(s): return ''.join(k for k, _ in groupby(s))


def word_and_char(rng):
    """A word and a character that occurs in it (4 in 5 cases), so the visible cases are informative."""
    w = word(rng, 2)
    return [w, rng.choice(w) if rng.random() < .8 else rng.choice('qjv#')]


CONCEPTS = [  # (name, level, input generator, function, in type, out type)
    ('reverse', 0, word, lambda s: s[::-1], 'Str', 'Str'),
    ('upper', 0, word, lambda s: s.upper(), 'Str', 'Str'),
    ('swapcase', 0, word, lambda s: s.swapcase(), 'Str', 'Str'),
    ('length', 0, word, len, 'Str', 'Int'),
    ('first_char', 0, lambda r: word(r, 1), lambda s: s[0], 'Str', 'Char'),
    ('last_char', 0, lambda r: word(r, 1), lambda s: s[-1], 'Str', 'Char'),
    ('drop_first', 0, word, lambda s: s[1:], 'Str', 'Str'),
    ('drop_last', 0, word, lambda s: s[:-1], 'Str', 'Str'),
    ('every_other', 1, word, lambda s: s[::2], 'Str', 'Str'),
    ('sort_chars', 1, word, lambda s: ''.join(sorted(s)), 'Str', 'Str'),
    ('dedup_consecutive', 1, runs_text, dedup, 'Str', 'Str'),
    ('run_groups', 1, runs_text, lambda s: [''.join(g) for _, g in groupby(s)], 'Str', 'Seq[Str]'),
    ('run_lengths', 2, runs_text, lambda s: [len(list(g)) for _, g in groupby(s)], 'Str', 'Seq[Int]'),
    ('digits_only', 1, word, lambda s: ''.join(c for c in s if c.isdigit()), 'Str', 'Str'),
    ('letters_only', 1, word, lambda s: ''.join(c for c in s if c.isalpha()), 'Str', 'Str'),
    ('count_upper', 2, word, lambda s: sum(c.isupper() for c in s), 'Str', 'Int'),
    ('is_palindrome', 1, lambda r: (lambda w: w + w[::-1][r.randint(0, 1):] if r.random() < .5 else w)(word(r, 1, 5, 'abc')),
     lambda s: s == s[::-1], 'Str', 'Bool'),
    ('halves_equal', 2, lambda r: (lambda w: w + w if r.random() < .5 else w + word(r, len(w), len(w), 'abc'))(word(r, 1, 4, 'abc')),
     lambda s: s[:len(s) // 2] == s[len(s) // 2:], 'Str', 'Bool'),
    ('rotate_left', 2, lambda r: word(r, 1), lambda s: s[1:] + s[:1], 'Str', 'Str'),
    ('mirror', 2, word, lambda s: s + s[::-1], 'Str', 'Str'),
    ('words', 1, sentence, lambda s: s.split(), 'Str', 'Seq[Str]'),
    ('reverse_words', 2, sentence, lambda s: ' '.join(s.split()[::-1]), 'Str', 'Str'),
    ('word_count', 2, sentence, lambda s: len(s.split()), 'Str', 'Int'),
    ('spaces_to_underscores', 2, sentence, lambda s: s.replace(' ', '_'), 'Str', 'Str'),
    ('remove_char', 2, word_and_char, lambda a: a[0].replace(a[1], ''), 'Pack[Str,Char]', 'Str'),
    ('count_char', 2, word_and_char, lambda a: a[0].count(a[1]), 'Pack[Str,Char]', 'Int'),
    ('has_char', 2, word_and_char, lambda a: a[1] in a[0], 'Pack[Str,Char]', 'Bool'),
    ('take_k', 2, lambda r: [word(r), r.randint(0, 6)], lambda a: a[0][:a[1]], 'Pack[Str,Int]', 'Str'),
    ('char_at_k', 2, lambda r: (lambda w: [w, r.randint(0, len(w) - 1)])(word(r, 1)), lambda a: a[0][a[1]], 'Pack[Str,Int]', 'Char'),
    ('upper_reversed_dedup', 3, runs_text, lambda s: dedup(s)[::-1].upper(), 'Str', 'Str'),
]


def main(out):
    rng = random.Random(20261220)
    rows = []
    for name, level, gen, fn, tin, tout in CONCEPTS:
        ti, to = ST.parse_type(tin), ST.parse_type(tout)
        xs, seen = [], set()
        while len(xs) < 25:
            x = gen(rng); k = json.dumps(x)
            if k not in seen: seen.add(k); xs.append(x)
        cases = [{'input': x, 'output': fn(x)} for x in xs]
        for c in cases: ST.encode(c['input'], ti); ST.encode(c['output'], to)          # every value has its type
        rows.append({'id': f'str-{name}', 'level': level, 'cases': cases[:5], 'hidden': cases[5:],
                     'types': {'scheme': ST.SCHEME, 'in': tin, 'out': tout}, 'source': 'synthetic (LANG-STR, dev only)'})
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        for r in rows: f.write(json.dumps(r) + '\n')
    print(len(rows), 'tasks ->', out)


if __name__ == '__main__':
    main(sys.argv[1])
