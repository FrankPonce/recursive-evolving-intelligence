"""Fresh-event test: LLM + EX NIHILO certifier vs LLM alone on two hackathons held AFTER the model's training cutoff.

Events: Cal Hacks 13.0 (Oct 23-25, 2026) and HackGT 13 (Sep 25-27, 2026); project lists exported by the user from Devpost
(data/external/fresh/, title/tagline/tags/winner; never viewed by the analyst before scoring).
Per event, arms in results/fresh/<event>/: llm_only_g{1..3}, llm_engine_g{1..3} (fresh agents, identical briefs; the engine
arm may use `idea_certify.py --event <event>`), and resample (30 winners of the same series' previous edition, fixed hash).
Measure: closeness AUC as in treehacks_test.py (max TF-IDF cosine of each project to the arm's ideas; winners vs non-winners),
with each event's own certifier IDF. Hierarchical bootstrap (projects within event, generations), 2,000 draws.
One shot: refuses unless PREREG_FRESH.md holds this file's hash, both data files' hashes and every idea file's hash.
Usage: python examples/fresh_test.py [--freeze-scorer | --controls | --freeze-ideas | --run]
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

EVENTS = {'cal-hacks-13': {'data': 'cal-hacks-13-0.json', 'previous': 'cal-hacks-12-0'},
          'hackgt-13': {'data': 'gt-13-0.json', 'previous': 'hackgt-12'}}
GENS = (1, 2, 3)
DIR = ROOT / 'results/fresh'
PREREG = ROOT / 'PREREG_FRESH.md'
FRESH = ROOT / 'data/external/fresh'


def idea_files():
    return [DIR / e / f'{a}_g{g}.json' for e in EVENTS for a in ('llm_only', 'llm_engine') for g in GENS] + \
           [DIR / e / 'resample.json' for e in EVENTS]


def make_controls():
    rows = [json.loads(l) for l in open(C.D.parent / 'devpost_hacks/all_train.jsonl', encoding='utf-8')]
    for e, cfg in EVENTS.items():
        past = [r for r in rows if r['hackathon'] == cfg['previous'] and str(r['is_winner']) == 'True']
        past.sort(key=lambda r: hashlib.sha256(f"resample:{r['project_id']}".encode()).hexdigest())
        ideas = [{'title': r['title'], 'tagline': r['tagline'], 'tags': C.as_list(r['built_with'])} for r in past[:30]]
        (DIR / e).mkdir(parents=True, exist_ok=True)
        (DIR / e / 'resample.json').write_text(json.dumps(ideas, indent=1), encoding='utf-8')
        print(e, len(ideas), 'resample ideas')


def closeness(idf, projects, path):
    ideas = json.load(open(path, encoding='utf-8'))
    iv = [vec(idf, tokens({'title': i.get('title'), 'brief_desc': i.get('tagline'),
                           'tags': sorted({t.lower() for t in i.get('tags') or []})})) for i in ideas]
    return [max(cos(v, x) for x in iv) for _, v in projects]


def run():
    data = {}
    for e, cfg in EVENTS.items():
        C.select(e); idf = C.context()['index'].idf
        raw = json.load(open(FRESH / cfg['data'], encoding='utf-8'))['projects']
        proj = []
        for p in raw:
            tags = sorted({t.lower() for t in p.get('tags') or []})
            proj.append((int(bool(p.get('winner'))), vec(idf, tokens({'title': p.get('title'), 'brief_desc': p.get('tagline'), 'tags': tags}))))
        close = {(a, g): closeness(idf, proj, DIR / e / f'{a}_g{g}.json') for a in ('llm_only', 'llm_engine') for g in GENS}
        close['resample', 0] = closeness(idf, proj, DIR / e / 'resample.json')
        data[e] = ([w for w, _ in proj], close)
    point = {e: {k: auc(v, y) for k, v in close.items()} for e, (y, close) in data.items()}
    rng = random.Random(13); draws = {'pooled': [], 'only': [], 'engine': [], 'vs_resample': []}
    per_event = {e: [] for e in EVENTS}
    for _ in range(2000):
        ev_diff, ev_only, ev_eng, ev_res = [], [], [], []
        for e, (y, close) in data.items():
            idx = [rng.randrange(len(y)) for _ in y]; yy = [y[i] for i in idx]
            gs = [rng.choice(GENS) for _ in GENS]
            a = {k: auc([v[i] for i in idx], yy) for k, v in close.items()}
            d = mean(a['llm_engine', g] - a['llm_only', g] for g in gs); per_event[e].append(d)
            ev_diff.append(d); ev_only.append(mean(a['llm_only', g] for g in gs))
            eng = mean(a['llm_engine', g] for g in gs); ev_eng.append(eng); ev_res.append(eng - a['resample', 0])
        draws['pooled'].append(mean(ev_diff)); draws['only'].append(mean(ev_only))
        draws['engine'].append(mean(ev_eng)); draws['vs_resample'].append(mean(ev_res))
    ci = lambda xs: [sorted(xs)[int(.025 * len(xs))], sorted(xs)[int(.975 * len(xs))]]
    out = {'per_event': {}, 'n': {e: [len(y), sum(y)] for e, (y, _) in data.items()}}
    for e in EVENTS:
        pt = point[e]
        out['per_event'][e] = {'llm_only': {g: pt['llm_only', g] for g in GENS}, 'llm_engine': {g: pt['llm_engine', g] for g in GENS},
                               'resample': pt['resample', 0],
                               'diff': mean(pt['llm_engine', g] - pt['llm_only', g] for g in GENS), 'diff_ci': ci(per_event[e])}
    pe = out['per_event']
    out['F1_pooled_diff'] = {'diff': mean(v['diff'] for v in pe.values()), 'ci': ci(draws['pooled'])}
    out['F3_engine_minus_resample'] = {'diff': mean(mean(v['llm_engine'].values()) - v['resample'] for v in pe.values()), 'ci': ci(draws['vs_resample'])}
    out['F4_llm_only_mean'] = {'auc': mean(mean(v['llm_only'].values()) for v in pe.values()), 'ci': ci(draws['only'])}
    out['llm_engine_mean'] = {'auc': mean(mean(v['llm_engine'].values()) for v in pe.values()), 'ci': ci(draws['engine'])}
    (DIR / 'fresh_result.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    print(json.dumps(out, indent=1, default=str))


def main():
    text = PREREG.read_text(encoding='utf-8') if PREREG.exists() else ''
    if '--controls' in sys.argv: make_controls(); return
    if '--freeze-scorer' in sys.argv:
        lines = '\n'.join(f'- data `{cfg["data"]}` sha256 `{sha(FRESH / cfg["data"])}`' for cfg in EVENTS.values())
        PREREG.write_text(text.replace('SCORER_SHA256', sha(__file__)).replace('DATA_HASHES', lines), encoding='utf-8')
        print('frozen scorer and data'); return
    if '--freeze-ideas' in sys.argv:
        lines = '\n'.join(f'- `{p.relative_to(ROOT).as_posix()}` sha256 `{sha(p)}`' for p in idea_files())
        PREREG.write_text(text.replace('IDEA_HASHES', lines), encoding='utf-8'); print('frozen', len(idea_files()), 'idea files'); return
    if '--run' in sys.argv:
        if sha(__file__) not in text: sys.exit('refusing: scorer changed since freeze')
        bad = [p.name for p in [FRESH / c['data'] for c in EVENTS.values()] + idea_files() if sha(p) not in text]
        if bad: sys.exit(f'refusing: not frozen: {bad}')
        if (DIR / 'fresh_result.json').exists(): sys.exit('refusing: already ran')
        run(); return
    sys.exit(__doc__)


if __name__ == '__main__':
    main()
