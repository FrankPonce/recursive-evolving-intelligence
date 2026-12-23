"""ORACLE-2 rows by composition shape. CUSTODIAN-SIDE, TOTALS ONLY (no ids, concepts, code). No new run.

    py -3.12 experiments/FORM-CHECK/oracle2_shapes.py ORACLE2_OUT FAMILIES_DIR

Composed: the task's code applies concepts at least twice. Chain: once assignments used in one place are inlined, the result
is concepts applied one inside the other to the bare input, as ORACLE-1's rule (oracle.py shape()). Everything else composed
is a non-chain. Solved = hidden_kernel, ORACLE-2's own field. Shapes are read from the authors' code, not from her program.
"""
import ast
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ORACLE-2'))


def shape(code, labels):
    try:
        fn = next(n for n in ast.parse(code.strip()).body if isinstance(n, ast.FunctionDef))
    except (SyntaxError, StopIteration):
        return 'unread'
    calls = sum(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in labels for n in ast.walk(fn))
    if calls < 2:
        return 'one concept' if calls else 'no concept'
    arg = fn.args.args[0].arg; env = {arg: 0}; body = [s for s in fn.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]

    def depth(e):
        """Number of concepts chained onto the bare input, or None."""
        if isinstance(e, ast.Name):
            return env.get(e.id)
        if isinstance(e, ast.Call) and isinstance(e.func, ast.Name) and e.func.id in labels and len(e.args) == 1 and not e.keywords:
            d = depth(e.args[0])
            return None if d is None else d + 1
        return None
    for s in body[:-1]:
        if not (isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name)):
            return 'non-chain'
        env[s.targets[0].id] = depth(s.value)
    d = depth(body[-1].value) if isinstance(body[-1], ast.Return) and body[-1].value is not None else None
    return 'chain' if d == calls else 'non-chain'


def branches(code, labels):
    """For a non-chain: True if two concept applications exist, neither inside the other's argument (assignments inlined);
    None if the code has statements this reading does not cover."""
    import copy
    fn = next(n for n in ast.parse(code.strip()).body if isinstance(n, ast.FunctionDef)); env = {}

    class In(ast.NodeTransformer):
        def visit_Name(self, n):
            return copy.deepcopy(env[n.id]) if n.id in env and isinstance(n.ctx, ast.Load) else n
    for st in fn.body:
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
            env[st.targets[0].id] = In().visit(st.value)
        elif isinstance(st, ast.Return):
            e = In().visit(st.value)
            con = [n for n in ast.walk(e) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in labels]
            inside = {id(n): {id(m) for m in ast.walk(n)} for n in con}
            return any(id(b) not in inside[id(a)] and id(a) not in inside[id(b)] for a in con for b in con if a is not b)
        elif not (isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant)):
            return None
    return None


def main():
    import oracle2 as O
    from verdict_oracle2 import rows
    out, fams = Path(sys.argv[1]), O._families(sys.argv[2])
    R = {a: rows(out, 'dev592', a) for a in 'AD'}
    res = {a: collections.defaultdict(collections.Counter) for a in R}
    for a, rs in R.items():
        for k, r in rs.items():
            fk, rec = O.resolve(fams, k)
            s = shape((rec or {}).get('code') or '', set(fams[fk]['concepts'])) if rec else 'no task record'
            if s in ('chain', 'non-chain'):
                n = sum(rec['code'].count(c + '(') for c in fams[fk]['concepts'])
                keys = [s, f'{s}, 3 or more applications' if n >= 3 else f'{s}, 2 applications']
                if s == 'non-chain':
                    b = branches(rec['code'], set(fams[fk]['concepts']))
                    keys.append('non-chain: ' + {True: 'two separate branches', False: 'one line with a plain step', None: 'other code'}[b])
                for k2 in keys[1:]:
                    res[a][k2]['attempted'] += 1; res[a][k2]['solved'] += r.get('hidden_kernel') is True
            res[a][s]['attempted'] += 1; res[a][s]['solved'] += r.get('hidden_kernel') is True
            res[a][s]['wrong fit'] += bool(r.get('found')) and r.get('hidden_kernel') is not True
    print(json.dumps({{'A': 'A today without concepts', 'D': 'D own concepts'}[a]: {s: dict(c) for s, c in sorted(v.items())}
                      for a, v in res.items()}, indent=1))


L = {'c1', 'c2'}
assert [shape(c, L) for c in ('def f(xs): return c1(c2(xs))', 'def f(xs):\n    y = c1(xs)\n    return c2(y)', 'def f(xs): return c1(xs) + c2(xs)',
        'def f(xs): return c1(xs[::-1])', 'def f(xs): return c1(c2(xs[1:]))', 'def f(q): return q', 'def f(')] == [
        'chain', 'chain', 'non-chain', 'one concept', 'non-chain', 'no concept', 'unread']
assert [branches(c, L) for c in ('def f(xs): return c1(xs) + c2(xs)', 'def f(xs): return c1(c2(xs[1:]))', 'def f(xs):\n    y = c1(xs)\n    return c2(y) + y')] == [True, False, True]
if __name__ == '__main__':
    main()
