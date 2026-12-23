"""A1-3 development: E (EXPAND-strict) with X retrained on internal + DeepSeek + Sonnet wording (X2), against E with X,
on DEVELOPMENT sets only. Also the cue veto on X2. Trains and caches X2 on first use (about 10 minutes, CPU)."""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness3 as H3  # noqa: E402
import a13  # noqa: E402
a12 = a13.a12

DS = 'D:/automata-eval/babel-train/ingested-deepseek-v1.json'
SN = 'D:/automata-eval/babel-train/ingested-sonnet-v1.json'
systems = {'X': H3.System(externals=[DS]),
           'X2': H3.System(externals=[DS, SN], cache='D:/automata-eval/babel/a1-3-cache/x2-verifier.pt')}
from devset import CASES  # noqa: E402
sets = {'dev-sonnet': [(i['id'], i['text'], H3.gold_of(i)) for i in H3.load_items('D:/automata-eval/babel-dev/babel-dev-sonnet-v1.jsonl')],
        'dev-implementer': [(c[0], c[2], c[3]) for c in CASES]}
for sname, S in systems.items():
    for name, items in sets.items():
        res = {k: Counter() for k in ('X base', 'E', 'E+veto0.7')}; gin = Counter()
        for iid, text, gold in items:
            t, toks, base, big = a12.expand(S, text)
            gin['base'] += gold is not None and H3.R.canon_key(gold) in base; gin['big'] += gold is not None and H3.R.canon_key(gold) in big
            ir, dec, _, _ = H3.B2.decide(S.verifier('x').proba, t, toks, base, S.theta['x']); res['X base'][S.judge(ir, dec, gold)[0]] += 1
            ir, dec, _ = a12.decide_strict(S, t, toks, base, big); res['E'][S.judge(ir, dec, gold)[0]] += 1
            ir, dec, _ = a13.decide(S, t, toks, base, big, 'veto', 0.7); res['E+veto0.7'][S.judge(ir, dec, gold)[0]] += 1
        print(sname, 'theta', S.theta, name, 'gold in base/expanded', gin['base'], gin['big'],
              {k: (v['correct'], v['wrong action'], v['safe']) for k, v in res.items()}, flush=True)
