"""EXT-3 compatibility audit: which benchmark tasks can the EXISTING REI core represent at all? (2026-12-20)

Reads pinned copies of the candidate benchmarks (downloaded by the custody step into a data directory OUTSIDE the
repository), classifies every task by the types of its test inputs and outputs, and reports counts by benchmark,
split and reason. Only aggregate counts are written for held-out tasks; per-task rows (ids and reasons, no content)
and converted REI tasks are written for the development split only.

REI's representable format (read from the kernel and solver, not assumed):
  * one argument: `cosmos.execute(p, x, {})` takes a single JSON value; every REI component (deduce, bidir, REI-best)
    builds tasks as {'cases': [{'input': x, 'output': y}]} (rei/solver.py);
  * value kinds the kernel accepts: number, text, list, record, bool, null (cosmos.kind), with bounds |v| <= 1e12,
    <= 256 items per collection, nesting depth <= 8, <= 64 KiB serialized (cosmos.bounded);
  * what REI's operators are built for: lists of numbers (language v2 bodies receive "FLAT lists of numbers", h_map /
    h_filter bodies take numbers; positional.py, substrates.py). Text and record operators exist in the base kernel
    but no REI component was developed or validated on them.
Tiers (a task is put in the first tier it satisfies):
  native        one argument, a flat list of integers; output a flat list of integers, an integer or a bool; all values
                and sizes inside the kernel's bounds. This is REI's development format.
  kernel-scalar one integer argument, same outputs: representable by the kernel, never used in REI's development.
  packable      several arguments, each an integer or a flat integer list: representable only through a declared
                encoding (e.g. [list, k] as one nested value). NOT used in phase 1 (existing core, no extension).
  unsupported   everything else, with reasons (several may apply; the primary reason is the first in REASONS order).
Usage (pyarrow from an isolated uv environment, data read in isolated mode):
  uv run --no-project --with pyarrow python -I experiments/EXT-3/compat_audit.py --data DIR --out experiments/EXT-3/results/compat_audit.json \
         [--dev-out DIR/converted] [--dev-frac 0.2]
DIR layout (custody step, see docs/research/ext-3-benchmark-design.md): mbppplus/*.parquet and humanevalplus/*.parquet (EvalPlus
on Hugging Face, pinned shas),
lcb/test6.jsonl, list_functions/cNNN/task.json. Missing sources are reported as missing, not guessed.
Safety: nothing shipped in the data is executed. EvalPlus reference inputs/outputs are literals in the test strings,
parsed with ast.literal_eval only; LiveCodeBench's pickled private tests are NEVER
unpickled (untrusted pickle executes code), so LCB tasks are classified from their public tests.
"""
import argparse
import os
import ast
import hashlib
import json
import sys
from pathlib import Path

BOUND, MAX_ITEMS, MAX_BYTES = 10 ** 12, 256, 65536
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rei import packing  # noqa: E402  (stdlib-only module; no engine import)
from rei import seqtypes  # noqa: E402  (stdlib-only module; no engine import)


def seq_types(cases, packrec):
    """LANG-STR (seqtypes-v0): the declared input / output types of a representable task, from the per-position value
    types every case agrees on (an all-empty list position is Seq[Int]). Returns (in_type, out_type) or raises."""
    def one(vals):
        t = None; s = seqtypes.Subst()
        for v in vals:
            u = seqtypes.type_of_value(v); t = u if t is None else t; s.unify(t, u)
        t = s.resolve(t)
        return _default_int(t)
    n = len(cases[0][0])
    args = [one([x[i] for x, _ in cases]) for i in range(n)]
    ti = args[0] if n == 1 else seqtypes.Tup(tuple(args), pack=True)
    return ti, one([y for _, y in cases])


def _default_int(t):
    if isinstance(t, seqtypes.Var): return seqtypes.Int
    if isinstance(t, seqtypes.Seq): return seqtypes.Seq(_default_int(t.elem))
    if isinstance(t, seqtypes.Tup): return seqtypes.Tup(tuple(_default_int(i) for i in t.items), t.pack)
    return t


def encoded_in_bounds(v, depth=0):
    """The kernel's bounds on an ENCODED value (a string is a list of code points, so at most 256 characters)."""
    if depth > 8: return False
    if type(v) in (int, float) and type(v) is not bool: return abs(v) <= BOUND
    if isinstance(v, list): return len(v) <= MAX_ITEMS and all(encoded_in_bounds(e, depth + 1) for e in v)
    return True
REASONS = ('no parseable tests', 'stdin/stdout text I/O', 'zero arguments', 'string data', 'float data', 'none/null data',
           'dict data', 'set data', 'tuple data', 'bool argument', 'list of bools', 'nested lists', 'mixed-type list',
           'value beyond kernel bounds', 'other type', 'multiple arguments (non-integer)')
TIERS = ('native', 'kernel-scalar', 'text', 'packed', 'packable', 'unsupported')   # 'packed' only with --packing (Phase 2)
# 'text' only with --strings (LANG-STR, docs/research/lang-str-design.md): one argument, with str / list[str] in the
# argument or the output; with --strings, packing uses scheme args-v2 (str and list[str] arguments admitted)
STR_TYPES = ('str', 'list[str]')
SALT = 'EXT3-dev-v1'


# ---- value typing ------------------------------------------------------------------------------------------------------
def vtype(v):
    if type(v) is bool: return 'bool'
    if type(v) is int: return 'int'
    if type(v) is float: return 'float'
    if isinstance(v, str): return 'str'
    if v is None: return 'none'
    if isinstance(v, dict): return 'dict'
    if isinstance(v, (set, frozenset)): return 'set'
    if isinstance(v, tuple): return 'tuple'
    if isinstance(v, list):
        ts = {vtype(e) for e in v}
        if not ts: return 'list[]'
        if ts == {'int'}: return 'list[int]'
        if all(t.startswith('list[') for t in ts): return 'list[list]'
        if len(ts) == 1: return f'list[{next(iter(ts))}]'
        return 'list[mixed]'
    return 'other'


# Development directive (Astra, 2026-12-20): capability phases. Each unsupported reason maps to the phase whose
# capability would remove it (signature-level evidence only; 3F state machines / graphs cannot be detected from types).
PHASES = ('3B', '3C', '3D', '3E', '3F', '3G')
PHASE_OF = {'bool argument': '3B', 'list of bools': '3B', 'multiple arguments (non-integer)': '3B',
            'string data': '3C', 'dict data': '3D', 'set data': '3D',
            'tuple data': '3E', 'nested lists': '3E',
            'mixed-type list': '3G', 'none/null data': '3G', 'stdin/stdout text I/O': '3G', 'zero arguments': '3G',
            'other type': '3G',
            'float data': 'floats (not a listed phase)', 'value beyond kernel bounds': 'kernel bounds (not a phase)',
            'no parseable tests': 'not scoreable'}


def phases_needed(tier, rs, sig):
    """Capabilities a task needs beyond what REI represents now: native and packed need nothing; kernel-scalar and
    packable need 3B (scalar / multi-argument); unsupported tasks need the phases of all their reasons, plus 3B when the
    signature has several arguments."""
    if tier in ('native', 'packed'):
        return set()
    if tier in ('kernel-scalar', 'packable'):
        return {'3B'}
    need = {PHASE_OF.get(r, '3G') for r in rs}
    if sig and len(sig.get('args', [])) > 1:
        need.add('3B')
    return need


def reasons_of(t, strings=False):
    """Reasons a single value type is outside REI's flat-integer world (empty = fine). With strings (LANG-STR), str and
    list[str] are inside."""
    if t in ('int', 'list[int]', 'list[]'): return set()
    if strings and t in STR_TYPES: return set()
    if t == 'bool': return {'bool argument'}
    r = set()
    for key, reason in (('str', 'string data'), ('float', 'float data'), ('none', 'none/null data'), ('dict', 'dict data'),
                        ('set', 'set data'), ('tuple', 'tuple data')):
        if key in t: r.add(reason)
    if t == 'list[list]': r.add('nested lists')
    if t == 'list[bool]': r.add('list of bools')
    if t == 'list[mixed]' and not r: r.add('mixed-type list')
    return r or {'other type'}


def within_bounds(v, depth=0):
    if depth > 8: return False
    if type(v) in (int, float) and type(v) is not bool: return abs(v) <= BOUND
    if isinstance(v, str): return len(v) <= 8192
    if isinstance(v, (list, tuple, set, dict)):
        if len(v) > MAX_ITEMS: return False
        return all(within_bounds(e, depth + 1) for e in (v.values() if isinstance(v, dict) else v))
    return True


def json_bytes(v):
    try: return len(json.dumps(v).encode())
    except (TypeError, ValueError): return MAX_BYTES + 1


def classify(cases, strings=False):
    """cases: list of (args tuple, output). Returns (tier, reasons, signature)."""
    if not cases: return 'unsupported', {'no parseable tests'}, None
    arity = {len(a) for a, _ in cases}
    if arity == {0}: return 'unsupported', {'zero arguments'}, None
    if len(arity) > 1: return 'unsupported', {'other type'}, None
    n = arity.pop()
    arg_t = [sorted({vtype(a[i]) for a, _ in cases}) for i in range(n)]
    out_t = sorted({vtype(o) for _, o in cases})
    sig = {'args': arg_t, 'out': out_t}
    norm = lambda ts: {('list[int]' if t == 'list[]' else t) for t in ts}  # noqa: E731
    bad = set()
    for ts in arg_t:
        for t in ts: bad |= reasons_of(t, strings)
    for t in out_t:
        bad |= reasons_of(t, strings) - {'bool argument'}       # a bool OUTPUT is fine
    if not all(within_bounds(a) and within_bounds(o) and json_bytes(list(a)) <= MAX_BYTES and json_bytes(o) <= MAX_BYTES
               for a, o in cases):
        bad.add('value beyond kernel bounds')
    outs_ok = norm(out_t) <= ({'list[int]', 'int', 'bool'} | (set(STR_TYPES) if strings else set()))
    if not bad and outs_ok:
        textual = strings and any(t in STR_TYPES for t in set(out_t) | set(arg_t[0] if n == 1 else []))
        if n == 1 and norm(arg_t[0]) == {'list[int]'} and not textual: return 'native', set(), sig
        if n == 1 and norm(arg_t[0]) == {'int'} and not textual: return 'kernel-scalar', set(), sig
        if n == 1 and textual: return 'text', set(), sig
        if n > 1: return 'packable', set(), sig
    if n > 1 and not bad: bad.add('multiple arguments (non-integer)')
    if not bad: bad.add('other type')
    return 'unsupported', bad, sig


def has_bool(v):
    return type(v) is bool or (isinstance(v, (list, tuple)) and any(has_bool(e) for e in v))


def primary(reasons):
    return next((r for r in REASONS if r in reasons), sorted(reasons)[0] if reasons else None)


# ---- loaders: each yields (task_id, cases, n_visible, meta) ------------------------------------------------------------
def _assigned_literals(code, names=('inputs', 'results')):
    """Top-level `inputs = [...]` / `results = [...]` literals of an EvalPlus test string, by ast.literal_eval only
    (the test code itself is never executed). A literal that is not a plain Python literal (e.g. float('inf'))
    gives None."""
    out = {}
    try: tree = ast.parse(code)
    except (SyntaxError, ValueError, MemoryError, RecursionError): return out
    body = list(tree.body)
    for node in tree.body:                 # HumanEval+ keeps them inside `def check(candidate):`
        if isinstance(node, ast.FunctionDef) and node.name == 'check': body += node.body
    for node in body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            nm = node.targets[0].id
            if nm in names and nm not in out:
                try: out[nm] = ast.literal_eval(node.value)
                except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError): out[nm] = None
    return out


def _parquet_rows(path):
    import pyarrow.parquet as pq          # run under `uv run --no-project --with pyarrow python -I` (laptop numpy ABI)
    files = sorted(Path(path).glob('*.parquet'))
    if not files: return None
    rows = []
    for f in files: rows += pq.read_table(f).to_pylist()
    return rows


def _evalplus(path, n_visible_of):
    """EvalPlus on Hugging Face: `test` holds `inputs` (base inputs first, then plus inputs) and `results` literals."""
    rows = _parquet_rows(path)
    if rows is None: return None
    out = []
    for r in rows:
        lit = _assigned_literals(r['test'])
        ins, res = lit.get('inputs'), lit.get('results')
        ok = isinstance(ins, list) and isinstance(res, list) and len(ins) == len(res)
        cases = [(tuple(a) if isinstance(a, (list, tuple)) else (a,), o) for a, o in zip(ins, res)] if ok else []
        out.append((str(r['task_id']), cases, n_visible_of(r, cases), {}))
    return out


def load_mbppplus(d):
    # visible = the original MBPP assertions (test_list count; EvalPlus lists the base inputs first), at most half
    return _evalplus(d / 'mbppplus', lambda r, c: max(1, min(len(list(r.get('test_list') or [])) or 3, len(c) // 2)))


def load_humanevalplus(d):
    return _evalplus(d / 'humanevalplus', lambda r, c: max(1, min(3, len(c) // 2)))


def load_lcb(d):
    f = d / 'lcb' / 'test6.jsonl'
    if not f.exists(): return None
    rows = []
    with open(f, encoding='utf-8') as fh:
        for line in fh:
            r = json.loads(line)
            pub = json.loads(r.get('public_test_cases') or '[]')
            meta = {'platform': r.get('platform'), 'contest_date': r.get('contest_date'), 'difficulty': r.get('difficulty')}
            if pub and all(c.get('testtype') == 'stdin' for c in pub):
                rows.append((str(r.get('question_id')), 'stdin', len(pub), meta)); continue
            cases = []
            try:
                for c in pub:
                    args = tuple(json.loads(x) for x in c['input'].split('\n') if x.strip())
                    cases.append((args, json.loads(c['output'])))
            except (ValueError, KeyError, TypeError):
                cases = []
            rows.append((str(r.get('question_id')), cases, len(cases), meta))
    return rows


def load_list_functions(d):
    root = d / 'list_functions'
    subs = sorted(p for p in root.glob('c[0-9][0-9][0-9]') if (p / 'task.json').exists()) if root.exists() else []
    if not subs: return None
    rows = []
    for p in subs:
        t = json.loads((p / 'task.json').read_text(encoding='utf-8'))
        cases = []
        for ex in t.get('examples', []):
            try:
                tgt = ex['target'] if isinstance(ex['target'], str) else ex['target'][0]
                cases.append(((json.loads(ex['input']),), json.loads(tgt)))
            except (ValueError, KeyError, TypeError, IndexError):
                cases = []; break
        rows.append((p.name, cases, min(8, max(1, len(cases) // 4)), {}))
    return rows


LOADERS = {'mbppplus': load_mbppplus, 'humanevalplus': load_humanevalplus, 'lcb_v6': load_lcb,
           'list_functions': load_list_functions}


def is_dev(bench, tid, frac):
    h = int(hashlib.sha256(f'{SALT}|{bench}|{tid}'.encode()).hexdigest()[:12], 16)
    return h / float(16 ** 12) < frac


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--dev-out', default=None)
    ap.add_argument('--dev-frac', type=float, default=0.2)
    ap.add_argument('--packing', action='store_true', help='Phase 2: reversible multi-argument packing (rei/packing.py, args-v1)')
    ap.add_argument('--strings', action='store_true', help='LANG-STR: text tier and packing scheme args-v2 (implies --packing)')
    a = ap.parse_args(argv)
    d = Path(a.data)
    if a.strings: a.packing = True
    scheme = 'args-v2' if a.strings else packing.SCHEME
    report = {'strings': bool(a.strings), 'packing': scheme if a.packing else None, 'phases': PHASES, 'phase_of': PHASE_OF, 'salt': SALT, 'dev_frac': a.dev_frac, 'tiers': TIERS, 'reason_order': REASONS, 'benchmarks': {},
              'dev_rows': {}}
    for bench, loader in LOADERS.items():
        rows = loader(d)
        if rows is None:
            report['benchmarks'][bench] = 'missing'; continue
        agg = {s: {'tasks': 0, 'tiers': dict.fromkeys(TIERS, 0), 'primary_reason': {}, 'any_reason': {}, 'by_platform': {},
                   'tiers_without_bool_arg_cases': dict.fromkeys(TIERS, 0), 'packed_kinds': {},
                   'phase_sets': {}, 'phase_single': dict.fromkeys(PHASES, 0), 'phase_cumulative': dict.fromkeys(PHASES, 0)}
               for s in ('all', 'dev', 'heldout')}
        devrows, converted = [], []
        for tid, cases, nvis, meta in rows:
            packrec = None
            if cases == 'stdin':
                tier, rs, sig = 'unsupported', {'stdin/stdout text I/O'}, None
            else:
                tier, rs, sig = classify(cases, a.strings)
                packrec = None; types = None
                if a.packing and tier == 'packable':
                    try:
                        packrec = packing.check_roundtrip([x for x, _ in cases], scheme); tier = 'packed'
                    except packing.NotPackable as e:
                        tier, rs = 'unsupported', {'value beyond kernel bounds'} if 'bound' in str(e) or 'KiB' in str(e) else {'other type'}
                if a.strings and tier in ('native', 'kernel-scalar', 'text', 'packed'):
                    # seqtypes-v0: strings are code-point lists, so the kernel's list bounds apply to the encoding
                    try:
                        ti, to = seq_types(cases, packrec)
                        enc = [(seqtypes.encode(list(x) if len(x) > 1 else x[0], ti), seqtypes.encode(y, to)) for x, y in cases]
                        if not all(encoded_in_bounds(ex) and encoded_in_bounds(ey) and json_bytes(ex) <= MAX_BYTES
                                   and json_bytes(ey) <= MAX_BYTES for ex, ey in enc):
                            raise ValueError('bound')
                        types = {'scheme': seqtypes.SCHEME, 'in': seqtypes.fmt_type(ti), 'out': seqtypes.fmt_type(to)}
                    except (ValueError, seqtypes.TypeErr):
                        tier, rs, packrec = 'unsupported', {'value beyond kernel bounds'}, None
            split = 'dev' if is_dev(bench, tid, a.dev_frac) else 'heldout'
            # sensitivity (declared, secondary): drop the test cases whose arguments contain a bool (EvalPlus's plus
            # inputs pass True/False where an int is declared); the tier of what remains
            tier_nb = tier
            if isinstance(cases, list) and any(has_bool(x) for x, _ in cases):
                rest = [c for c in cases if not has_bool(c[0])]
                tier_nb = classify(rest, a.strings)[0] if rest else 'unsupported'
            for s in ('all', split):
                g = agg[s]; g['tasks'] += 1; g['tiers'][tier] += 1; g['tiers_without_bool_arg_cases'][tier_nb] += 1
                need = phases_needed(tier, rs, sig)
                if need:
                    key = '+'.join(sorted(need)); g['phase_sets'][key] = g['phase_sets'].get(key, 0) + 1
                    if len(need) == 1 and next(iter(need)) in PHASES: g['phase_single'][next(iter(need))] += 1
                    for i, ph in enumerate(PHASES):
                        if need <= set(PHASES[:i + 1]): g['phase_cumulative'][ph] += 1
                if packrec:
                    kk = '(' + ', '.join(packrec['kinds']) + ')'; g['packed_kinds'][kk] = g['packed_kinds'].get(kk, 0) + 1
                if rs:
                    pr = primary(rs); g['primary_reason'][pr] = g['primary_reason'].get(pr, 0) + 1
                    for r in rs: g['any_reason'][r] = g['any_reason'].get(r, 0) + 1
                if meta.get('platform'):
                    pk = g['by_platform'].setdefault(meta['platform'], dict.fromkeys(TIERS, 0)); pk[tier] += 1
            if split == 'dev':
                devrows.append({'id': tid, 'tier': tier, 'tier_without_bool_arg_cases': tier_nb, 'reasons': sorted(rs),
                                'phases_needed': sorted(phases_needed(tier, rs, sig)), 'signature': sig, 'n_tests': len(cases) if
                                isinstance(cases, list) else None, **{k: v for k, v in meta.items() if k != 'difficulty'}})
                if tier in ('native', 'kernel-scalar', 'text', 'packed'):
                    conv = (lambda x: packing.pack(x, scheme)) if tier == 'packed' else (lambda x: x[0])
                    vis = [{'input': conv(x), 'output': y} for x, y in cases[:nvis]]
                    hid = [{'input': conv(x), 'output': y} for x, y in cases[nvis:]]
                    t = {'id': f'{bench}/{tid}', 'tier': tier, 'cases': vis, 'hidden': hid}
                    if packrec: t['packing'] = packrec
                    if types: t['types'] = types           # raw values; encode with rei.seqtypes at the boundary
                    converted.append(t)
        report['benchmarks'][bench] = agg
        report['dev_rows'][bench] = devrows
        if a.dev_out:
            out = Path(a.dev_out); out.mkdir(parents=True, exist_ok=True)
            with open(out / f'{bench}_dev_{"str" if a.strings else "p2" if a.packing else "p1"}.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
                for t in converted: fh.write(json.dumps(t) + '\n')
        print(bench, 'all', agg['all']['tasks'], agg['all']['tiers'], flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(report, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
