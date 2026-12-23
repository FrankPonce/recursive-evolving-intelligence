"""EXT-3-DISAGREE (diagnostic, development material only, 2026-12-20).

Why do REI (10 reference s) and Qwen3.5-2B (thinking on) solve different tasks of the 72 hidden-scored development
tasks? Uses only what the pilots recorded plus the visible/hidden cases of the development items. No fresh or
confirmatory material is read.

Per task it computes:
  structure    automatic features of the input/output relation over ALL cases (output kind, length relation,
               permutation / subsequence / prefix-suffix / elementwise-map / aggregate, value-range relation,
               position dependence), the same function for both systems
  REI          found or not, visible fit, hidden pass, which component, program size and operators, exhausted
               allowance (search reach), memory / library involvement
  Qwen         per-attempt finish reasons, truncation, final load error class, visible pass, hidden pass, attempts
Groups: REI-only, Qwen-only, both, neither. Writes counts and aggregate characteristics; per-task rows go to a JSON
file (development items; ids only plus derived features).

    python -I experiments/EXT-3/disagree.py --tasks D:/Repos/rei-build/ext3-data-converted/dev_native_all.jsonl \
        --qwen D:/Repos/rei-build/ext3-llm/out/ext3/llm_dev_on.json --out experiments/EXT-3/results/disagree.json
"""
import argparse
import collections
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def ops_of(p):
    out = []
    if isinstance(p, list) and p and isinstance(p[0], str):
        out.append(p[0])
        for c in p[1:]:
            out += ops_of(c)
    return out


def features(cases):
    """Structural features of input -> output over every case (integer lists in, integer list / integer out)."""
    xs = [c['input'] for c in cases]; ys = [c['output'] for c in cases]
    f = {}
    if all(isinstance(y, bool) for y in ys): f['out'] = 'bool'
    elif all(type(y) is int for y in ys): f['out'] = 'int'
    else: f['out'] = 'list'
    if f['out'] != 'list':
        f['relation'] = 'aggregate'
        f['out_in_input'] = all(y in x for x, y in zip(xs, ys)) if f['out'] == 'int' else None
        return f
    rel = []
    if all(len(y) == len(x) for x, y in zip(xs, ys)): rel.append('same_length')
    elif all(len(y) <= len(x) for x, y in zip(xs, ys)): rel.append('shorter_or_equal')
    elif all(len(y) >= len(x) for x, y in zip(xs, ys)): rel.append('longer_or_equal')
    else: rel.append('length_varies')
    f['length'] = rel[0]
    f['constant_length'] = len({len(y) for y in ys}) == 1
    f['permutation'] = all(sorted(x) == sorted(y) for x, y in zip(xs, ys))
    def subseq(a, b):
        it = iter(a); return all(v in it for v in b)
    f['subsequence'] = all(subseq(x, y) for x, y in zip(xs, ys))
    f['prefix_or_suffix'] = all(y == x[:len(y)] or (len(y) <= len(x) and y == x[len(x) - len(y):]) for x, y in zip(xs, ys))
    f['values_subset'] = all(set(y) <= set(x) for x, y in zip(xs, ys))
    m, ok = {}, f['length'] == 'same_length'
    for x, y in zip(xs, ys):
        if not ok: break
        for a, b in zip(x, y):
            if m.setdefault(a, b) != b: ok = False; break
    f['elementwise_map'] = ok
    # position dependence: same value maps to different outputs at different positions (same-length tasks)
    f['position_dependent'] = f['length'] == 'same_length' and not ok and not f['permutation']
    f['new_values'] = not f['values_subset']
    if f['permutation'] and not all(x == y for x, y in zip(xs, ys)): f['relation'] = 'reorder'
    elif f['elementwise_map']: f['relation'] = 'elementwise_map'
    elif f['prefix_or_suffix']: f['relation'] = 'slice'
    elif f['subsequence']: f['relation'] = 'filter_or_select'
    elif f['values_subset']: f['relation'] = 'rearrange_select'
    elif f['position_dependent']: f['relation'] = 'position_or_context_map'
    else: f['relation'] = 'construct'
    return f


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--tasks', required=True); ap.add_argument('--qwen', required=True)
    ap.add_argument('--rei', default=str(HERE / 'results' / 'pilot_rei_dev_10s.json'))
    ap.add_argument('--qwen-off', default=None); ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    tasks = {t['id']: t for t in (json.loads(l) for l in open(a.tasks, encoding='utf-8') if l.strip())}
    rei = {r['id']: r for r in json.load(open(a.rei))['rows']}
    qw = {r['id']: r for r in json.load(open(a.qwen))['rows']}
    qoff = {r['id']: r for r in json.load(open(a.qwen_off))['rows']} if a.qwen_off else {}
    rows = []
    for tid, t in tasks.items():
        if not t['hidden']:
            continue
        R, Q = rei[tid], qw[tid]
        r_ok, q_ok = bool(R.get('hidden_kernel')), bool(Q.get('hidden_pass'))
        grp = 'both' if r_ok and q_ok else 'REI-only' if r_ok else 'Qwen-only' if q_ok else 'neither'
        prog = json.loads(R['program']) if R.get('program') else None
        fin = [c.get('finish_reason') for c in Q['calls']]
        le = (Q.get('load_error') or '').split(':')[0] or None
        rows.append({
            'id': tid, 'source': tid.split('/')[0], 'group': grp, **features(t['cases'] + t['hidden']),
            'rei_found': R['found'], 'rei_visible_fit': R['found'], 'rei_hidden': r_ok, 'rei_via': R.get('via'),
            'rei_size': R.get('size'), 'rei_ops': sorted(set(ops_of(prog))) if prog else None,
            'rei_exhausted': bool(R.get('exhausted')), 'rei_overfit': R['found'] and not r_ok,
            'qwen_visible': bool(Q.get('visible_pass')), 'qwen_hidden': q_ok, 'qwen_attempts': Q.get('attempts'),
            'qwen_truncated_calls': sum(f == 'length' for f in fin), 'qwen_no_answer_calls': sum(not c.get('answer', True) for c in Q['calls']),
            'qwen_final_load_error': le, 'qwen_overfit': bool(Q.get('visible_pass')) and not q_ok,
            'qwen_completion_tokens': sum(c.get('completion_tokens') or 0 for c in Q['calls']),
            'qwen_off_hidden': bool(qoff[tid].get('hidden_pass')) if tid in qoff else None})
    groups = collections.defaultdict(list)
    for r in rows: groups[r['group']].append(r)

    def agg(rs):
        c = collections.Counter
        return {'n': len(rs), 'source': dict(c(r['source'] for r in rs)), 'out': dict(c(r['out'] for r in rs)),
                'relation': dict(c(r['relation'] for r in rs)),
                'rei_found': sum(r['rei_found'] for r in rs), 'rei_overfit': sum(r['rei_overfit'] for r in rs),
                'rei_exhausted': sum(r['rei_exhausted'] for r in rs), 'rei_via': dict(c(r['rei_via'] for r in rs if r['rei_via'])),
                'rei_size_median': sorted(r['rei_size'] for r in rs if r['rei_size'])[len([r for r in rs if r['rei_size']]) // 2] if any(r['rei_size'] for r in rs) else None,
                'rei_ops': dict(c(o for r in rs if r['rei_ops'] for o in r['rei_ops']).most_common(10)),
                'qwen_visible': sum(r['qwen_visible'] for r in rs), 'qwen_overfit': sum(r['qwen_overfit'] for r in rs),
                'qwen_tasks_with_truncation': sum(r['qwen_truncated_calls'] > 0 for r in rs),
                'qwen_tasks_with_no_answer': sum(r['qwen_no_answer_calls'] > 0 for r in rs),
                'qwen_final_load_error': dict(c(r['qwen_final_load_error'] for r in rs if r['qwen_final_load_error'])),
                'qwen_tokens_median': sorted(r['qwen_completion_tokens'] for r in rs)[len(rs) // 2] if rs else None,
                'qwen_off_solved': sum(bool(r['qwen_off_hidden']) for r in rs)}
    report = {'groups': {g: agg(rs) for g, rs in sorted(groups.items())}, 'rows': rows}
    Path(a.out).write_text(json.dumps(report, indent=1))
    for g, v in report['groups'].items():
        print(g, json.dumps(v))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
