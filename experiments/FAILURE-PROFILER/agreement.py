"""FAILURE-PROFILER outside check (PLAN.md, after the freeze): do the frozen cause-6 labels agree with ORACLE-2?

    python3 -I experiments/FAILURE-PROFILER/agreement.py LABELS.jsonl --solvable IDS.txt --unsolvable IDS.txt \
        [--json OUT.json]

LABELS.jsonl is profiler.py --labels output (task ids and labels only). IDS files: one task id per line, given by the main
session after the freeze: ORACLE-2's failed dev592 tasks that become hidden-valid with their own concepts (solvable: 300)
and those that do not (unsolvable: 109). The profiler never reads ORACLE-2.

Frozen reading (written before the lists were seen). The prediction is the REI VIEW's C6 label (visible material only),
so the check asks whether REI could tell by herself that she lacks a concept (the signal ASK-1 needs in order to ask):
  C6 'space ended' (every search ended before its allowance) predicts 'missing operator or abstraction' -> D solved;
  C6 'search ran out' predicts 'not a missing concept' -> D not solved.
Reported, REI view first (the frozen prediction; the developer view is identical for C6 and shown for completeness): the 2 x 3 table (C6 label x list), agreement on tasks with a known label and in both lists, Cohen's
kappa, the precision of 'space ended' for solvable against the base rate (solvable share among the compared tasks), and
the same table for the primary label (descriptive). The label counts as useful for finding missing abstractions only if
the precision of 'space ended' exceeds the base rate by at least 10 points and kappa >= 0.20; otherwise the report says it
does not separate the two. Counts only.
"""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profiler as P  # noqa: E402

C6 = P.CAUSES[5]
PRED = {'space ended': 'solvable', 'search ran out': 'unsolvable'}


def ids(path):
    return {l.strip() for l in open(path, encoding='utf-8') if l.strip()}


def kappa(tab):
    """Cohen's kappa for a 2 x 2 table {(pred, truth): n} over 'solvable' / 'unsolvable'."""
    ks = ('solvable', 'unsolvable')
    n = sum(tab.get((a, b), 0) for a in ks for b in ks)
    if not n:
        return None
    po = sum(tab.get((k, k), 0) for k in ks) / n
    pe = sum((sum(tab.get((k, b), 0) for b in ks) / n) * (sum(tab.get((a, k), 0) for a in ks) / n) for k in ks)
    return round((po - pe) / (1 - pe), 4) if pe < 1 else None


def compare(labels, solv, unsolv):
    rep = {'labels': len(labels), 'solvable_ids': len(solv), 'unsolvable_ids': len(unsolv),
           'in_both_lists': len(solv & unsolv), 'labelled_and_listed': sum(i in solv or i in unsolv for i in labels),
           'listed_not_failed_here': len((solv | unsolv) - set(labels)),
           'failed_here_not_listed': len(set(labels) - (solv | unsolv)), 'prediction_view': 'rei'}
    for view in ('rei', 'dev'):
        tab = collections.Counter(); prim = collections.Counter(); pair = collections.Counter()
        for i, lab in labels.items():
            truth = 'solvable' if i in solv else 'unsolvable' if i in unsolv else None
            if truth is None or (i in solv and i in unsolv):
                continue
            v = lab[view].get(C6) or 'unknown'
            tab[f'{v} | {truth}'] += 1
            prim[f"{lab[view].get('primary')} | {truth}"] += 1
            if v in PRED:
                pair[(PRED[v], truth)] += 1
        n = sum(pair.values())
        agree = pair[('solvable', 'solvable')] + pair[('unsolvable', 'unsolvable')]
        se = pair[('solvable', 'solvable')] + pair[('solvable', 'unsolvable')]
        base = (pair[('solvable', 'solvable')] + pair[('unsolvable', 'solvable')]) / n if n else None
        prec = pair[('solvable', 'solvable')] / se if se else None
        k = kappa(pair)
        useful = prec is not None and base is not None and k is not None and prec - base >= 0.10 and k >= 0.20
        rep[view] = {'c6_by_list': dict(tab), 'primary_by_list': dict(prim), 'compared': n,
                     'agreement': round(agree / n, 4) if n else None, 'kappa': k,
                     'space_ended_precision_for_solvable': None if prec is None else round(prec, 4),
                     'base_rate_solvable': None if base is None else round(base, 4),
                     'useful_for_missing_abstraction': useful}
    return rep


def main(argv):
    labels = {}
    for l in open(argv[0], encoding='utf-8'):
        if l.strip():
            r = json.loads(l); labels[r['id']] = r
    solv = ids(argv[argv.index('--solvable') + 1]); unsolv = ids(argv[argv.index('--unsolvable') + 1])
    rep = compare(labels, solv, unsolv)
    print(json.dumps(rep, indent=1, sort_keys=True))
    if '--json' in argv:
        Path(argv[argv.index('--json') + 1]).write_text(json.dumps(rep, indent=1, sort_keys=True), encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[1:])
