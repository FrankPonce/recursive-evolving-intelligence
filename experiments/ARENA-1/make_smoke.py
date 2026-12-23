"""The made-up smoke tasks (written for ARENA-1, 2026-12-22; not taken from any benchmark). Writes smoke/<name>-*.jsonl.
Five string tasks, the last with no rule at all (it exercises the time limit), and five list tasks for LambdaBeam later."""
import json
from pathlib import Path

W = ['maple', 'river stone', 'Lamp', 'a quiet barn', 'Ox', 'copper kettle', 'tin']
P = [('north', 'gate'), ('blue', 'heron'), ('salt', 'marsh'), ('old', 'mill'), ('wet', 'clay'), ('red', 'kiln')]
L = [[4, 9, 2], [7, 1, 1, 8], [3], [6, 5, 10, 2, 2], [0, 12, 5], [8, 8, 1, 3]]
STR = [('upper', [[w] for w in W], lambda s: s.upper()),
       ('first2', [[w] for w in W], lambda s: s[:2]),
       ('suffix', [[w] for w in W], lambda s: s + '!'),
       ('join', [list(p) for p in P], lambda a, b: a + ' ' + b),
       ('norule', [[w] for w in W], lambda s: 'qz%d' % (sum(map(ord, s)) * 7919 % 1000))]
INT = [('reverse', [[x] for x in L], lambda x: x[::-1]), ('sum', [[x] for x in L], sum),
       ('add_n', [[i + 1, x] for i, x in enumerate(L)], lambda n, x: [v + n for v in x]),
       ('biggest', [[x] for x in L], max),
       ('norule', [[x] for x in L], lambda x: [sum(v * 7919 for v in x) % 97, len(x) * 31 % 17, 55])]
if __name__ == '__main__':
    out = Path(__file__).resolve().parent / 'smoke'; out.mkdir(exist_ok=True)
    for name, tasks in (('strings', STR), ('lists', INT)):
        for kind, cut in (('visible', slice(0, 4)), ('hidden', slice(4, None))):
            with open(out / f'{name}-{kind}.jsonl', 'w', encoding='utf-8', newline='\n') as f:
                for i, (_, xs, fn) in enumerate(tasks):
                    f.write(json.dumps({'id': f'smoke-{name}-{i}', 'set': name, 'inputs': xs[cut], 'outputs': [fn(*x) for x in xs[cut]]}) + '\n')
