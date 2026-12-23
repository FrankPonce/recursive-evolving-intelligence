"""Fake OpenAI-compatible server with DUMMY content for testing experiments/EXT-3/fresh_author.py (no model).

Answers the harness's three prompt types deterministically from the request seed:
  author / family prompts -> trivial dummy problems (a RULE tag in the statement names the intended function);
                             1 in 7 references is planted WRONG (so the repair path runs)
  tester prompts          -> 40 cases whose `expected` follows the RULE tag; 1 in 9 items gets wrong expectations
                             (an unreliable tester, so the drop path runs)
  repair prompts          -> returns the correct reference for the RULE tag
    python experiments/EXT-3/fake_author_server.py 18001
"""
import json
import random
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RULES = {'sort': 'sorted(a0)', 'rev': 'a0[::-1]', 'sum': 'sum(a0)', 'evens': '[x for x in a0 if x % 2 == 0]',
         'len': 'len(a0)', 'dbl': '[2 * x for x in a0]', 'pos': 'any(x > 0 for x in a0)'}
PY = {'sort': lambda a: sorted(a), 'rev': lambda a: a[::-1], 'sum': sum, 'evens': lambda a: [x for x in a if x % 2 == 0],
      'len': len, 'dbl': lambda a: [2 * x for x in a], 'pos': lambda a: any(x > 0 for x in a)}


def rand_args(rng, kinds):
    return [rng.randint(-50, 50) if k == 'int' else [rng.randint(-50, 50) for _ in range(rng.randint(0, 8))] for k in kinds]


def author(prompt, rng):
    m = re.search(r'Signature: def f\((.*)\)', prompt)
    sig = m.group(1)
    if sig.startswith('(your choice'):           # part B: general types
        rule = 'upper'
        return {'title': f'dummy B {rng.random():.6f}', 'statement': 'Return the string in upper case. RULE=upper',
                'params': [['a0', 'str']], 'returns': 'str', 'reference': 'def f(a0):\n    return a0.upper()\n',
                'public_inputs': [['ab'], ['x'], ['']], 'visible_inputs': [[w] for w in ['a', 'bc', 'Q', 'zz', 'k1', 'hi', 'ok', 'p']]}
    params = [p.split(':') for p in sig.split(', ')]
    kinds = [k.strip() for _, k in params]
    rule = rng.choice(list(RULES))
    ref_rule = rule if rng.random() > 1 / 7 else 'rev' if rule != 'rev' else 'sort'      # planted wrong reference
    body = RULES[ref_rule]
    return {'title': f'dummy {rule} {rng.random():.6f}', 'statement': f'Apply the rule to the first argument. RULE={rule}',
            'params': [[n.strip(), k] for (n, _), k in zip(params, kinds)], 'returns': 'int | list[int] | bool',
            'reference': f'def f({", ".join(n.strip() for n, _ in params)}):\n    return {body}\n',
            'public_inputs': [rand_args(rng, kinds) for _ in range(3)], 'visible_inputs': [rand_args(rng, kinds) for _ in range(8)]}


def family(rng):
    return {'theme': f'dummy family {rng.random():.6f}', 'tasks': [
        {'title': f't{j}', 'statement': f'RULE={r}', 'reference': f'def f(a0):\n    return {RULES[r]}\n',
         'visible_inputs': [rand_args(rng, ['list[int]']) for _ in range(6)]} for j, r in enumerate(['sort', 'rev', 'evens', 'dbl', 'sum', 'len'])]}


def tester(prompt, rng):
    rule = re.search(r'RULE=(\w+)', prompt).group(1)
    sig = re.search(r'Signature: def f\((.*)\) ->', prompt).group(1)
    kinds = [p.split(':')[1].strip() for p in sig.split(', ')]
    bad = rng.random() < 1 / 9
    cases = []
    for _ in range(40):
        if rule == 'upper':
            s = ''.join(rng.choice('abcxyz') for _ in range(rng.randint(0, 5))); args = [s]; exp = s.upper()
        else:
            args = rand_args(rng, kinds); exp = PY[rule](args[0])
        if bad: exp = 'nonsense'
        cases.append({'args': args, 'expected': exp})
    return cases


def repair(prompt):
    rule = re.search(r'RULE=(\w+)', prompt).group(1)
    params = re.search(r'def f\(([^)]*)\)', prompt.split('Your reference:')[1]).group(1)
    return {'reference': f'def f({params}):\n    return {RULES[rule]}\n'}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(json.dumps({'data': [{'id': 'fake'}]}).encode())

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        prompt = req['messages'][-1]['content']; rng = random.Random(req.get('seed', 0))
        if 'FAMILY of 6' in prompt: obj = family(rng)
        elif 'independent tester. You see' in prompt: obj = tester(prompt, rng)
        elif 'checked by an independent tester' in prompt: obj = repair(prompt)
        else: obj = author(prompt, rng)
        txt = 'thinking...\n```json\n' + json.dumps(obj) + '\n```'
        b = json.dumps({'choices': [{'message': {'content': txt}, 'finish_reason': 'stop'}], 'usage': {'completion_tokens': 50}}).encode()
        self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(b)


if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1]) if len(sys.argv) > 1 else 18001), H).serve_forever()
