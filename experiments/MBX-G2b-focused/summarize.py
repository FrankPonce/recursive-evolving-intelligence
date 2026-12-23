"""py -3.12 -I summarize.py results > results/summary.md"""
import json
import statistics as S
import sys
from pathlib import Path

ARMS = ('M0-RAW', 'M3-RAW', 'M3-ADV', 'M3-CTR', 'dense-CTR', 'kNN', 'LinUCB')
KINDS = ('add_irrelevant', 'remove_unrelated', 'near_duplicate', 'reorder', 'shrink', 'grow')


def ms(v, nd=3):
    v = [x for x in v if x is not None]
    if not v:
        return '-'
    return f'{S.mean(v):.{nd}f}' + (f' ± {S.stdev(v):.{nd}f}' if len(v) > 1 else '')


def table(head, rows):
    print('| ' + ' | '.join(head) + ' |')
    print('|' + '---|' * len(head))
    for r in rows:
        print('| ' + ' | '.join(str(x) for x in r) + ' |')
    print()


def main():
    d = Path(sys.argv[1])
    ch = json.loads((d / 'chosen.json').read_text(encoding='utf-8'))
    ev = [json.loads(l) for l in open(d / 'eval.jsonl', encoding='utf-8')]
    by = {}
    for r in ev:
        by.setdefault((r['arm'], r['scenario']), []).append(r)
    g = lambda arm, sc: by.get((arm, sc), [])  # noqa: E731
    print(f'# MBX-G2b focused comparison ({len(ev)} evaluation jobs; development, synthetic world v2)\n')
    print('mean ± sd over seeds (5 real-feedback, 3 per null). greedy/noprior = accuracy with/without the rank prior '
          '(hits on a best-probability memory); regret = P(success|best) - P(success|chosen); ACT: greedy 1/6, regret 0.51.\n')
    print('## 1. Tuning (4 configurations x 2 tuning seeds per arm; chosen = lowest greedy regret on the tuning set)\n')
    rows = [[t['arm'], json.dumps({k: v for k, v in t['cfg'].items() if k in ('alpha', 'eta', 'knn_k', 'linucb_alpha')}),
             t['regret'], t['work'], '**chosen**' if t['cfg'] == ch['chosen'][t['arm']] else ''] for t in ch['tuning']]
    table(['arm', 'config', 'tuning regret', 'work units', ''], rows)

    print('## 2. Real feedback, stationary (online)\n')
    rows = []
    for a in ARMS:
        rs = g(a, 'stationary')
        if not rs:
            continue
        c100 = [r['curve'].get('100', {}).get('noprior') for r in rs]
        rows.append([a, ms([r['final']['main']['greedy_acc'] for r in rs]), ms([r['final']['main']['regret'] for r in rs]),
                     ms([r['final']['main']['noprior_acc'] for r in rs]), ms([r['final']['main']['pairwise'] for r in rs]),
                     ms(c100), ms([r['final']['unseen']['greedy_acc'] for r in rs]),
                     ms([r['final']['unseen']['noprior_acc'] for r in rs]), ms([r['utility_updates'] for r in rs], 0),
                     ms([sum(r['decision_work'].values()) / 1000 for r in rs], 1), ms([r['ms_per_decision'] for r in rs], 0)])
    table(['arm', 'greedy', 'regret', 'noprior', 'pairwise', 'noprior @100 events', 'unseen greedy', 'unseen noprior',
           'utility updates', 'work k-units', 'ms / decision'], rows)

    print('## 3. Matched-delay real feedback (outcomes delivered after blocks of 50, unpermuted) vs online\n')
    rows = []
    for a in ARMS:
        on, de = g(a, 'stationary'), g(a, 'delayed')
        rows.append([a, ms([r['final']['main']['greedy_acc'] for r in on]), ms([r['final']['main']['greedy_acc'] for r in de]),
                     ms([r['final']['main']['noprior_acc'] for r in on]), ms([r['final']['main']['noprior_acc'] for r in de]),
                     ms([r['final']['main']['pairwise'] for r in de])])
    table(['arm', 'greedy online', 'greedy delayed', 'noprior online', 'noprior delayed', 'pairwise delayed'], rows)

    print('## 4. Rule changes (evaluated on the post-change rule; context split by regime)\n')
    rows = []
    for a in ARMS:
        rv, cx = g(a, 'reversal'), g(a, 'context')
        reg = lambda rs, k, m: ms([r['final']['main']['by_regime'].get(k, {}).get(m) for r in rs])  # noqa: E731
        rows.append([a, ms([r['final']['main']['greedy_acc'] for r in rv]), ms([r['final']['main']['noprior_acc'] for r in rv]),
                     ms([r['final']['main']['greedy_acc'] for r in cx]), reg(cx, '0', 'noprior'), reg(cx, '1', 'noprior')])
    table(['arm', 'reversal greedy', 'reversal noprior', 'context greedy', 'context noprior, regime 0', 'context noprior, regime 1 (rule differs)'], rows)

    print('## 5. Candidate-pool perturbations (48 stationary evaluation tasks; same trained learner)\n')
    for a in ARMS:
        rs = g(a, 'stationary')
        if not rs:
            continue
        print(f'**{a}**\n')
        rows = []
        for k in KINDS:
            rows.append([k, ms([r['perturb'][k]['eval']['regret'] for r in rs]), ms([r['perturb'][k]['eval']['regret_noprior'] for r in rs]),
                         ms([r['perturb'][k]['stability']['same_greedy'] for r in rs]),
                         ms([r['perturb'][k]['stability']['same_noprior'] for r in rs]),
                         ms([r['perturb'][k]['stability']['mean_abs_dq'] for r in rs]),
                         ms([r['perturb'][k]['stability']['code_overlap_same_memory'] for r in rs])])
        table(['perturbation', 'regret', 'regret noprior', 'same greedy choice', 'same learned-only choice', 'mean abs dq', 'code overlap, same memory'], rows)

    print('## 6. Action-independent feedback (visitation and reward-sign bias) vs real\n')
    rows = []
    for a in ARMS:
        for sc in ('stationary', 'const_pos', 'const_neg', 'random', 'permute'):
            rs = g(a, sc)
            if not rs:
                continue
            rows.append([a, 'REAL' if sc == 'stationary' else sc, ms([r['final']['main']['op_spread'] for r in rs]),
                         ms([r['final']['main']['pairwise'] for r in rs]), ms([r['final']['main']['noprior_acc'] for r in rs]),
                         ms([r['final']['main']['greedy_acc'] for r in rs])])
    table(['arm', 'feedback', 'operator win-rate spread (max - min)', 'pairwise', 'noprior', 'greedy'], rows)

    print('## 7. Greedy accuracy by task type, stationary (difficulty: P(success|useful) sort .90, dedupe .75, reverse .60, drop .45)\n')
    rows = []
    for a in ARMS:
        rs = g(a, 'stationary')
        rows.append([a] + [ms([r['final']['main']['by_kind'].get(k) for r in rs], 2) for k in ('sort', 'dedupe', 'reverse', 'drop')])
    table(['arm', 'sort', 'dedupe', 'reverse', 'drop'], rows)


if __name__ == '__main__':
    main()
