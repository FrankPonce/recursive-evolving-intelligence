"""Measure LLM tunnel vision on the ideas already generated (no outcome data used).

For each event, over the independent LLM-only generations (and, for contrast, the certifier-assisted ones):
  repeated_titles   share of ideas whose normalised title also appears in another generation for the same event
  repeated_skeleton share of idea skeletons (domain, capability A, capability B) produced by 2+ generations
  already_built     share of skeletons that existed in projects BEFORE the event (the known world)
  distinct          distinct skeletons per 30 ideas
Usage: python examples/tunnel_vision.py
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import imagination as I  # noqa: E402
from idea_judge import load, tokens  # noqa: E402
import idea_certify as C  # noqa: E402

SETS = {
    'treehacks-2026': {'llm_only': ['results/treehacks/llm_only.json'] + [f'results/treehacks/rep/llm_only_g{g}.json' for g in range(1, 5)],
                       'llm_engine': ['results/treehacks/llm_engine.json'] + [f'results/treehacks/rep/llm_engine_g{g}.json' for g in range(1, 5)]},
    'cal-hacks-13': {a: [f'results/fresh/cal-hacks-13/{a}_g{g}.json' for g in (1, 2, 3)] for a in ('llm_only', 'llm_engine')},
    'hackgt-13': {a: [f'results/fresh/hackgt-13/{a}_g{g}.json' for g in (1, 2, 3)] for a in ('llm_only', 'llm_engine')},
}


def norm(t):
    return re.sub(r'[^a-z0-9]', '', (t or '').lower())


def skeletons(idea):
    tags = sorted({t.lower() for t in idea.get('tags') or []})
    row = {'tok': tokens({'title': idea.get('title'), 'brief_desc': idea.get('tagline'), 'tags': tags}), 'tags': tags}
    return set(I.ideas_of(*I.profile(row)))


def main():
    rows = load(); out = {}
    for event, arms in SETS.items():
        C.select(event); cutoff = C.CUTOFF
        history = [r for r in rows if r['n'] < cutoff] + C.elite_rows()
        built = set()
        for r in history: built |= set(I.ideas_of(*I.profile(r)))
        out[event] = {}
        for arm, files in arms.items():
            gens = [json.load(open(ROOT / f, encoding='utf-8')) for f in files]
            titles = [Counter(norm(i['title']) for i in g) for g in gens]
            rep_t = mean(sum(1 for t in tc if any(t in o for j, o in enumerate(titles) if j != k)) / max(len(tc), 1) for k, tc in enumerate(titles))
            sk = [set().union(*(skeletons(i) for i in g)) for g in gens]
            count = Counter(s for g in sk for s in g)
            allsk = set(count)
            out[event][arm] = {'generations': len(gens), 'repeated_titles': round(rep_t, 3),
                               'repeated_skeleton': round(sum(1 for s in allsk if count[s] > 1) / max(len(allsk), 1), 3),
                               'already_built': round(sum(1 for s in allsk if s in built) / max(len(allsk), 1), 3),
                               'distinct_per_generation': round(mean(len(g) for g in sk), 1)}
        print(event, json.dumps(out[event]))
    (ROOT / 'results/tunnel_vision.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
