"""BARE-STEP scorer and frozen rule (PLAN.md). Reads bench_mode's rows and the staged tasks; prints and writes totals only.

    python -I experiments/BARE-STEP/score.py RUN_DIR TASKS.jsonl OUT.json [--smoke]
right   her program gives the task's outputs on every hidden case (bench_mode's hidden_kernel)
alone   right, and the whole program or one of its pieces, run by itself on the hidden INPUTS, gives the bare concept's outputs
A piece is a subprogram, as it is or with one inner subprogram cut out (replaced by the input or by a part of itself), library
calls also unfolded: in "add 1 to each of the reversed list", "add 1 to each" counts, although it was applied to a changed input.
"""
import json
import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError, AttributeError)


def parts(p, higher):
    """every subprogram that reads the task's input (an element function inside a higher-order operator does not)"""
    out, todo = [], [p]
    while todo:
        q = todo.pop(); out.append(q)
        todo += q[2:] if q[0] in higher else q[1:]
    return out


def swap(p, old, new, higher):
    """p with every occurrence of the subprogram `old` replaced by `new` (element functions are left alone)"""
    if p == old:
        return new
    k = 2 if p[0] in higher else 1
    return p[:k] + [swap(c, old, new, higher) for c in p[k:]]


def unfold(p, bodies, higher):
    """p with every library call replaced by the entry's body (element functions are left alone)"""
    k = 2 if p[0] in higher else 1
    q = p[:k] + [unfold(c, bodies, higher) for c in p[k:]]
    return swap(unfold(bodies[q[0]], bodies, higher), ['input'], q[1], higher) if q[0] in bodies else q


def pieces(p, higher):
    """distinct pieces: every subprogram, whole, or with one inner subprogram cut down to a part of itself (or the input)"""
    seen = {}
    for q in parts(p, higher):
        seen.setdefault(json.dumps(q), q)
        for i in parts(q, higher)[1:]:
            for new in parts(i, higher)[1:] + [['input']]:
                r = swap(q, i, new, higher); seen.setdefault(json.dumps(r), r)
    return list(seen.values())


def judge(jobs):
    """jobs: [(program, hidden cases, alone)] -> [{'whole', 'alone', 'size', 'part_size'}]"""
    from rei import const1, teach
    from rei.solver import Rei, ab_ctx, language
    from exnihilo import cosmos
    from exnihilo.cosmos import dump, execute
    rei = Rei(); have = {dump(b) for b in rei.library}
    rei.library = list(rei.library) + [e['body'] for e in teach.default_store()['entries'] if dump(e['body']) not in have]
    nodes = lambda q: 1 + sum(nodes(c) for c in q[1:]); res = []

    def gives(q, xs, want):
        try:
            return all(dump(execute(q, list(x), {})) == w for x, w in zip(xs, want))
        except ERR:
            return False
    with language(), ab_ctx(), rei._named():
        H = set(cosmos.HIGHER); bodies = rei.names()
        for p, hidden, alone in jobs:
            xs = [c['input'] for c in hidden]; want = [dump(y) for y in alone]
            with const1.literals_installed(const1.literals_in(p)):
                ok = [nodes(q) for q in pieces(p, H) + pieces(unfold(p, bodies, H), H) if gives(q, xs, want)]
                res.append({'whole': gives(p, xs, [dump(c['output']) for c in hidden]), 'alone': bool(ok), 'size': nodes(p),
                            'part_size': min(ok, default=None)})
    return res


def verdict(share, complete=True, disagree=0.0):
    """share: concept -> {'B','S','A','SI','SN'} shares (bare alone; wrapped right; wrapped alone; wrapped right by class)"""
    n = {k: sum(2 * c[k] >= 1 for c in share.values()) for k in ('B', 'S', 'A', 'SI', 'SN')}
    d = {'bare_minus_wrapped': n['B'] - n['A'], 'not_solved': n['B'] - n['S'], 'solved_without_the_part': n['S'] - n['A'],
         'length': n['B'] - n['SI'], 'hiding': n['SI'] - n['SN']}
    if not complete or len(share) < 20 or n['B'] < 8 or disagree > 0.02:
        v = 'INVALID'
    elif d['bare_minus_wrapped'] < 6:
        v = 'FINDING'
    elif d['solved_without_the_part'] > d['not_solved']:
        v = 'SEPARATE THE PART'
    elif d['hiding'] > d['length']:
        v = 'UNDO THE STEP'
    else:
        v = 'LENGTH'
    return v, n, d


def cut_concepts(tasks):
    """concepts whose task list is incomplete: an arm is empty, or the 3 input sets do not all have the same tasks"""
    by = {}
    for t in tasks:
        by.setdefault(t['concept'], {}).setdefault(t['set'], []).append((t['arm'], t['step']))
    return sorted(c for c, sets in by.items()
                  if len(sets) != 3 or len({tuple(sorted(x)) for x in sets.values()}) != 1 or {a for x in sets.values() for a, _ in x} != {'B', 'I', 'N'})


def summary(tasks, rows, judged, smoke=False):
    mean = lambda xs: sum(xs) / len(xs) if xs else 0.0
    share, per, dis, sizes = {}, {}, [], []
    for t in tasks:
        r = rows.get(t['id']) or {}; j = judged.get(t['id']) or {}
        t['right'] = bool(r.get('hidden_kernel')); t['ok'] = t['right'] and bool(j.get('alone'))
        if j:
            dis.append(j['whole'] != t['right'])
        c = per.setdefault((t['arm'], t['group']), {'tasks': 0, 'right': 0, 'wrong': 0, 'alone': 0, 'no_answer': 0})
        c['tasks'] += 1; c['right'] += t['right']; c['alone'] += t['ok']
        c['wrong'] += bool(r.get('found')) and not t['right']; c['no_answer'] += not r.get('found')
    for c in sorted({t['concept'] for t in tasks}):
        T = [t for t in tasks if t['concept'] == c]; W = [t for t in T if t['arm'] != 'B']; pick = lambda a: [t['right'] for t in T if t['arm'] == a]
        share[c] = {'B': mean([t['ok'] for t in T if t['arm'] == 'B']), 'S': mean([t['right'] for t in W]), 'A': mean([t['ok'] for t in W]),
                    'SI': mean(pick('I')), 'SN': mean(pick('N'))}
        b = [judged[t['id']]['size'] for t in T if t['arm'] == 'B' and t['ok']]; w = [judged[t['id']]['size'] for t in W if t['right']]
        if b and W:
            sizes.append((median(b), len(w) / len(W), median(w) if w else None))
    missing = sum(t['id'] not in rows for t in tasks); errors = sum('error' in r for r in rows.values())
    cut = len(cut_concepts(tasks))
    v, n, d = verdict(share, missing == 0 and errors == 0 and cut == 0, mean(dis))
    small = median([s for s, _, _ in sizes]) if sizes else None
    return {'verdict': 'SMOKE ONLY' if smoke else v, 'concepts': len(share), 'acquired_or_solved_on_half_or_more': n, 'differences': d,
            'sum_of_shares': {k: round(sum(c[k] for c in share.values()), 2) for k in ('B', 'S', 'A', 'SI', 'SN')},
            'paired_bare_above_equal_below_wrapped_alone': [sum(c['B'] > c['A'] for c in share.values()), sum(c['B'] == c['A'] for c in share.values()),
                                                            sum(c['B'] < c['A'] for c in share.values())],
            'per_arm_and_group': {'/'.join(k): x for k, x in sorted(per.items())},
            'by_bare_size': None if small is None else {
                'median_nodes': small,
                'wrapped_share_right_at_or_below': round(mean([w for s, w, _ in sizes if s <= small]), 3),
                'wrapped_share_right_above': round(mean([w for s, w, _ in sizes if s > small]), 3),
                'median_extra_nodes_when_wrapped': median([w - s for s, _, w in sizes if w is not None] or [0])},
            'integrity': {'missing_rows': missing, 'concepts_with_cut_task_lists': cut, 'row_errors': errors, 'programs_rechecked': len(dis), 'recheck_disagrees': sum(dis)}}


def main():
    run, tasks_f, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3]; smoke = '--smoke' in sys.argv
    tasks = [json.loads(l) for l in open(tasks_f, encoding='utf-8')]
    rows = {r['id']: r for f in sorted(run.glob('rows-w*.jsonl')) for r in map(json.loads, open(f, encoding='utf-8'))}
    if smoke:
        tasks = [t for t in tasks if t['id'] in rows]
    todo = [t for t in tasks if (rows.get(t['id']) or {}).get('program')]
    judged = dict(zip([t['id'] for t in todo], judge([(json.loads(rows[t['id']]['program']), t['hidden'], t['alone']) for t in todo])))
    s = summary(tasks, rows, judged, smoke)
    Path(out).write_bytes((json.dumps(s, indent=1) + '\n').encode()); print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
