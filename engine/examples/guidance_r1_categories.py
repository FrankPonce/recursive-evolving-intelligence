"""R1 solves by novelty category (docs/INVENTION_ENGINE.md 52.3), an evaluator-side analysis: each judging task is classed
by behaviour against the fitting corpus (programs fitting visible cases in the experience phase); 52.3's reference-text
classes were uninformative (generator references are bloated: constant operators discard whole subtrees):
  seen        some corpus program fits the task's visible and hidden cases (memory alone solves it)
  motifs      not seen; the smallest hidden-valid solution found by any arm uses only links occurring in the corpus
  unfamiliar  not seen; that solution uses a link never occurring in the corpus
  unsolved    not seen and no arm solved it
  python examples/guidance_r1_categories.py RUN_DIR JUDGE_SEEDS (e.g. 5211-5220)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import guidance  # noqa: E402
import ca2_diag  # noqa: E402


def main():
    run, seeds = Path(sys.argv[1]), sys.argv[2]; a, b = (int(x) for x in seeds.split('-'))
    rows = [json.loads(x) for x in (run / 'rows.jsonl').read_text().splitlines()]
    corpus = [r['found'] for r in rows if r['phase'] == 'experience' and r['found'] is not None]
    seen = {json.dumps(p) for p in corpus}; links = {t for p in corpus for t in guidance.triples(p)}
    tasks = {}
    for sd in range(a, b + 1):
        _, _, related, unrelated = ca2_diag.generate(sd, 8, 8)
        for t in related + unrelated: tasks[f's{sd}:{t["id"]}'] = t['cases'] + t['hidden']
    from exnihilo.genesis import _ctx
    from exnihilo.lineage import Lineage
    from exnihilo import pulsar
    pulsar.profile('accelerated'); sub = Lineage(str(ROOT / 'lineage' / 'rei')).current().state['substrate']
    J0 = [r for r in rows if r['phase'] == 'judge']; cat = {}
    with _ctx(sub):
        for tid, cases in tasks.items():
            if any(ca2_diag.fits(q, cases) for q in corpus): cat[tid] = 'seen'; continue          # memory alone solves it
            sols = [r['found'] for r in J0 if r['task'] == tid and r['hidden_valid']]
            if not sols: cat[tid] = 'unsolved'; continue
            q = min(sols, key=lambda x: (len(json.dumps(x)), json.dumps(x)))
            cat[tid] = 'motifs' if all(x in links for x in guidance.triples(q)) else 'unfamiliar'
    vis = {}
    for sd in range(a, b + 1):
        _, _, related, unrelated = ca2_diag.generate(sd, 8, 8)
        for t in related + unrelated: vis[f's{sd}:{t["id"]}'] = (t['cases'], t['hidden'])
    mem = {}
    with _ctx(sub):                                                           # MEMORY control: first corpus program fitting the visible cases
        for tid, (v, h) in vis.items():
            q = next((q for q in corpus if ca2_diag.fits(q, v)), None); mem[tid] = q is not None and ca2_diag.fits(q, h)
    J = [r for r in rows if r['phase'] == 'judge']; arms = sorted({r['arm'] for r in J}, key=['G0', 'G1', 'G2', 'G12', 'G0-2x'].index)
    out = {'run': str(run), 'tasks': {c: sum(1 for v in cat.values() if v == c) for c in ('seen', 'motifs', 'unfamiliar', 'unsolved')}, 'hidden_valid': {}}
    for arm in arms:
        out['hidden_valid'][arm] = {c: sum(r['hidden_valid'] for r in J if r['arm'] == arm and cat[r['task']] == c) for c in ('seen', 'motifs', 'unfamiliar', 'unsolved')}
    out['hidden_valid']['MEMORY'] = {c: sum(mem[t] for t in cat if cat[t] == c) for c in ('seen', 'motifs', 'unfamiliar', 'unsolved')}
    (run / 'categories.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
