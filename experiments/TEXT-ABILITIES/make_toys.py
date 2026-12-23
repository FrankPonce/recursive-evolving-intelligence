"""Toy pairs for the smoke and the unit tests: rules that are not on the writer's sheet, so they say nothing about the abilities.

    python -I make_toys.py FILE.jsonl

toy1  reverse; the control returns the first character's code            both should be solved
toy2  the list [text, 'kx']; the control [text, second argument]         needs a constant: shows that arm C's constants are really used
toy3  the letters in a scrambled order no short program gives            unsolved: spends the whole allowance
"""
import json
import sys

VIS = ['Plum', 'a tree', 'Go42now', 'river', 'Ox-bow']
HID = ['Cat', 'seven8', 'big Sky', 'moss', 'Quiz!', 'lamp', 'old Oak', 'b2b', 'Fern', 'ice cube']


def scramble(s): return ''.join(sorted(s, key=lambda c: (ord(c) * 7919 + len(s) * 31) % 101))


RULES = {
    'toy1': (('Str', 'Str', lambda s: s, lambda s: s[::-1]), ('Str', 'Int', lambda s: s, lambda s: ord(s[0]))),
    'toy2': (('Str', 'Seq[Str]', lambda s: s, lambda s: [s, 'kx']), ('Pack[Str,Str]', 'Seq[Str]', lambda s: [s, s[1:] + 'q'], lambda a: [a[0], a[1]])),
    'toy3': (('Str', 'Str', lambda s: s, scramble), ('Str', 'Int', lambda s: s, len)),
}


def toys():
    out = []
    for name, both in RULES.items():
        for role, (ti, to, arg, f) in zip(('test', 'control'), both):
            cases = lambda xs: [{'input': arg(x), 'output': f(arg(x))} for x in xs]  # noqa: B023, E731
            out.append({'id': f'{name}-{role}', 'pair': name, 'ability': name, 'role': role, 'types': {'in': ti, 'out': to},
                        'constants': ['kx'] if (name, role) == ('toy2', 'test') else [], 'cases': cases(VIS), 'hidden': cases(HID)})
    return out


if __name__ == '__main__':
    with open(sys.argv[1], 'w', encoding='utf-8', newline='\n') as f:
        f.writelines(json.dumps(t) + '\n' for t in toys())
