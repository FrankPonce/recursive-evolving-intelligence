"""PROP-0 clarifications (Astra): program measures, simplified sizes, paired and censored time-to-solution.

  python examples/prop0_clarify.py results/prop0-followup-2026-12-02 OUT.json
Measures (all on the returned program, root excluded from nothing):
  nodes       every node including the ['input'] leaves (= cosmos.size)
  operators   nodes minus input leaves = the enumerator's level for a base program
  depth       nesting depth of operator nodes
  simplified  operators after rewriting with the OB2 certified laws (unary chains, e.g. reverse(reverse(X)) -> X)
              to a fixed point; laws are bounded-certified, so the simplified program is re-executed on the visible and
              hidden cases and kept only if it agrees
Times: paired on tasks solved by BOTH arms; censored mean with unsolved = full budget (10 s).
"""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import size, dump, execute  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402

X = ['input']


def nodes(q): return 1 + sum(nodes(c) for c in q[1:] if isinstance(c, list))


def leaves(q): return 1 if q == X else sum(leaves(c) for c in q[1:] if isinstance(c, list))


def ops(q): return nodes(q) - leaves(q)


def depth(q): return 0 if q == X else 1 + max([depth(c) for c in q[1:] if isinstance(c, list)] or [0])


def load_rules():
    laws = json.loads((ROOT / 'results/ob2-factorial-2026-12-02/laws.json').read_text(encoding='utf-8'))['certified']
    rules = {}
    for l, r in laws:
        ch = []; t = l
        while t != X: ch.append(t[0]); t = t[1]
        rules[tuple(ch)] = r
    return rules


def subst(r, child):
    return child if r == X else [r[0]] + [subst(c, child) if isinstance(c, list) else c for c in r[1:]]


def simplify(q, rules, maxd=3):
    if not isinstance(q, list) or q == X: return q
    q = [q[0]] + [simplify(c, rules) if isinstance(c, list) else c for c in q[1:]]
    for d in range(maxd, 1, -1):
        ch = []; t = q; ok = True
        for _ in range(d):
            if not isinstance(t, list) or len(t) != 2 or not isinstance(t[1], list): ok = False; break
            ch.append(t[0]); t = t[1]
        if ok and tuple(ch) in rules: return simplify(subst(rules[tuple(ch)], t), rules)
    return q


def main(argv):
    d = Path(argv[1]); rows = [json.loads(l) for l in (d / 'rows.jsonl').read_text(encoding='utf-8').splitlines()]
    by = {}
    for r in rows: by.setdefault(r['task'], {})[r['arm']] = r
    rules = load_rules(); tasks = {}
    for sd in sorted({r['family'] for r in rows}):
        _, _, rel, unr = ca2_diag.generate(sd, 8, 40)
        for t in rel + unr: tasks[f's{sd}:{t["id"]}'] = t
    meas = []
    with installed(A3), higher_installed(HIGHER_OPS):
        for tid, v in by.items():
            for arm, r in v.items():
                if r.get('how') != 'backward' or not r.get('program'): continue
                q = r['program']; s = simplify(q, rules); t = tasks[tid]
                agree = ca2_diag.fits(s, t['cases']) and (ca2_diag.fits(s, t['hidden']) == r['valid'])
                if not agree: s = q
                meas.append({'task': tid, 'arm': arm, 'valid': r['valid'], 'nodes': nodes(q), 'operators': ops(q), 'depth': depth(q),
                             'simplified_nodes': nodes(s), 'simplified_operators': ops(s), 'simplified_depth': depth(s), 'forward_level_completed': r['levels_done'],
                             'beyond_forward_level_after_simplification': ops(s) > r['levels_done'], 'simplified': dump(s) if s != q else None})
    arms = sorted({a for v in by.values() for a in v if a != 'B'}); T = {}
    for a in arms:
        both = [v for v in by.values() if a in v and 'B' in v and v[a]['solved'] and v['B']['solved']]
        cens = lambda r: r['time_to_solution'] if r['solved'] else 10.0
        allp = [v for v in by.values() if a in v and 'B' in v]
        T[a] = {'paired_tasks_both_solved': len(both),
                'paired_mean_time_B': round(sum(v['B']['time_to_solution'] for v in both) / max(1, len(both)), 3),
                f'paired_mean_time_{a}': round(sum(v[a]['time_to_solution'] for v in both) / max(1, len(both)), 3),
                'censored_mean_B': round(sum(cens(v['B']) for v in allp) / len(allp), 3), f'censored_mean_{a}': round(sum(cens(v[a]) for v in allp) / len(allp), 3)}
    agg = {k: round(sum(m[k] for m in meas) / max(1, len(meas)), 2) for k in ('nodes', 'operators', 'depth', 'simplified_nodes', 'simplified_operators', 'simplified_depth', 'forward_level_completed')}
    agg['beyond_forward_after_simplification'] = sum(m['beyond_forward_level_after_simplification'] for m in meas); agg['n'] = len(meas)
    agg['simplified_operators_hist'] = {k: sum(m['simplified_operators'] == k for m in meas) for k in sorted({m['simplified_operators'] for m in meas})}
    out = {'backward_program_measures': agg, 'times': T, 'rows': meas}
    Path(argv[2]).write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps({'backward_program_measures': agg, 'times': T}, indent=1))


if __name__ == '__main__':
    main(sys.argv)
