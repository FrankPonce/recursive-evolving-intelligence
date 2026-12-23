"""EXT-2 task metadata by static analysis of Kimi's modules (no execution): family and reference-implementation size.

  python examples/ext2_meta.py [--raw data/ext2-kimi/raw] [--out results/ext2-material/round2/meta.json]

For every task: the family (resolved from the module's constants) and the AST node count of its reference function,
including the module-level helper functions it calls (transitively), excluding samplers and edge cases. Complexity
tiers are tertiles of that count over the 120 evaluation tasks (PREREG_EXT2: computed and committed before any run).
"""
import argparse
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def nodes(n): return sum(1 for _ in ast.walk(n))


def module_info(path):
    tree = ast.parse(path.read_text(encoding='utf-8')); consts, funcs = {}, {}
    for st in tree.body:
        if isinstance(st, ast.Assign) and isinstance(st.value, ast.Constant) and isinstance(st.value.value, str):
            for t in st.targets:
                if isinstance(t, ast.Name): consts[t.id] = st.value.value
        if isinstance(st, ast.FunctionDef): funcs[st.name] = st
    return tree, consts, funcs


def size_with_helpers(expr, funcs):
    seen, total, todo = set(), 0, [expr]
    while todo:
        n = todo.pop(); total += nodes(n)
        for x in ast.walk(n):
            if isinstance(x, ast.Name) and x.id in funcs and x.id not in seen:
                seen.add(x.id); todo.append(funcs[x.id])
    return total, sorted(seen)


def tasks_in(path):
    tree, consts, funcs = module_info(path); out = {}
    val = lambda e: e.value if isinstance(e, ast.Constant) else consts.get(getattr(e, 'id', None))
    for n in ast.walk(tree):
        if isinstance(n, ast.Dict):
            keys = [k.value if isinstance(k, ast.Constant) else None for k in n.keys]
            if 'id' in keys and 'reference' in keys:
                d = dict(zip(keys, n.values)); tid = val(d['id']); fam = val(d.get('family'))
                if isinstance(tid, str): out[tid] = (fam, d['reference'])
        elif isinstance(n, ast.Call) and len(n.args) >= 4 and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
            tid = n.args[0].value
            if len(tid) <= 4 and tid[:1].isupper() and tid[1:].isdigit(): out[tid] = (val(n.args[1]), n.args[3])
    return {tid: dict(zip(('family', 'ref_nodes', 'helpers'), (fam, *size_with_helpers(ref, funcs)))) for tid, (fam, ref) in out.items()}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--raw', default=str(ROOT / 'data' / 'ext2-kimi' / 'raw'))
    ap.add_argument('--out', default=str(ROOT / 'results' / 'ext2-material' / 'round2' / 'meta.json')); a = ap.parse_args()
    meta = {}
    for p in sorted(Path(a.raw).glob('part*.py')): meta.update(tasks_in(p))
    ev = sorted(p.stem for p in (ROOT / 'data' / 'ext2' / 'evaluation').glob('*.json'))
    cal = sorted(p.stem for p in (ROOT / 'data' / 'ext2' / 'calibration').glob('*.json'))
    missing = [t for t in ev + cal if t not in meta]
    if missing: raise SystemExit(f'no metadata for {missing}')
    sizes = sorted(meta[t]['ref_nodes'] for t in ev); q1, q2 = sizes[len(sizes) // 3], sizes[2 * len(sizes) // 3]
    tier = lambda s: 'lower' if s < q1 else ('middle' if s < q2 else 'upper')
    out = {'source': 'static AST of data/ext2-kimi/raw/part1..4.py (round 2); nothing executed', 'tier_cuts_ref_nodes': [q1, q2],
           'tasks': {t: dict(meta[t], split='evaluation' if t in ev else 'calibration', tier=tier(meta[t]['ref_nodes'])) for t in ev + cal}}
    Path(a.out).write_text(json.dumps(out, indent=1))
    from collections import Counter
    print(json.dumps({'tasks': len(out['tasks']), 'cuts': [q1, q2], 'eval_tiers': Counter(out['tasks'][t]['tier'] for t in ev),
                      'eval_families': Counter(out['tasks'][t]['family'] for t in ev)}, indent=1))


if __name__ == '__main__':
    main()
