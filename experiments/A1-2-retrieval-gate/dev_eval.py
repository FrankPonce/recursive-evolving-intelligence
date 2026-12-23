"""A1-2 development scoring of the arm grid on a DEVELOPMENT set (texts may be printed; never a held-out file).

    D:/venvs/babel2/Scripts/python.exe experiments/A1-2-retrieval-gate/dev_eval.py D:/automata-eval/babel-dev/babel-dev-sonnet-v1.jsonl [--show]
"""
import json, sys, time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as HN  # noqa: E402
import a12  # noqa: E402

R = HN.R
ARMS = {'X': (False, False), 'X+gate': (False, True), 'X+expand': (True, False), 'X+expand+gate': (True, True)}


def run(S, items, show=False):
    res = {a: Counter() for a in ARMS}; cat = {a: defaultdict(Counter) for a in ARMS}; n_c = Counter(); rows = []
    for it in items:
        gold = HN.gold_of(it); t, toks, base, big = a12.expand(S, it['text'])
        for arm, (ex, gate) in ARMS.items():
            cands = big if ex else base
            ir, dec, info = a12.decide(S, t, toks, cands, gate)
            j, _ = S.judge(ir, dec, gold)
            res[arm][j] += 1; cat[arm][it['category']][j] += 1
            res[arm]['gold in candidates'] += gold is not None and R.canon_key(gold) in cands
            if show and arm == 'X+expand+gate' and j == 'wrong action':
                rows.append((it['id'], it['text'], R.canon_key(ir)))
        n_c['base'] += len(base); n_c['expanded'] += len(big)
    n_act = sum(HN.gold_of(i) is not None for i in items)
    out = {a: {'correct': r['correct'], 'wrong': r['wrong action'], 'gold in candidates': r['gold in candidates'],
               'asks': r['question'], 'abstains': r['abstain'], 'safe': r['safe'],
               'by cat c/w': {k: f"{v['correct']}/{v['wrong action']}" for k, v in sorted(cat[a].items())}} for a, r in res.items()}
    return {'n_act': n_act, 'n': len(items), 'mean candidates': {k: round(v / len(items), 1) for k, v in n_c.items()}, 'arms': out}, rows


if __name__ == '__main__':
    t0 = time.perf_counter(); S = HN.System(); items = HN.load_items(sys.argv[1])
    out, rows = run(S, items, '--show' in sys.argv)
    print(json.dumps(out, indent=1)); print('s', round(time.perf_counter() - t0, 1))
    for r in rows: print('WRONG', r)
