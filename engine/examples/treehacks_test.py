"""Sealed test: does an LLM + EX NIHILO certifier propose ideas closer to TreeHacks 2026 winners than the LLM alone?

Arms (30 ideas each, files in results/treehacks/, all written BEFORE this script ever reads treehacks-2026):
  llm_only     a fresh LLM agent, public pre-event information only
  llm_engine   the same brief + the certifier (examples/idea_certify.py): menu of adjacent pairs, conventional pairs
               to avoid, under-priced (sponsor) technologies, novelty report; the LLM decides, the engine never ranks
  resample     30 winners of TreeHacks 2024/2025, picked by a fixed hash (copy-past-winners control)
  engine_only  the certifier's top 30 adjacent technology pairs as bare ideas (no LLM)
Scores against treehacks-2026 projects (title, tagline, built-with tags; same tokenizer and IDF as the certifier):
  closeness_auc  each project's max TF-IDF cosine to the arm's ideas; AUC winners vs non-winners
  pair_rr        Mantel-Haenszel risk ratio (by tag count) that a project uses one of the arm's technology pairs
CIs: 2,000 paired bootstrap resamples of projects. One shot: refuses unless PREREG_TREEHACKS.md holds this
file's hash AND every arm file's hash, and refuses to run twice.
Usage: python examples/treehacks_test.py [--freeze-scorer | --freeze-ideas | --run]
"""
import hashlib
import json
import math
import random
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from idea_judge import tokens, auc, ROOT  # noqa: E402
from idea_generator import mh_rr  # noqa: E402
import idea_certify as C  # noqa: E402

ARMS = ('llm_only', 'llm_engine', 'resample', 'engine_only')
DIR = ROOT / 'results/treehacks'
PREREG = ROOT / 'PREREG_TREEHACKS.md'
EVENT = 'treehacks-2026'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def make_controls():
    """resample + engine_only arms; reads only pre-cutoff data."""
    rows = [json.loads(l) for l in open(C.D.parent / 'devpost_hacks/all_train.jsonl', encoding='utf-8')]
    past = [r for r in rows if r['hackathon'] in ('treehacks-2024', 'treehacks-2025') and str(r['is_winner']) == 'True']
    past.sort(key=lambda r: hashlib.sha256(f"resample:{r['project_id']}".encode()).hexdigest())
    resample = [{'title': r['title'], 'tagline': r['tagline'], 'tags': C.as_list(r['built_with'])} for r in past[:30]]
    ctx = C.context()
    engine = [{'title': f'{a} + {b}', 'tagline': '', 'tags': [a, b]} for a, b in ctx['adjacent'][:30]]
    DIR.mkdir(parents=True, exist_ok=True)
    for name, ideas in (('resample', resample), ('engine_only', engine)):
        (DIR / f'{name}.json').write_text(json.dumps(ideas, indent=1), encoding='utf-8')


def vec(idf, toks):
    w = {t: idf.get(t, 0.) for t in toks}; n = math.sqrt(sum(x * x for x in w.values())) or 1.
    return {t: x / n for t, x in w.items()}


def cos(a, b):
    return sum(w * b.get(t, 0.) for t, w in a.items())


def score():
    ctx = C.context(); idf = ctx['index'].idf
    rows = [json.loads(l) for l in open(C.D.parent / 'devpost_hacks/all_train.jsonl', encoding='utf-8')]
    ev = [r for r in rows if r['hackathon'] == EVENT]
    projects = []
    for r in ev:
        tags = sorted({t.lower() for t in C.as_list(r['built_with'])})
        projects.append({'w': int(str(r['is_winner']) == 'True'), 'tags': tags,
                         'v': vec(idf, tokens({'title': r['title'], 'brief_desc': r['tagline'], 'tags': tags}))})
    y = [p['w'] for p in projects]
    per = {}
    for arm in ARMS:
        ideas = json.load(open(DIR / f'{arm}.json', encoding='utf-8'))
        iv = [vec(idf, tokens({'title': i.get('title'), 'brief_desc': i.get('tagline'),
                               'tags': sorted({t.lower() for t in i.get('tags') or []})})) for i in ideas]
        pairs = {p for i in ideas for p in combinations(sorted({t.lower() for t in i.get('tags') or []})[:C.MAX_TAGS], 2)}
        close = [max(cos(p['v'], v) for v in iv) for p in projects]
        hit = [int(any(q in pairs for q in combinations(p['tags'][:C.MAX_TAGS], 2))) for p in projects]
        per[arm] = {'close': close, 'hit': hit}
    rng = random.Random(2026); n = len(projects); boots = defaultdict(list)
    for _ in range(2000):
        idx = [rng.randrange(n) for _ in range(n)]; yy = [y[i] for i in idx]
        for arm in ARMS:
            boots[f'{arm}_auc'].append(auc([per[arm]['close'][i] for i in idx], yy))
            boots[f'{arm}_rr'].append(mh_rr([[(y[i], min(len(projects[i]['tags']), 8), per[arm]['hit'][i]) for i in idx]]))
        boots['diff_auc'].append(boots['llm_engine_auc'][-1] - boots['llm_only_auc'][-1])
        boots['engine_vs_resample_auc'].append(boots['llm_engine_auc'][-1] - boots['resample_auc'][-1])
    ci = lambda xs: [sorted(x for x in xs if x == x)[int(q * len([x for x in xs if x == x]))] for q in (.025, .975)]
    table = {'projects': n, 'winners': sum(y)}
    for arm in ARMS:
        cells = [[(p['w'], min(len(p['tags']), 8), h) for p, h in zip(projects, per[arm]['hit'])]]
        table[arm] = {'closeness_auc': auc(per[arm]['close'], y), 'auc_ci': ci(boots[f'{arm}_auc']),
                      'pair_rr': mh_rr(cells), 'rr_ci': ci(boots[f'{arm}_rr']),
                      'winner_hit': sum(h for h, w in zip(per[arm]['hit'], y) if w) / max(sum(y), 1)}
    table['llm_engine_minus_llm_only_auc'] = {'diff': table['llm_engine']['closeness_auc'] - table['llm_only']['closeness_auc'],
                                              'ci': ci(boots['diff_auc'])}
    table['llm_engine_minus_resample_auc'] = {'diff': table['llm_engine']['closeness_auc'] - table['resample']['closeness_auc'],
                                              'ci': ci(boots['engine_vs_resample_auc'])}
    (DIR / 'sealed_result.json').write_text(json.dumps(table, indent=1), encoding='utf-8')
    print(json.dumps(table, indent=1))


def main():
    text = PREREG.read_text(encoding='utf-8') if PREREG.exists() else ''
    if '--controls' in sys.argv: make_controls(); return
    if '--freeze-scorer' in sys.argv:
        PREREG.write_text(text.replace('SCORER_SHA256', sha(__file__)), encoding='utf-8'); print('scorer', sha(__file__)); return
    if '--freeze-ideas' in sys.argv:
        lines = '\n'.join(f'- `{a}.json` sha256 `{sha(DIR / f"{a}.json")}`' for a in ARMS)
        PREREG.write_text(text.replace('IDEA_HASHES', lines), encoding='utf-8'); print(lines); return
    if '--run' in sys.argv:
        if sha(__file__) not in text: sys.exit('refusing: scorer changed since freeze')
        for a in ARMS:
            if sha(DIR / f'{a}.json') not in text: sys.exit(f'refusing: {a}.json not frozen')
        if (DIR / 'sealed_result.json').exists(): sys.exit('refusing: already scored (one shot)')
        score(); return
    sys.exit(__doc__)


if __name__ == '__main__':
    main()
