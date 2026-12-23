"""Check (and with --fill complete) CURRICULUM-2 lessons: see LESSON_FORMAT.md. Standard library only.

    py -3.12 check_lessons.py lessons [--fill] [--syllabus SYLLABUS.json]

Exit status 0 when every lesson is correct. `student_view` returns exactly what the learner is given.
"""
import argparse
import ast
import copy
import json
import pathlib
import re
import sys

FORMAT = 'curriculum2-lesson-v1'
KEYS = {'format', 'id', 'title', 'notes', 'types', 'args', 'requires', 'reference_python', 'cases', 'steps', 'trace_cases', 'traces'}
PATTERN_KEYS = {'direct': {'python'}, 'each': {'over', 'python'}, 'keep': {'over', 'python'},
                'state': {'over', 'start', 'update', 'result'}, 'repeat': {'start', 'while', 'update', 'at_most', 'result'}}
COMMON = {'name', 'pattern', 'reads', 'type'}
HIDDEN_STEP = {'python', 'start', 'update', 'while', 'at_most'}
FUNCS = {'len': len, 'sum': sum, 'min': min, 'max': max, 'abs': abs, 'sorted': sorted}
SAFE = dict(FUNCS, range=range, enumerate=enumerate, zip=zip, reversed=reversed, list=list, tuple=tuple, dict=dict, set=set,
            int=int, bool=bool, any=any, all=all, divmod=divmod, map=map, filter=filter)
NAME = re.compile(r'[a-z]{2,}(_?[a-z0-9]+)*$')
ARG = re.compile(r'[a-z][a-z0-9]*$')
ID = re.compile(r'[a-z]{2,}(-[a-z0-9]+)*$')
EXPR_OK = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Call, ast.Name, ast.Load, ast.Constant,
           ast.Subscript, ast.Slice, ast.List, ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Mod, ast.USub, ast.Not, ast.And,
           ast.Or, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn)
OPS = (ast.BinOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Call, ast.Subscript)
REPEAT_CAP = 10000


class Bad(ValueError):
    pass


# ---- types ---------------------------------------------------------------------------------------------------------
def parse_type(s):
    toks = re.findall(r'[A-Za-z]+|[\[\],]', s)
    if ''.join(toks) != s.replace(' ', ''): raise Bad(f'bad type {s!r}')
    pos = 0

    def one():
        nonlocal pos
        if pos >= len(toks): raise Bad(f'bad type {s!r}')
        t = toks[pos]; pos += 1
        if t in ('Int', 'Bool'): return (t,)
        if t not in ('Seq', 'Tup', 'Pack') or toks[pos:pos + 1] != ['[']: raise Bad(f'bad type {s!r}')
        pos += 1; items = [one()]
        while toks[pos:pos + 1] == [',']: pos += 1; items.append(one())
        if toks[pos:pos + 1] != [']']: raise Bad(f'bad type {s!r}')
        pos += 1
        if t == 'Seq' and len(items) != 1: raise Bad(f'bad type {s!r}')
        return (t, *items)
    out = one()
    if pos != len(toks): raise Bad(f'bad type {s!r}')
    return out


def has_type(v, t):
    if t[0] == 'Int': return type(v) is int and abs(v) <= 10 ** 9
    if t[0] == 'Bool': return type(v) is bool
    if not isinstance(v, list): return False
    if t[0] == 'Seq': return all(has_type(x, t[1]) for x in v)
    return len(v) == len(t) - 1 and all(has_type(x, u) for x, u in zip(v, t[1:]))


def plain(v):
    if isinstance(v, (tuple, list)): return [plain(x) for x in v]
    return v


def same(a, b):
    return json.dumps(plain(a)) == json.dumps(plain(b))


# ---- Python, restricted --------------------------------------------------------------------------------------------
def expression(text, names, limit, where):
    if not isinstance(text, str): raise Bad(f'{where}: expression must be text')
    try:
        tree = ast.parse(text, mode='eval')
    except SyntaxError as e:
        raise Bad(f'{where}: not a Python expression ({e.msg})') from None
    n = 0
    called = set()
    for x in ast.walk(tree):
        if not isinstance(x, EXPR_OK): raise Bad(f'{where}: {type(x).__name__} is not allowed in an expression')
        if isinstance(x, ast.Constant) and type(x.value) not in (int, bool): raise Bad(f'{where}: only whole numbers')
        if isinstance(x, OPS): n += 1
        if isinstance(x, ast.Call):
            if not isinstance(x.func, ast.Name) or x.keywords: raise Bad(f'{where}: bad call')
            called.add(id(x.func))
    for x in ast.walk(tree):
        if isinstance(x, ast.Name) and x.id not in names and not (id(x) in called and x.id in FUNCS):
            raise Bad(f'{where}: unknown name {x.id!r} (add it to reads or requires)')
    if n > limit: raise Bad(f'{where}: {n} operations, at most {limit}; split the step')
    code = compile(tree, where, 'eval')
    return lambda env: eval(code, {'__builtins__': {}, **FUNCS, **env})  # noqa: S307  (whitelisted syntax)


def function(text, name, nargs, where):
    """The one function `name` defined by `text`, with a small set of builtins and no imports or attributes with underscores."""
    try:
        tree = ast.parse(text)
    except SyntaxError as e:
        raise Bad(f'{where}: not Python ({e.msg})') from None
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef) or tree.body[0].name != name:
        raise Bad(f'{where}: must define exactly one function {name}')
    if len(tree.body[0].args.args) != nargs: raise Bad(f'{where}: {name} must take {nargs} argument(s)')
    for x in ast.walk(tree):
        if isinstance(x, (ast.Import, ast.ImportFrom, ast.ClassDef, ast.Global, ast.Nonlocal, ast.With, ast.Try)):
            raise Bad(f'{where}: {type(x).__name__} is not allowed')
        if isinstance(x, ast.Attribute) and x.attr.startswith('_') or isinstance(x, ast.Name) and x.id.startswith('__'):
            raise Bad(f'{where}: names with leading underscores are not allowed')
    env = {'__builtins__': SAFE}
    exec(compile(tree, where, 'exec'), env)  # noqa: S102  (author's reference code, restricted above)
    return env[name]


# ---- one lesson ----------------------------------------------------------------------------------------------------
class Lesson:
    def __init__(self, d, earlier):
        """earlier: {id: Lesson} of the lessons that may be required."""
        self.d = d
        extra = set(d) - KEYS
        if extra: raise Bad(f'unknown fields {sorted(extra)}')
        missing = KEYS - {'notes', 'traces'} - set(d)
        if missing: raise Bad(f'missing fields {sorted(missing)}')
        if d['format'] != FORMAT: raise Bad('wrong format')
        if not ID.match(d['id']): raise Bad('bad id')
        self.tin, self.tout = parse_type(d['types']['in']), parse_type(d['types']['out'])
        if set(d['types']) != {'in', 'out'}: raise Bad('types has in and out only')
        self.multi = self.tin[0] == 'Pack'
        self.argtypes = list(self.tin[1:]) if self.multi else [self.tin]
        self.args = d['args']
        if len(self.args) != len(self.argtypes) or len(set(self.args)) != len(self.args) or not all(ARG.match(a) for a in self.args):
            raise Bad('args: one short lower-case name per argument')
        for r in d['requires']:
            if r not in earlier: raise Bad(f'requires {r!r}, which is not an earlier lesson')
        self.lib = {r.replace('-', '_'): (lambda L: lambda *a: L.run(list(a)))(earlier[r]) for r in d['requires']}
        self.ref = function(d['reference_python'], 'solve', len(self.args), 'reference_python')
        self.steps = []
        seen = set(self.args)
        if not 2 <= len(d['steps']) <= 6: raise Bad('2 to 6 steps')
        for s in d['steps']: self.steps.append(self.compile_step(s, seen)); seen.add(s['name'])
        used = {r for s in d['steps'] for r in s['reads']}
        idle = [s['name'] for s in d['steps'][:-1] if s['name'] not in used]
        if idle: raise Bad(f'steps never used: {idle}')
        text = json.dumps(d['steps'])
        for r in d['requires']:
            if not re.search(r'\b' + r.replace('-', '_') + r'\(', text): raise Bad(f'requires {r!r} but no step calls it')

    def compile_step(self, s, seen):
        w = f"step {s.get('name')!r}"
        pat = s.get('pattern')
        if pat not in PATTERN_KEYS: raise Bad(f'{w}: unknown pattern {pat!r}')
        want = COMMON | PATTERN_KEYS[pat]
        if set(s) != want: raise Bad(f'{w}: fields must be {sorted(want)}')
        if not NAME.match(s['name']) or s['name'] in seen or s['name'] in SAFE or s['name'] in ('item', 'item2', 'index'):
            raise Bad(f'{w}: bad or repeated name')
        if s['name'] in self.lib: raise Bad(f'{w}: name of a lesson')
        bad = [r for r in s['reads'] if r not in seen]
        if bad: raise Bad(f'{w}: reads {bad}, not an argument or earlier step')
        names = set(s['reads']) | set(self.lib)
        out = {'s': s, 'type': parse_type(s['type'])}
        ex = lambda k, t, more=(), lim=8: expression(t, names | set(more), lim, f'{w} {k}')  # noqa: E731
        if pat == 'direct': out['f'] = ex('python', s['python'], (), 3); return out
        if 'over' in s:
            over = s['over'] if isinstance(s['over'], list) else [s['over']]
            if not 1 <= len(over) <= (2 if pat == 'state' else 1) or not set(over) <= set(s['reads']):
                raise Bad(f'{w}: over must name one sequence (state: up to two) listed in reads')
            out['over'] = over
        items = ['index'] + (['item'] if 'over' in out else []) + (['item2'] if len(out.get('over', [])) == 2 else [])
        if pat in ('each', 'keep'): out['f'] = ex('python', s['python'], items); return out
        vs = list(s['start'])
        if not 1 <= len(vs) <= 3 or set(vs) != set(s['update']) or not all(NAME.match(v) for v in vs):
            raise Bad(f'{w}: 1 to 3 state variables, the same in start and update, named with two letters or more')
        if set(vs) & (names | set(items)): raise Bad(f'{w}: a state variable repeats another name')
        if set(s['result']) != {'var', 'take'} or s['result']['var'] not in vs or s['result']['take'] not in ('last', 'history'):
            raise Bad(f'{w}: bad result')
        out['vars'] = vs
        out['start'] = {v: ex(f'start {v}', s['start'][v]) for v in vs}
        out['update'] = {v: ex(f'update {v}', s['update'][v], items + vs) for v in vs}
        if pat == 'repeat':
            out['while'] = ex('while', s['while'], ['index'] + vs); out['at_most'] = ex('at_most', s['at_most'])
        return out

    def unpack(self, x):
        return list(x) if self.multi else [x]

    def run(self, args, record=None):
        env = dict(zip(self.args, copy.deepcopy(args)))
        v = None
        for c in self.steps:
            v, rec = self.run_step(c, env)
            if not has_type(v, c['type']): raise Bad(f"step {c['s']['name']!r}: value {v!r} is not of type {c['s']['type']}")
            env[c['s']['name']] = v
            if record is not None: record[c['s']['name']] = rec
        return v

    def run_step(self, c, env):
        s = c['s']; pat = s['pattern']
        e = {k: env[k] for k in s['reads']} | self.lib
        if pat == 'direct': v = plain(c['f'](e)); return v, {'value': v}
        if pat in ('each', 'keep'):
            seq = env[c['over'][0]]
            rows = [{'index': i, 'item': x, 'gives': plain(c['f'](e | {'index': i, 'item': x}))} for i, x in enumerate(seq)]
            if pat == 'keep':
                if not all(type(r['gives']) is bool for r in rows): raise Bad(f"step {s['name']!r}: the test must give true or false")
                v = [r['item'] for r in rows if r['gives']]
            else: v = [r['gives'] for r in rows]
            return v, {'rows': rows, 'value': v}
        st = {k: plain(f(e)) for k, f in c['start'].items()}
        start, rows, hist = dict(st), [], [st[s['result']['var']]]

        def turn(extra):
            nonlocal st
            new = {k: plain(f(e | extra | st)) for k, f in c['update'].items()}
            for k, v in new.items():
                flat = pat == 'repeat' and isinstance(v, list) and all(type(x) is int for x in v)
                if type(v) not in (int, bool) and not flat: raise Bad(f"step {s['name']!r}: state {k!r} has a bad value {v!r}")
            rows.append({**extra, 'before': st, 'after': new}); st = new; hist.append(new[s['result']['var']])
        if pat == 'state':
            for i, xs in enumerate(zip(*[env[o] for o in c['over']])):
                turn({'index': i} | dict(zip(('item', 'item2'), xs)))
            rec = {'start': start, 'rows': rows}
        else:
            most = c['at_most'](e)
            if type(most) is not int or most > REPEAT_CAP: raise Bad(f"step {s['name']!r}: at_most must be a number up to {REPEAT_CAP}")
            i = 0
            while i < most and c['while'](e | {'index': i} | st) is True: turn({'index': i}); i += 1
            if c['while'](e | {'index': i} | st) is True: raise Bad(f"step {s['name']!r}: at_most is too small")
            rec = {'start': start, 'rows': rows, 'at_most': most}
        v = plain(hist if s['result']['take'] == 'history' else hist[-1])
        return v, rec | {'value': v}

    def check(self, fill=False):
        d = self.d; errs = []
        if not 4 <= len(d['cases']) <= 8: errs.append('4 to 8 cases')
        if sum(bool(c.get('edge')) for c in d['cases']) < 2: errs.append('at least two cases marked edge')
        if len({json.dumps(c['input']) for c in d['cases']}) != len(d['cases']): errs.append('repeated case')
        for i, c in enumerate(d['cases']):
            try:
                if set(c) - {'input', 'output', 'edge'}: raise Bad('unknown field')
                if not has_type(c['input'], self.tin): raise Bad(f"input is not of type {d['types']['in']}")
                if any(isinstance(a, list) and len(a) > 12 for a in self.unpack(c['input'])): raise Bad('lists of at most 12 items')
                want = plain(self.ref(*copy.deepcopy(self.unpack(c['input']))))
                if not has_type(want, self.tout): raise Bad(f"reference answer {want!r} is not of type {d['types']['out']}")
                if fill: c['output'] = want
                if 'output' not in c: raise Bad('no output (use --fill)')
                if not same(c['output'], want): raise Bad(f"output {c['output']!r}, the reference gives {want!r}")
                got = self.run(self.unpack(c['input']))
                if not same(got, want): raise Bad(f'the steps give {got!r}, the reference gives {want!r}')
            except Exception as e:  # noqa: BLE001
                errs.append(f'case {i}: {e if isinstance(e, Bad) else type(e).__name__ + ": " + str(e)}')
        outs = [json.dumps(c.get('output')) for c in d['cases']]
        if len(set(outs)) < 3: errs.append('fewer than 3 different answers')
        tc = d['trace_cases']
        if not 1 <= len(tc) <= 2 or len(set(tc)) != len(tc) or not all(type(i) is int and 0 <= i < len(d['cases']) for i in tc):
            return errs + ['trace_cases: 1 or 2 case numbers (from 0)']
        if errs: return errs
        want = []
        for i in tc:
            rec = {}; self.run(self.unpack(d['cases'][i]['input']), rec); want.append({'case': i, 'steps': rec})
        if fill: d['traces'] = want
        if not same(d.get('traces'), want): errs.append('traces do not agree with the steps (use --fill)')
        loops = [s['name'] for s in d['steps'] if s['pattern'] != 'direct']
        for n in loops:
            if max(len(t['steps'][n]['rows']) for t in want) < 3: errs.append(f'step {n!r}: no trace with 3 rows')
        return errs


def student_view(d):
    """What the learner is given: no English, no Python."""
    steps = [{k: v for k, v in s.items() if k not in HIDDEN_STEP} | ({'state': list(s['start'])} if 'start' in s else {}) for s in d['steps']]
    calls = [[r for r in d['requires'] if re.search(r'\b' + r.replace('-', '_') + r'\(', json.dumps(s))] for s in d['steps']]
    for s, c in zip(steps, calls): s['calls'] = c
    return {'id': d['id'], 'types': d['types'], 'args': d['args'], 'requires': d['requires'],
            'cases': [{'input': c['input'], 'output': c['output']} for c in d['cases']], 'steps': steps, 'traces': d['traces']}


def load(folder, syllabus=None):
    """({id: dict} in syllabus order, or name order without a syllabus)."""
    files = {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in sorted(pathlib.Path(folder).glob('*.json'))}
    if syllabus is None:
        done, order = set(), []
        while len(order) < len(files):
            ready = [i for i in files if i not in done and set(files[i].get('requires', [])) <= done]
            if not ready: order += [i for i in files if i not in done]; break
            order += ready; done |= set(ready)
        return {i: files[i] for i in order}
    order = [x['id'] for x in syllabus['lessons']]
    return {i: files[i] for i in sorted(files, key=lambda i: order.index(i) if i in order else len(order))}


def check_all(folder, syllabus=None, fill=False):
    """{id: [problems]}"""
    out, ok = {}, {}
    listed = {x['id']: x for x in syllabus['lessons']} if syllabus else None
    for i, d in load(folder, syllabus).items():
        try:
            if d.get('id') != i: raise Bad('id differs from the file name')
            if listed is not None:
                if i not in listed: raise Bad('not in the syllabus')
                if d['types'] != {'in': listed[i]['in'], 'out': listed[i]['out']}: raise Bad('types differ from the syllabus')
            L = Lesson(d, ok); out[i] = L.check(fill)
            if not out[i]:
                ok[i] = L
                if fill: (pathlib.Path(folder) / f'{i}.json').write_text(json.dumps(d, indent=1) + '\n', encoding='utf-8', newline='\n')
        except Bad as e:
            out[i] = [str(e)]
        except (KeyError, TypeError, AttributeError) as e:
            out[i] = [f'malformed lesson: {type(e).__name__} {e}']
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder'); ap.add_argument('--fill', action='store_true'); ap.add_argument('--syllabus')
    a = ap.parse_args(argv)
    syl = json.loads(pathlib.Path(a.syllabus).read_text(encoding='utf-8')) if a.syllabus else None
    rep = check_all(a.folder, syl, a.fill)
    for i, errs in rep.items():
        print(f"{'OK ' if not errs else 'BAD'} {i}")
        for e in errs: print('     ', e)
    if not rep: print('no lessons found')
    return 0 if rep and not any(rep.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
