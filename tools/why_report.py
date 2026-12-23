"""WHY-MISSED report: one table of causes with counts, before and after a change (experiments/WHY-MISSED/PLAN.md).

    python3 tools/why_report.py BEFORE [AFTER] [--expected N] [--json OUT.json]     run folders holding why-w*.jsonl

Counts only, by family at most (the two characters before the session letter of a task id). Never a program, name or value.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

LABEL = {'a': 'form: outside what her search builds', 'b': 'level or budget not reached', 'c': 'built, but dropped',
         'd': 'in her library, not offered', 'e': 'parts there, never combined', 'f': 'a wrong program was returned',
         '?': 'cannot tell'}
CANNOT_TELL_LIMIT = 0.40      # PLAN.md: above this share of failures the tool is not informative on the material
TOOL_ERROR_LIMIT = 0.02


def load(run_dir):
    out = {}
    for f in sorted(Path(run_dir).glob('why-w*.jsonl')):
        for l in f.read_text(encoding='utf-8').splitlines():
            if l.strip():
                r = json.loads(l); k = (r.get('arm'), r['id'])
                if k in out: raise ValueError(f'{run_dir}: a task has two records (two runs in one folder?)')
                out[k] = r
    return out


def family(tid):
    s = tid.split(':', 1)[0]
    return s[:-1] if s[-1:] in 'AB' and len(s) > 1 else s


def count(rows):
    fail = [r for r in rows.values() if not r['solved']]; n = len(fail)
    cause = collections.Counter(r['cause'] for r in fail)
    reasons = collections.Counter((r['cause'], r['reason']) for r in fail)
    fam = collections.defaultdict(collections.Counter)
    for r in fail: fam[family(r['id'])][r['cause']] += 1
    where = collections.Counter(); cells = collections.Counter()
    for r in rows.values():
        if not r['solved'] and r.get('first') is not None:
            s = r['steps'][r['first']]
            where['last step' if r['first'] == r['n_steps'] - 1 else 'earlier step'] += 1; where[f"kind {s['kind']}"] += 1
        for s in r.get('steps') or []:
            if s['kind'] == 'concept':
                side = 'solved' if r['solved'] else 'failed'
                cells[side, 'all'] += 1
                for k in ('produced', 'owned', 'offered'): cells[side, k] += bool(s.get(k))
    err = sum(r.get('reason') == 'tool error' for r in fail); obs = sum(bool(r.get('observer_errors')) for r in rows.values())
    return {'tasks': len(rows), 'failures': n, 'causes': {k: cause.get(k, 0) for k in LABEL},
            'reasons': {f'{c}: {t}': v for (c, t), v in sorted(reasons.items())},
            'inner_of_f': dict(collections.Counter(str(r.get('inner') or 'cannot tell') for r in fail if r['cause'] == 'f')),
            'first_missed': dict(where), 'by_family': {k: dict(v) for k, v in sorted(fam.items())},
            'concept_steps': {s: {k: cells[s, k] for k in ('all', 'produced', 'owned', 'offered')} for s in ('solved', 'failed')},
            'chain': chain(rows), 'tool_errors': err, 'observer_errors': obs, 'cannot_tell_share': round(cause['?'] / n, 4) if n else None,
            'valid': (err + obs) <= TOOL_ERROR_LIMIT * max(1, n), 'informative': not n or cause['?'] <= CANNOT_TELL_LIMIT * n}


CHAIN = ('never solved alone', 'solved alone, wrongly', 'right, not kept as an entry', 'an entry, not offered', 'offered, not used',
         'every part used, still failed')


def broke(s):
    """how far one needed concept got, as an index into CHAIN. Owned counts as acquired however it was acquired"""
    if not s['owned']: return 2 if s['right_before'] else 1 if s['wrong_before'] else 0
    return 3 if not s['offered'] else 5 if s.get('called') else 4


def chain(rows, levels=(2, 3)):
    """learning runs only: where each failed level-2/3 task's needed concepts got to; a task counts under its earliest break"""
    task, concept, why, n, full, hidden = collections.Counter(), collections.Counter(), collections.Counter(), 0, 0, 0
    for r in rows.values():
        if r['solved'] or r.get('level') not in levels: continue
        cs = {}
        for s in r.get('steps') or []:
            if s['kind'] == 'concept' and 'right_before' in s:
                i = broke(s)
                if s['cid'] not in cs or i < cs[s['cid']][0]: cs[s['cid']] = (i, s)
        if not cs: continue
        n += 1; full += all(s['right_before'] for _, s in cs.values()); task[CHAIN[min(i for i, _ in cs.values())]] += 1
        for i, s in cs.values():
            concept[CHAIN[i]] += 1; hidden += s['right_before'] and not s['produced']
            if i == 3: why[s.get('not_offered') or 'not recorded'] += 1
    one = [r for r in rows.values() if r.get('single_concept')]
    kept = collections.Counter(str(r.get('stored')) for r in rows.values() if r['solved'] and r.get('single_concept'))
    return {'failed_tasks': n, 'all_concepts_right_before': full, 'tasks_by_earliest_break': {k: task[k] for k in CHAIN},
            'concepts': {k: concept[k] for k in CHAIN}, 'not_offered_because': dict(why), 'right_before_but_not_produced_now': hidden,
            'single_concept_tasks': {'all': len(one), 'right': sum(r['solved'] for r in one), 'right_kept': dict(kept)}} if one else None


def moves(b, a):
    """how each task's cause changed ('solved' for a solved task), for tasks in both runs"""
    st = lambda r: 'solved' if r['solved'] else r['cause']  # noqa: E731
    ids_b = {k[1]: r for k, r in b.items()}; ids_a = {k[1]: r for k, r in a.items()}
    if set(ids_b) != set(ids_a): sys.exit('refused: the runs cover different tasks')
    return {f'{x} -> {y}': n for (x, y), n in sorted(collections.Counter((st(ids_b[t]), st(ids_a[t])) for t in ids_b).items()) if x != y}


def lines(reps):
    L = ['WHY MISSED  first step of the known solution she did not produce, by cause (failures)']
    L.append(f"{'cause':40s}" + ''.join(f'{n:>9s}' for n, _ in reps))
    for k, t in LABEL.items():
        L.append(f"{(k + '  ' + t):40s}" + ''.join(f"{r['causes'][k]:>9d}" for _, r in reps))
    L.append(f"{'failures':40s}" + ''.join(f"{r['failures']:>9d}" for _, r in reps))
    for n, r in reps:
        L.append(f'-- {n}: reasons'); L += [f'   {v:>5d}  {k}' for k, v in r['reasons'].items()]
        L.append(f"   first missed: {r['first_missed']}   concept steps (all / produced / owned / offered): "
                 + '; '.join(f"{s} {'/'.join(str(c[k]) for k in ('all', 'produced', 'owned', 'offered'))}" for s, c in r['concept_steps'].items()))
        L.append(f"   tool errors {r['tool_errors']}, observer errors {r['observer_errors']}, valid {r['valid']}; cannot tell "
                 f"{r['cannot_tell_share']} of failures, informative {r['informative']}")
    for n, r in reps:
        c = r['chain']
        if not c: continue
        s = c['single_concept_tasks']; L.append(f"-- {n}: FIVE STEPS (learning run; failed level 2 and 3 tasks: {c['failed_tasks']}, "
                                                f"with every needed concept right before: {c['all_concepts_right_before']})")
        L.append(f"{'   needed concept got as far as':40s}{'tasks':>9s}{'concepts':>9s}")
        L += [f"{'   ' + k:40s}{c['tasks_by_earliest_break'][k]:>9d}{c['concepts'][k]:>9d}" for k in CHAIN]
        L.append(f"   not offered because: {c['not_offered_because']}; right before but not produced now: {c['right_before_but_not_produced_now']} concepts; single-concept tasks right {s['right']} of {s['all']}, kept: {s['right_kept']}")
    return L


def main(argv):
    ap = argparse.ArgumentParser(); ap.add_argument('before'); ap.add_argument('after', nargs='?')
    ap.add_argument('--expected', type=int); ap.add_argument('--json'); a = ap.parse_args(argv)
    b = load(a.before); reps = [('before' if a.after else 'run', count(b))]; out = {'before': reps[0][1]}
    if a.after:
        c = load(a.after); out['moves'] = moves(b, c); out['after'] = count(c); reps.append(('after', out['after']))
    if a.expected is not None and any(r['tasks'] != a.expected for _, r in reps): sys.exit('refused: tasks are missing from a run')
    print('\n'.join(lines(reps)))
    if a.after: print('moves:', out['moves'])
    if a.json: Path(a.json).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    return out


if __name__ == '__main__':
    main(sys.argv[1:])
