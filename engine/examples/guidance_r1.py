"""Recognition experiment R1 (docs/INVENTION_ENGINE.md 52.1): G0 uniform, G1 unigram tiers, G2 contextual grammar, G12
both, G0-2x uniform with twice the candidates. Experience on CA2-generator families 5201-5210 (solved by G0; corpus =
programs fitting the visible cases), judging on related and unrelated tasks of families 5211-5220.

  python examples/guidance_r1.py OUT_DIR [--cands 200000] [--workers 5] [--fit-seeds 5201-5210] [--judge-seeds 5211-5220]
"""
import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import guidance, knowledge, pulsar  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import ca2_diag  # noqa: E402

_G = {}


def substrate():
    if 'g' not in _G: pulsar.profile('accelerated'); _G['g'] = Lineage(str(ROOT / 'lineage' / 'rei')).current()
    return _G['g'].state['substrate']


def solve(job):
    arm, task, cands, op_cost, adj = job[:5]; strict = job[5] if len(job) > 5 else None; hidden = task.pop('hidden'); sub = substrate()
    import contextlib
    from exnihilo import strict as _strict
    with _ctx(sub), (_strict.installed(strict) if strict else contextlib.nullcontext()):
        xs = [c['input'] for c in task['cases']]; e = guidance.ContextualEnumerator({'t': {'train': xs, 'probe': xs}})
        e.op_cost = {k: v for k, v in op_cost.items()}; e.adj = {tuple(json.loads(k)): v for k, v in adj.items()}
        e.unused = guidance.ADJ_TIERS[2] if adj else 0
        e.run(0.0); e.arm(task); c0 = time.process_time(); w0 = time.perf_counter(); exhausted = None
        try: p = e.slice(cands=cands)
        except MemoryError: p = None; exhausted = 'memory'                      # an ordinary recorded outcome (36.2)
        cpu, wall = time.process_time() - c0, time.perf_counter() - w0
        valid = p is not None and ca2_diag.fits(p, hidden)
    return {'arm': arm, 'task': task['id'], 'family': task['family'], 'kind': task['kind'], 'found': p, 'hidden_valid': valid,
            'generated': e.generated, 'cpu': round(cpu, 3), 'wall': round(wall, 3), 'exhausted': exhausted}


def tasks(seeds, kinds):
    out = []
    for sd in seeds:
        _, train, related, unrelated = ca2_diag.generate(sd, 8, 8)
        for kind, ts in (('train', train), ('related', related), ('unrelated', unrelated)):
            if kind in kinds:
                for t in ts: out.append({'id': f's{sd}:{t["id"]}', 'family': sd, 'kind': kind, 'cases': t['cases'], 'hidden': t['hidden']})
    return out                                                               # the generator's 'reference' is not carried


def rule_transfer(a, out):
    rows = [json.loads(x) for x in (Path(a.rule_from) / 'rows.jsonl').read_text().splitlines()]
    corpus = [r['found'] for r in rows if r['phase'] == 'experience' and r['found'] is not None]
    op_cost = knowledge.fit_grammar(corpus, [])[0]; adj_s = {json.dumps(list(k)): v for k, v in guidance.fit_context(corpus).items()}
    dev = ROOT / 'data' / 'rule-sanitized' / 'development'; judge = []
    for f in sorted(dev.glob('c*.json')):
        t = json.loads(f.read_text()); judge.append({'id': t['id'], 'family': 'rule', 'kind': 'rule', 'cases': t['visible'], 'hidden': t['hidden']})
    arms = {'G0': ({}, {}), 'G1': (op_cost, {}), 'G2': ({}, adj_s), 'G12': (op_cost, adj_s)}
    with Pool(a.workers) as pool: res = pool.map(solve, [(arm, dict(t), a.cands, oc, ad, a.strict) for t in judge for arm, (oc, ad) in arms.items()], chunksize=1)
    with (out / 'rows.jsonl').open('w') as f:
        for r in res: f.write(json.dumps(r) + '\n')
    per = {arm: {'hidden_valid': sum(r['hidden_valid'] for r in res if r['arm'] == arm), 'visible_only': sum(r['found'] is not None and not r['hidden_valid'] for r in res if r['arm'] == arm),
                 'solved_ids': sorted(r['task'] for r in res if r['arm'] == arm and r['hidden_valid']), 'cpu_total': round(sum(r['cpu'] for r in res if r['arm'] == arm), 1)} for arm in arms}
    d = per['G2']['hidden_valid'] - per['G0']['hidden_valid']
    summ = {'design': 'docs/INVENTION_ENGINE.md 52.2 (R1-rule)', 'corpus_from': a.rule_from, 'corpus': len(corpus), 'arms': per,
            'reading': 'transfers' if d >= 3 else 'harms' if d <= -3 else 'neutral', 'stamp': pulsar.stamp(0, {'cands': a.cands, 'workers': a.workers})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


def rng_arg(s): a, b = (int(x) for x in s.split('-')); return list(range(a, b + 1))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--cands', type=int, default=200000)
    ap.add_argument('--rule-from', default=None, help="52.2 R1-rule: fit on that run's experience rows, judge on Rule et al. development tasks")
    ap.add_argument('--strict', default=None, help='strict operator set, e.g. strict-v1 (52.3: on for every run after R1)')
    ap.add_argument('--workers', type=int, default=5); ap.add_argument('--fit-seeds', default='5201-5210'); ap.add_argument('--judge-seeds', default='5211-5220')
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    if a.rule_from: return rule_transfer(a, out)
    fit_tasks = tasks(rng_arg(a.fit_seeds), ('train', 'related', 'unrelated')); judge = tasks(rng_arg(a.judge_seeds), ('related', 'unrelated'))
    with Pool(a.workers) as pool:
        t0 = time.time(); exp = pool.map(solve, [('G0', dict(t), a.cands, {}, {}, a.strict) for t in fit_tasks], chunksize=1)
        exp_wall = time.time() - t0
        corpus = [r['found'] for r in exp if r['found'] is not None]
        c0 = time.process_time(); op_cost = knowledge.fit_grammar(corpus, [])[0]; adj = guidance.fit_context(corpus); fit_cpu = time.process_time() - c0
        adj_s = {json.dumps(list(k)): v for k, v in adj.items()}
        arms = {'G0': ({}, {}, a.cands), 'G1': (op_cost, {}, a.cands), 'G2': ({}, adj_s, a.cands), 'G12': (op_cost, adj_s, a.cands), 'G0-2x': ({}, {}, 2 * a.cands)}
        jobs = [(arm, dict(t), c, oc, ad, a.strict) for t in judge for arm, (oc, ad, c) in arms.items()]
        rows = pool.map(solve, jobs, chunksize=1)
    with (out / 'rows.jsonl').open('w') as f:
        for r in exp: f.write(json.dumps(dict(r, phase='experience')) + '\n')
        for r in rows: f.write(json.dumps(dict(r, phase='judge')) + '\n')
    fams = sorted({r['family'] for r in rows}); per = {}
    for arm in arms:
        R = [r for r in rows if r['arm'] == arm]; sol = [r for r in R if r['found'] is not None]
        per[arm] = {'hidden_valid': sum(r['hidden_valid'] for r in R), 'visible_only': sum(r['found'] is not None and not r['hidden_valid'] for r in R),
                    'by_kind': {k: sum(r['hidden_valid'] for r in R if r['kind'] == k) for k in ('related', 'unrelated')},
                    'per_family': [sum(r['hidden_valid'] for r in R if r['family'] == f) for f in fams],
                    'median_generated_solved': sorted(r['generated'] for r in sol)[len(sol) // 2] if sol else None,
                    'cpu_total': round(sum(r['cpu'] for r in R), 1)}
    d = lambda x, y: [p - q for p, q in zip(per[x]['per_family'], per[y]['per_family'])]
    summ = {'design': 'docs/INVENTION_ENGINE.md 52.1', 'experience': {'tasks': len(exp), 'fit_visible': len(corpus), 'hidden_valid': sum(r['hidden_valid'] for r in exp),
            'cpu': round(sum(r['cpu'] for r in exp), 1), 'wall': round(exp_wall, 1)}, 'fit_cpu': round(fit_cpu, 4),
            'grammar': {'op_cost_tiers': {t: sum(1 for v in op_cost.values() if v == t) for t in (1, 2, 3)}, 'context_triples_used': len(adj),
                        'context_tier0': sum(1 for v in adj.values() if v == 0)},
            'judge_tasks': len(judge), 'arms': per, 'G2_minus_G1_per_family': d('G2', 'G1'), 'G2_minus_G0_per_family': d('G2', 'G0'),
            'G12_minus_G1_per_family': d('G12', 'G1'),
            'stamp': pulsar.stamp(0, {'cands': a.cands, 'workers': a.workers, 'fit_seeds': a.fit_seeds, 'judge_seeds': a.judge_seeds})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
