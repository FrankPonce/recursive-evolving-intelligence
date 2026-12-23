"""Summarize MBX-G2 diagnostics: py -3.12 -I summarize.py results/jobs.jsonl > results/summary.md"""
import json
import statistics as S
import sys
from collections import defaultdict


def load(path):
    return [json.loads(l) for l in open(path, encoding='utf-8')]


def key(cfg, world=None):
    c = {k: (tuple(v) if isinstance(v, list) else v) for k, v in cfg.items()}
    w = {k: (tuple(v) if isinstance(v, list) else v) for k, v in (world or {}).items()}
    return tuple(sorted(c.items())) + (('world', tuple(sorted(w.items()))),)


def ms(vals, nd=3):
    vals = [v for v in vals if v is not None]
    if not vals:
        return '-'
    if len(vals) == 1:
        return f'{vals[0]:.{nd}f}'
    return f'{S.mean(vals):.{nd}f} ± {S.stdev(vals):.{nd}f}'


def frac(t):
    return t[0] / t[1]


def group(rs, g):
    out = defaultdict(list)
    for r in rs:
        if r['group'] == g:
            out[key(r['cfg'], r['world'])].append(r)
    return out


def fin(r, ev='main'):
    return r['final'][ev]


def last(r):
    return r['curve']['n%d' % r['n']]


def first(r):
    return r['curve']['n%d' % (r['n'] // 3)]


def table(head, rows):
    print('| ' + ' | '.join(head) + ' |')
    print('|' + '---|' * len(head))
    for row in rows:
        print('| ' + ' | '.join(str(x) for x in row) + ' |')
    print()


def main():
    rs = load(sys.argv[1])
    print(f'# MBX-G2 diagnostics summary ({len(rs)} jobs; development, synthetic world v2)\n')
    print('Values: mean ± sd over seeds. greedy = exam accuracy with the rank prior; noprior = accuracy of ranking by the '
          'learned q_util alone; pairwise = useful memory vs each other candidate (ties 1/2); regret = P(success|best) '
          '- P(success|chosen). ACT picks the useful memory with probability 1/6 (balanced positions).\n')

    A = group(rs, 'A')
    E = group(rs, 'E')
    print('## 1. Encoders at the defaults (eta 0.05, alpha 0.5; groups A and E real runs pooled)\n')
    rows = []
    for enc in ('M0', 'M1', 'M2', 'M3'):
        runs = A.get(key({'encoder': enc, 'eta': [1, 20], 'alpha': [1, 2]}), []) + E.get(key({'encoder': enc}), [])
        if not runs:
            continue
        rows.append([enc, len(runs), ms([r['overlap']['within_task'] for r in runs]),
                     ms([r['overlap']['across_same_op'] for r in runs]), ms([r['overlap']['across_diff_op'] for r in runs]),
                     ms([first(r)['margin'] for r in runs]), ms([last(r)['margin'] for r in runs]),
                     ms([1000 * (last(r)['margin'] - first(r)['margin']) / max(1, last(r)['updates'] - first(r)['updates']) for r in runs]),
                     ms([fin(r)['greedy_acc'] for r in runs]), ms([fin(r)['noprior_acc'] for r in runs]),
                     ms([fin(r)['pairwise'] for r in runs]), ms([fin(r)['regret_noprior'] for r in runs]),
                     ms([fin(r, 'unseen')['noprior_acc'] for r in runs if 'unseen' in r['final']]),
                     ms([sum(r['decision_work'].values()) / 1000 for r in runs], 1),
                     ms([1000 * fin(r, 'unseen')['eval_s_per_decision'] for r in runs if 'unseen' in r['final']], 0),
                     ms([r['state_bytes'] / 1e3 for r in runs], 0)])
    table(['enc', 'runs', 'overlap within task', 'across, same op', 'across, diff op', 'margin n100', 'margin n300',
           'margin gain / 1000 updates', 'greedy', 'noprior', 'pairwise', 'regret noprior', 'unseen noprior',
           'work k-units / decision', 'ms / decision', 'state KB'], rows)

    print('## 2. Learning rate x prior weight (group A; greedy accuracy / no-prior accuracy / greedy regret)\n')
    etas = [[1, 100], [1, 20], [1, 10], [1, 5]]
    alphas = [[0, 1], [1, 2], [1, 1], [2, 1], [4, 1]]
    for enc in ('M0', 'M1', 'M2', 'M3'):
        print(f'**{enc}**\n')
        rows = []
        for eta in etas:
            row = [f'eta {frac(eta):g}']
            for al in alphas:
                runs = A.get(key({'encoder': enc, 'eta': eta, 'alpha': al}), [])
                row.append(f"{ms([fin(r)['greedy_acc'] for r in runs], 2)} / {ms([fin(r)['noprior_acc'] for r in runs], 2)} / "
                           f"{ms([fin(r)['regret'] for r in runs], 2)}" if runs else '-')
            rows.append(row)
        table([''] + [f'alpha {frac(a):g}' for a in alphas], rows)

    print('## 3. Support and prior modes (group B; eta 0.05, alpha 0.5)\n')
    B = group(rs, 'B')
    rows = []
    for k, runs in sorted(B.items()):
        c = dict(k[:-1])
        rows.append([c['encoder'], c['support_mode'], c['prior_mode'], ms([fin(r)['greedy_acc'] for r in runs]),
                     ms([fin(r)['noprior_acc'] for r in runs]), ms([fin(r)['regret'] for r in runs])])
    table(['enc', 'support', 'prior', 'greedy', 'noprior', 'regret'], rows)

    print('## 4. Baselines at defaults (group C) against MBX M0 and M2 (group A defaults)\n')
    C = group(rs, 'C')
    rows = []
    for k, runs in sorted(C.items()):
        c = dict(k[:-1])
        name = c['scorer'] + (' adv' if c.get('target') == 'adv' else '')
        rows.append([name, ms([fin(r)['greedy_acc'] for r in runs]), ms([fin(r)['noprior_acc'] for r in runs]),
                     ms([fin(r)['pairwise'] for r in runs]), ms([fin(r)['regret'] for r in runs]),
                     ms([fin(r, 'unseen')['greedy_acc'] for r in runs]), runs[0]['decision_path'],
                     ms([sum(r['decision_work'].values()) / 1000 for r in runs], 1),
                     ms([1000 * fin(r, 'unseen')['eval_s_per_decision'] for r in runs], 0)])
    for enc in ('M0', 'M2'):
        runs = A.get(key({'encoder': enc, 'eta': [1, 20], 'alpha': [1, 2]}), [])
        rows.append([f'mbx {enc}', ms([fin(r)['greedy_acc'] for r in runs]), ms([fin(r)['noprior_acc'] for r in runs]),
                     ms([fin(r)['pairwise'] for r in runs]), ms([fin(r)['regret'] for r in runs]),
                     ms([fin(r, 'unseen')['greedy_acc'] for r in runs]), runs[0]['decision_path'] if runs else '-',
                     ms([sum(r['decision_work'].values()) / 1000 for r in runs], 1),
                     ms([1000 * fin(r, 'unseen')['eval_s_per_decision'] for r in runs], 0)])
    table(['scorer', 'greedy', 'noprior', 'pairwise', 'regret', 'unseen greedy', 'path', 'work k-units', 'ms / decision'], rows)

    print('## 5. RAW vs ADV (group D; eta 0.1, alpha 1)\n')
    D = group(rs, 'D')
    rows = []
    for k, runs in sorted(D.items()):
        c = dict(k[:-1])
        bk = defaultdict(list)
        for r in runs:
            for kind, v in fin(r)['by_kind'].items():
                bk[kind].append(v)
        rows.append([c['encoder'], c['target'], ms([fin(r)['greedy_acc'] for r in runs]), ms([fin(r)['noprior_acc'] for r in runs]),
                     ms([fin(r)['regret'] for r in runs]), ms([fin(r)['regret_noprior'] for r in runs]),
                     ', '.join(f'{kk} {ms(v, 2)}' for kk, v in sorted(bk.items()))])
    table(['enc', 'target', 'greedy', 'noprior', 'regret', 'regret noprior', 'greedy accuracy by type'], rows)

    print('## 6. Nulls vs real (group E; 5 seeds each; eta 0.05, alpha 0.5)\n')
    rows = []
    for enc in ('M0', 'M1', 'M2', 'M3'):
        real = E.get(key({'encoder': enc}), [])
        for null in (None, 'random', 'zero_mean', 'permute'):
            runs = real if null is None else E.get(key({'encoder': enc}, {'null': null}), [])
            if not runs:
                continue
            pw = [fin(r)['pairwise'] for r in runs]
            npa = [fin(r)['noprior_acc'] for r in runs]
            rows.append([enc, null or 'REAL', ms(pw), f'[{min(pw):.3f}, {max(pw):.3f}]', ms(npa),
                         f'[{min(npa):.3f}, {max(npa):.3f}]', ms([fin(r)['greedy_acc'] for r in runs]),
                         ms([fin(r)['tie_rate'] for r in runs]), ms([fin(r)['margin'] for r in runs])])
    table(['enc', 'feedback', 'pairwise', 'pairwise range', 'noprior acc', 'noprior range', 'greedy', 'tie rate', 'margin'], rows)

    print('## 7. Rule changes (group F; eval on the post-change rule)\n')
    F = group(rs, 'F')
    rows = []
    for k, runs in sorted(F.items()):
        c = dict(k[:-1])
        w = dict(k[-1][1])
        ev = 'reversed' if w.get('rule') == 'reversal' else 'context'
        name = c.get('scorer', 'mbx') + (' ' + c['encoder'] if 'encoder' in c else '')
        rows.append([name, w.get('rule'), ms([fin(r, ev)['greedy_acc'] for r in runs]), ms([fin(r, ev)['noprior_acc'] for r in runs]),
                     ms([fin(r, ev)['pairwise'] for r in runs]), ms([fin(r, ev)['regret'] for r in runs])])
    table(['arm', 'rule', 'greedy', 'noprior', 'pairwise', 'regret'], rows)

    print('## 8. Noisy feedback (group G; 10 % of outcomes flipped)\n')
    G = group(rs, 'G')
    rows = []
    for k, runs in sorted(G.items()):
        c = dict(k[:-1])
        rows.append([c['encoder'], ms([fin(r)['greedy_acc'] for r in runs]), ms([fin(r)['noprior_acc'] for r in runs]),
                     ms([fin(r)['pairwise'] for r in runs])])
    table(['enc', 'greedy', 'noprior', 'pairwise'], rows)


if __name__ == '__main__':
    main()
