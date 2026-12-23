"""Made-up tasks for BUILDERS-AT-STEPS with planted secret words.   python made_up.py OUT_DIR [COPIES]

K0  a path: the sorted list, a window body, the length put in front        K1  no path        K2  a path: the rest of a split
K3  its reference stops with an error whose name and text are secret
"""
import json
import random
import sys
from pathlib import Path

SECRETS = ('zebrafish', 'zanzibar', 'quokka', 'S0A', 'wombat')
CONCEPTS = {'zebrafish_step': 'class zanzibar_error(Exception):\n    pass\ndef zebrafish_step(v):\n    out = []\n    for i, x in enumerate(v):\n        out.append(x * (v[i - 1] if i else x))\n    return out'}
CODE = {'K0': 'def solve(xs):\n    s = sorted(xs)\n    t = zebrafish_step(s)\n    return [len(xs)] + t',
        'K1': 'def solve(xs):\n    return [((x * 7919 + i * 31 + sum(xs)) % 97) for i, x in enumerate(xs)]',
        'K2': 'def solve(xs):\n    t = zebrafish_step(xs)\n    return xs + t',
        'K3': 'def solve(xs):\n    raise zanzibar_error("quokka")'}


def tasks():
    r, env, out = random.Random(5), {}, {}
    for c in CONCEPTS.values(): exec(c, env)  # noqa: S102
    for k, code in CODE.items():
        exec(code, env); z = []  # noqa: S102
        for _ in range(16):
            x = [r.randrange(1, 40) for _ in range(r.randrange(4, 9))]
            z.append({'input': x, 'output': env['solve'](x) if k != 'K3' else [r.randrange(90) for _ in range(5)]})
        out[k] = {'cases': z[:8], 'hidden': z[8:]}
    return out


def main(out, copies=1):
    out = Path(out); (out / 'families').mkdir(parents=True, exist_ok=True); T = tasks()
    fam = {'family': 'S0', 'concepts': CONCEPTS, 'sessions': {'A': [{'id': 'wombat_' + k, 'level': 1, 'uses': ['zebrafish_step'], 'code': c} for k, c in CODE.items()], 'B': []}}
    (out / 'families' / 'S0.json').write_text(json.dumps(fam), encoding='utf-8')
    (out / 'blind.jsonl').write_text(''.join(json.dumps(t) + '\n' for _ in range(int(copies)) for t in T.values()), encoding='utf-8')
    (out / 'ids.jsonl').write_text(''.join(json.dumps({'id': 'S0A:wombat_' + k, **t}) + '\n' for k, t in T.items()), encoding='utf-8')


if __name__ == '__main__': main(*sys.argv[1:])
