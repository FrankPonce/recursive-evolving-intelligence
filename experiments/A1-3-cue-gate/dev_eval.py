"""A1-3 development grid on DEVELOPMENT sets only."""
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import a13  # noqa: E402
HN, a12 = a13.HN, a13.a12
S = HN.System(log=lambda *a: None)
from devset import CASES  # noqa: E402
sets = {'dev-sonnet': [(i['id'], i['text'], HN.gold_of(i)) for i in HN.load_items('D:/automata-eval/babel-dev/babel-dev-sonnet-v1.jsonl')],
        'dev-implementer': [(c[0], c[2], c[3]) for c in CASES]}
grid = [('E', None)] + [(m, tau) for m in ('veto', 'rerank') for tau in (0.5, 0.6, 0.7, 0.8, 0.9)]
for name, items in sets.items():
    pre = [(iid, gold) + a12.expand(S, text) for iid, text, gold in items]
    for mode, tau in grid:
        c = Counter()
        for iid, gold, t, toks, base, big in pre:
            if mode == 'E':
                ir, dec, _ = a12.decide_strict(S, t, toks, base, big)
            else:
                ir, dec, _ = a13.decide(S, t, toks, base, big, mode, tau)
            c[S.judge(ir, dec, gold)[0]] += 1
        print(name, mode, tau, 'correct', c['correct'], 'wrong', c['wrong action'], 'safe', c['safe'], flush=True)
