"""Replication R1: is the TreeHacks 2026 certifier effect robust to the randomness of LLM idea generation?

Generation 0 = the original sealed run (results/treehacks/llm_only.json, llm_engine.json). Generations 1..4 were produced
afterwards by fresh agents with byte-identical briefs (results/treehacks/rep/{arm}_g{g}.json). The scorer is the same
closeness measure as treehacks_test.py. Hierarchical bootstrap: resample projects AND generations (2,000 draws).
One shot; refuses unless PREREG_REPLICATION.md holds this file's hash and every generation file's hash.
Usage: python examples/treehacks_replicate.py [--freeze-scorer | --freeze-ideas | --run]
"""
import hashlib
import json
import random
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
from idea_judge import tokens, auc, ROOT  # noqa: E402
from treehacks_test import vec, cos, sha  # noqa: E402
import idea_certify as C  # noqa: E402

GENS = 5
DIR = ROOT / 'results/treehacks'
PREREG = ROOT / 'PREREG_REPLICATION.md'


def path(arm, g):
    return DIR / f'{arm}.json' if g == 0 else DIR / 'rep' / f'{arm}_g{g}.json'


def files():
    return [path(a, g) for g in range(GENS) for a in ('llm_only', 'llm_engine')]


def run():
    ctx = C.context(); idf = ctx['index'].idf
    ev = [json.loads(l) for l in open(C.D.parent / 'devpost_hacks/all_train.jsonl', encoding='utf-8')]
    ev = [r for r in ev if r['hackathon'] == 'treehacks-2026']
    proj = []
    for r in ev:
        tags = sorted({t.lower() for t in C.as_list(r['built_with'])})
        proj.append((int(str(r['is_winner']) == 'True'), vec(idf, tokens({'title': r['title'], 'brief_desc': r['tagline'], 'tags': tags}))))
    y = [w for w, _ in proj]
    close = {}
    for g in range(GENS):
        for arm in ('llm_only', 'llm_engine'):
            ideas = json.load(open(path(arm, g), encoding='utf-8'))
            iv = [vec(idf, tokens({'title': i.get('title'), 'brief_desc': i.get('tagline'),
                                   'tags': sorted({t.lower() for t in i.get('tags') or []})})) for i in ideas]
            close[arm, g] = [max(cos(v, x) for x in iv) for _, v in proj]
    point = {k: auc(v, y) for k, v in close.items()}
    rng = random.Random(7); n = len(proj); diffs, only, eng = [], [], []
    for _ in range(2000):
        idx = [rng.randrange(n) for _ in range(n)]; gs = [rng.randrange(GENS) for _ in range(GENS)]; yy = [y[i] for i in idx]
        a = {k: auc([v[i] for i in idx], yy) for k, v in close.items()}
        diffs.append(mean(a['llm_engine', g] - a['llm_only', g] for g in gs))
        only.append(mean(a['llm_only', g] for g in gs)); eng.append(mean(a['llm_engine', g] for g in gs))
    ci = lambda xs: [sorted(xs)[int(.025 * len(xs))], sorted(xs)[int(.975 * len(xs))]]
    out = {'per_generation': {f'g{g}': {'llm_only': point['llm_only', g], 'llm_engine': point['llm_engine', g],
                                        'diff': point['llm_engine', g] - point['llm_only', g]} for g in range(GENS)},
           'mean_diff': mean(point['llm_engine', g] - point['llm_only', g] for g in range(GENS)), 'mean_diff_ci': ci(diffs),
           'llm_only_mean': mean(point['llm_only', g] for g in range(GENS)), 'llm_only_ci': ci(only),
           'llm_engine_mean': mean(point['llm_engine', g] for g in range(GENS)), 'llm_engine_ci': ci(eng)}
    (DIR / 'replication_result.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps(out, indent=1))


def main():
    text = PREREG.read_text(encoding='utf-8') if PREREG.exists() else ''
    if '--freeze-scorer' in sys.argv:
        PREREG.write_text(text.replace('SCORER_SHA256', sha(__file__)), encoding='utf-8'); print(sha(__file__)); return
    if '--freeze-ideas' in sys.argv:
        lines = '\n'.join(f'- `{p.relative_to(ROOT).as_posix()}` sha256 `{sha(p)}`' for p in files())
        PREREG.write_text(text.replace('IDEA_HASHES', lines), encoding='utf-8'); print(lines); return
    if '--run' in sys.argv:
        if sha(__file__) not in text: sys.exit('refusing: scorer changed since freeze')
        missing = [p.name for p in files() if sha(p) not in text]
        if missing: sys.exit(f'refusing: not frozen: {missing}')
        if (DIR / 'replication_result.json').exists(): sys.exit('refusing: already ran')
        run(); return
    sys.exit(__doc__)


if __name__ == '__main__':
    main()
