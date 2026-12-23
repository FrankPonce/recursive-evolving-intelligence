"""BUILDERS-AT-STEPS measurement 1: the ceiling, with the author's own intermediate values. CUSTODIAN-SIDE: reads references.

    python ceiling.py OUT.json --tasks failed_ids.jsonl --families FAMILIES_DIR [--part i/n]      one process; parts are added with --add
    python ceiling.py OUT.json --tasks extra.jsonl --extra                                        rows {cases, hidden, source}: reported apart, no gate
    python ceiling.py OUT.json --add PART.json PART.json ...
    python ceiling.py --check                                                                    both runners on made-up tasks, secret words searched

Prints and writes totals only, also on errors: no ids, names, code, programs, values or per-task rows.
"""
import argparse
import ast
import collections
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import steps as P  # noqa: E402
from steps import D, W, compose1, const1, cosmos, dump, neuro_c2, reasoning, size, solver  # noqa: E402,F401

ALLOW = (0.1, 0.3, 1.0)                    # reference seconds each builder gets, alone, on one step; 0.3 decides
CALLS = 4                                  # a place in the code that runs more than this often per input is inside a loop
FAMILY_KEYS = {'concepts', 'sessions'}


# ---- the author's intermediate values ------------------------------------------------------------------------------
class Tape(ast.NodeTransformer):
    """Wraps every expression that is read, so that its value is noted; the program computes what it did before."""

    def __init__(self): self.n = 0

    def generic_visit(self, node):
        if isinstance(node, (ast.JoinedStr, ast.FormattedValue, ast.arguments)): return node
        node = super().generic_visit(node)
        if isinstance(node, (ast.Call, ast.BinOp, ast.UnaryOp, ast.Subscript, ast.ListComp, ast.IfExp, ast.Name, ast.List)) and isinstance(getattr(node, 'ctx', ast.Load()), ast.Load):
            self.n += 1
            return ast.copy_location(ast.Call(ast.Name('__note', ast.Load()), [ast.Constant(self.n), node], []), node)
        return node

    def visit_Call(self, node):                             # the called name itself is not a value
        node.args = [self.visit(a) for a in node.args]
        for k in node.keywords: k.value = self.visit(k.value)
        if isinstance(node.func, ast.Attribute): node.func.value = self.visit(node.func.value)
        self.n += 1
        return ast.copy_location(ast.Call(ast.Name('__note', ast.Load()), [ast.Constant(self.n), node], []), node)

    def visit_Starred(self, node): node.value = self.visit(node.value); return node


def reference(sources, code):
    """(function, tape): the author's function with every value noted; concept sources first, as ORACLE-2 loads them."""
    log = []

    def note(k, v):
        if type(v) is int or P.ints(v): log.append((k, list(v) if isinstance(v, list) else v))
        elif isinstance(v, tuple) and P.ints(list(v)): log.append((k, list(v)))
        return v
    env = {'__note': note}; t = Tape(); entry = None
    for i, src in enumerate([*sources, code]):
        tree = t.visit(ast.parse(src.strip()))
        if i == len(sources): entry = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)][-1]
        exec(compile(ast.fix_missing_locations(tree), '<author>', 'exec'), env)  # noqa: S102  (custodian-side author code)
    return env[entry], log


def recorded(fn, log, cases):
    """{behavior on the visible cases} of every place that has a value on each case, equally often and at most CALLS times; and does the
    reference give the answers?"""
    per, good = [], True
    for c in cases:
        log.clear(); y = fn(json.loads(json.dumps(c['input']))); good &= dump(list(y) if isinstance(y, tuple) else y) == dump(c['output'])
        z = collections.defaultdict(list)
        for k, v in log: z[k].append(v)
        per.append(z)
    out = set()
    for k in set.intersection(*(set(z) for z in per)) if per else ():
        n = {len(z[k]) for z in per}
        if len(n) == 1 and max(n) <= CALLS: out |= {dump([z[k][i] for z in per]) for i in range(max(n))}
    return out, good


# ---- builders, each alone on one step ------------------------------------------------------------------------------
def _deduce(st, step, u, v, s):
    old, D.INDUCE = D.INDUCE, None
    try:
        with solver.ab_ctx(): yield D.deduce(step, [], s), None
    finally: D.INDUCE = old


def _induction(st, step, u, v, s):
    if P.all_lists(v):
        with P.own_allowance(), solver.ab_ctx():
            for p in P.finite(D.INDUCE.cores(u, v, D.time.perf_counter() + s, 0)):
                if const1.fits(p, step['cases']): yield p, None; return


def _const(st, step, u, v, s): yield const1.stage(st.rei, step, s), None
def _compose(st, step, u, v, s): yield compose1.stage(st.rei, step, s), None
def _nc2(st, step, u, v, s): yield neuro_c2.stage(st.rei, step, s), None


def _decompose(st, step, u, v, s):
    p = reasoning.PEERS['decompose-v1'](st.rei.g, step, s)[0]
    yield (p if p is not None and reasoning.fits('decompose-v1', st.rei.g, p, step['cases']) else None), 'decompose-v1'


BUILDERS = {'induction': _induction, 'const': _const, 'deduce': _deduce, 'compose': _compose, 'decompose': _decompose, 'NEURO-C2': _nc2}
BEYOND = ('induction', 'const')                             # new at the answer itself, past one structural operator


class Solver:
    """build(u, v, builder, s): a program that turns u into v on every visible case, found by that builder alone within s."""

    def __init__(self, st): self.st, self.memo, self.runs = st, {}, 0

    def build(self, u, v, name, s):
        key = (dump(u), dump(v), name, s)
        if key not in self.memo:
            m = self.st.meter; m.limit = m.units() + round(s * W.SCALE); got = None; self.runs += 1
            step = {'cases': [{'input': a, 'output': b} for a, b in zip(u, v)]}
            try:
                with P.clean_ops():
                    for p, peer in BUILDERS[name](self.st, step, u, v, s):
                        if p is not None: got = (p, peer)
            except (W.WorkExhausted, *P.ERR): pass
            finally: m.limit = None
            self.memo[key] = got
        return self.memo[key]


class Ceiling:
    """One task. A leaf is a value needed on the visible and the hidden cases; the builder sees only the visible ones."""

    def __init__(self, st, notes, B):
        self.st, self.B, self.nv = st, B, len(st.xs); xs0 = dump(st.xs); self.hid = {}
        self.starts = [(v, q) for v, q in st.lists if dump(v) in notes or dump(v) == xs0]
        self.goals, keep = [], set()
        for g in P.inverse_goals(st.ys + st.hy):
            if all(self.known(l) or dump(l[:self.nv]) in notes for l in g.leaves) and not all(self.known(l) for l in g.leaves): self.goals.append((g.kind, g.leaves))
        for g, q in P.rest_goals(st.lists, st.ys):
            k = dump(g.leaves[0])
            if k in st.tab or k not in notes or (g.text, k) in keep: continue
            h = self.hidden(q); form = next(f for f in P.REST if f[0] == g.text)
            if h is None or not P.all_lists(h): continue
            more = [form[1](a, y) for a, y in zip(h, st.hy)]
            if all(b is not None for b in more): keep.add((g.text, k)); self.goals.append(('rest', [g.leaves[0] + more]))

    def hidden(self, q):
        k = dump(q)
        if k not in self.hid: self.hid[k] = P.values(q, self.st.hx)
        return self.hid[k]

    def known(self, leaf):
        q = self.st.tab.get(dump(leaf[:self.nv])); h = self.hidden(q) if q is not None else None
        return h is not None and dump(h) == dump(leaf[self.nv:])

    def built(self, leaf, kind, s, new):
        """The builder that makes this leaf from a value she has, right on all visible and hidden cases, or None."""
        v = leaf[:self.nv]
        for u, q in self.starts:
            if dump(u) == dump(v): continue
            for b in BUILDERS:
                is_new = kind != 'answer' or (b in BEYOND and dump(u) not in self.st.near)
                if is_new != new: continue
                got = self.B.build(u, v, b, s); H = self.hidden(q) if got else None
                if got and H is not None and P.all_lists(H):
                    w = P.values(got[0], u + H, self.st.rei, got[1])
                    if w is not None and dump(w) == dump(leaf): return b
        return None

    def covered(self, s, new=True):
        """(goal kind, builder) of the first path that is right everywhere, or None."""
        for kind, leaves in self.goals:
            if not new and kind != 'answer': continue
            by = [None if self.known(l) else self.built(l, kind, s, new) or False for l in leaves]
            if False not in by: return kind, next(b for b in by if b)
        return None


def one(rei, task, sources, code):
    """Counts of one task."""
    P.assert_language(rei); fn, log = reference(sources, code); notes, good = recorded(fn, log, task['cases'])
    n = collections.Counter()
    if not recorded(fn, log, task['hidden'])[1] or not good: n['reference does not give the answers'] += 1; return n

    def measure(st):
        B = Solver(st); c = Ceiling(st, notes, B); hit = None
        n['reached'] += 1; n['has a value of the author beyond the input'] += len(c.starts) > 1
        n['has a new goal the author computes too'] += any(k != 'answer' for k, _ in c.goals)
        for s in ALLOW:
            hit = hit or c.covered(s); n[f'covered at {s} s'] += hit is not None
            if s == 0.3:
                if hit: n[f'at 0.3 s: goal {hit[0]}'] += 1; n[f'at 0.3 s: builder {hit[1]}'] += 1
                else: n["only a path today's stages allow, at 0.3 s"] += c.covered(s, new=False) is not None
        small = hit is not None and n['covered at 0.3 s'] > 0
        if not small:                                        # beside it: with every program of level 2 or less computed
            st.use(st.level2()); small = Ceiling(st, notes, B).covered(0.3) is not None
        n['covered at 0.3 s with all of level 2'] += small; n['builder runs'] += B.runs
        return True
    if P.at_bidir_end(rei, task, measure) is None: n['default never reaches the end of bidir'] += 1
    return n


def finish(n, tasks, gate, out):
    res = {'tasks': tasks, **dict(sorted(n.items()))}
    bad = {k: v for k, v in n.items() if k.startswith('error') or k in ('reference does not give the answers', 'default never reaches the end of bidir', 'no reference')}
    if gate and tasks == P.N_NONE:
        c = n['covered at 0.3 s']; lost = sum(bad.values())
        res['verdict'] = f"gate 1 {'passed' if c >= 40 else 'NOT DECIDED (tasks lost to faults)' if c + lost >= 40 else 'FAILED'}: {c} covered at 0.3 s, 40 needed"
    else: res['verdict'] = 'part, extra or made up: no gate'
    Path(out).parent.mkdir(parents=True, exist_ok=True); Path(out).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8', newline='\n'); print(json.dumps(res, indent=1))


def main(argv=None):
    if (sys.argv[1:] if argv is None else argv) == ['--check']: import check; return check.main()
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--tasks'); ap.add_argument('--families'); ap.add_argument('--part', default='1/1')
    ap.add_argument('--extra', action='store_true'); ap.add_argument('--made-up', action='store_true'); ap.add_argument('--add', nargs='+'); a = ap.parse_args(argv)
    if a.add:
        n, tasks = collections.Counter(), 0
        for f in a.add: r = json.loads(Path(f).read_text(encoding='utf-8')); tasks += r.pop('tasks'); r.pop('verdict'); n.update(r)
        finish(n, tasks, True, a.out); return 0
    rows = [json.loads(l) for l in Path(a.tasks).read_text(encoding='utf-8').splitlines() if l.strip()]
    if not a.extra and not a.made_up and len(rows) != P.N_NONE: sys.exit(f'integrity: {len(rows)} tasks, the plan says {P.N_NONE}')
    i, k = map(int, a.part.split('/')); rows = rows[i - 1::k]; fams = {}
    if not a.extra:
        for f in sorted(Path(a.families).glob('S[0-3].json')):
            d = json.loads(f.read_text(encoding='utf-8-sig'))
            if not FAMILY_KEYS <= set(d): sys.exit('a family file does not have the fields concepts and sessions')
            fams[f.stem] = d
    rei = P.ready(); n = collections.Counter(); t0 = time.time()
    with solver.language():
        for j, t in enumerate(rows):
            try:
                with P.silent():
                    if a.extra: sources, code = [], t['source']
                    else:
                        fam = fams.get(t['id'][:2]); rec = next((r for r in (fam or {'sessions': {}})['sessions'].get(t['id'][2], []) if r['id'] == t['id'][4:]), None)
                        if rec is None: n['no reference'] += 1; continue
                        sources, code = [s for _, s in sorted(fam['concepts'].items())], rec['code']
                    n.update(one(rei, t, sources, code))
            except (Exception, W.WorkExhausted, SystemExit, P.Stop) as e:  # noqa: BLE001
                n[f'error {P.error_name(e)}'] += 1
            if (j + 1) % 10 == 0: print(f'{j + 1} of {len(rows)} tasks, {round((time.time() - t0) / 60)} min', flush=True)
    finish(n, len(rows), not a.extra and not a.made_up, a.out); return 0


if __name__ == '__main__':
    try: code = main()
    except Exception as e: code = f'stopped: {P.error_name(e)}'  # noqa: BLE001  (no message, no traceback: it could quote a reference)
    sys.exit(code)
