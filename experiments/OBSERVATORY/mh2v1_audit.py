"""MH2V.1 audit: is MH2's group support lost when one representative per group is handed to verifier.select()?

    python -I experiments/OBSERVATORY/mh2v1_audit.py TRACE.jsonl [...]
Reads NEURAL_INFERENCE events (DETAILED / DEEP traces). For every hypothesis it compares MH2's support before the
handoff (agreement_before: distinct sources and member programs of its behavior group) with the agreement features the
verifier recomputed after it (agreement_after: agree = distinct routes in its verifier-side group / 4, group_share,
in_largest_group, n_groups_frac). Counts only.
"""
import collections
import json
import sys


def main():
    c = collections.Counter(); eps = 0; rank_relevant = 0
    for p in sys.argv[1:]:
        for l in open(p, encoding='utf-8'):
            e = json.loads(l)
            if e['kind'] != 'NEURAL_INFERENCE':
                continue
            hs = [h for h in e['outputs']['hypotheses'] if 'agreement_before' in h]
            if not hs:
                continue
            eps += 1
            sup = []
            for h in hs:
                before = h['agreement_before']['mh2_sources']; after = round(h['agreement_after']['agree'] * 4)
                c['hypotheses'] += 1
                c['support_lost'] += before > after
                c['multi_source_before'] += before > 1
                c['multi_source_after'] += after > 1
                c['group_share_after_eq_1_over_n'] += abs(h['agreement_after']['group_share'] - 1 / max(1, round(h['agreement_after']['n_hyps'] * 8))) < 1e-6
                sup.append((before, after))
            if len({b for b, _ in sup}) > 1 and len({a for _, a in sup}) == 1:
                rank_relevant += 1                     # MH2 support differed between hypotheses, the verifier saw none
    print(json.dumps({'episodes': eps, **c, 'episodes_support_differed_but_verifier_saw_equal': rank_relevant}, indent=1))


if __name__ == '__main__':
    main()
