"""Cheap executable pilots that rank candidate experiments by evidence (Gen 22).

A  Heaps' law: does the rate of new behaviors on unseen probes saturate?
B  Pre-adaptation: programs identical on training inputs but different on the
   engine's self-made conditions. Does the hidden difference show on unseen probes,
   and are such programs richer in task solutions than the archive overall?
C  Accumulation-only behaviors: what portfolio reaches that random6 never does,
   even with a several-times larger trial budget.

Panels and probes are read only after search, for evaluation.
Usage: python examples/pilots.py OUTDIR [TRIALS] [SEEDS...]
"""
import json
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exnihilo.cosmos import (new_state, initial_cases, step, replay_program, compose_world,
                             redundant, digest, dump, compact, size, outputs, execute)
from exnihilo.evaluation import panels, deep_panels

PROBES = {k: v['probe'] for k, v in initial_cases().items()}
PANEL = panels() + [{k: v for k, v in t.items() if k != 'reference'} for t in deep_panels()]
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError)


def run(mode, seed, trials):
    s = new_state(seed, initial_cases()); s['mode'] = mode
    for _ in range(trials): step(s, mode=mode)
    return s


def behaviors(s):
    """First trial at which each probe behavior appeared, plus its end-to-end program."""
    first = {}
    for t in s['trials']:
        if not t.get('ok') or t['world'] not in s['worlds']: continue
        w = s['worlds'][t['world']]
        try:
            e = compose_world(w, t['program'])
            if redundant(e): continue
            out = [replay_program(w, t['program'], x, s['lib']) for x in PROBES[w['root']]]
        except ERR: continue
        if len({dump(x) for x in out}) < 2 or out == PROBES[w['root']]: continue
        key = digest([w['root'], out])
        if key not in first:
            try: ops = size(compact(e, s['lib'])) - 1
            except ERR: ops = None
            first[key] = {'trial': t['trial'], 'root': w['root'], 'program': e, 'ops': ops}
    return first


def heaps(first, trials):
    """Slope of log(cumulative distinct behaviors) vs log(trial) over the second half."""
    times = sorted(v['trial'] for v in first.values())
    pts = [(math.log(t), math.log(i + 1)) for i, t in enumerate(times) if t >= trials // 4]
    if len(pts) < 5: return None
    mx = sum(x for x, _ in pts) / len(pts); my = sum(y for _, y in pts) / len(pts)
    return sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts)


def solves(program, root):
    hits = []
    for task in PANEL:
        if task['root'] != root: continue
        try:
            if all(dump(execute(program, e['input'], {})) == dump(e['output']) for e in task['cases']): hits.append(task['id'])
        except ERR: pass
    return hits


def latent(s):
    """Groups with identical training behavior but different self-made-condition behavior."""
    groups = {}
    for t in s['trials']:
        if not t.get('ok') or t['world'] not in s['worlds']: continue
        w = s['worlds'][t['world']]
        try:
            e = compact(compose_world(w, t['program']), s['lib']); size(e)
            if redundant(e): continue
        except ERR: continue
        groups.setdefault((w['root'], t['signature']), {})[dump(e)] = e
    conds = s.get('condition_sets', {})
    result = {'groups': 0, 'latent_groups': 0, 'probe_confirmed': 0, 'latent_programs': 0,
              'latent_task_rate': 0.0, 'all_task_rate': 0.0, 'examples': []}
    all_progs = latent_progs = all_hits = latent_hits = 0
    for (root, _), progs in groups.items():
        progs = list(progs.values())
        for p in progs:
            all_progs += 1; all_hits += bool(solves(p, root))
        if len(progs) < 2 or root not in conds: continue
        result['groups'] += 1
        by_cond = {}
        for p in progs: by_cond.setdefault(dump(outputs(p, conds[root])), []).append(p)
        if len(by_cond) < 2: continue
        result['latent_groups'] += 1
        reps = [v[0] for v in by_cond.values()]
        by_probe = set()
        for p in reps:
            try: by_probe.add(dump([execute(p, x, {}) for x in PROBES[root]]))
            except ERR: by_probe.add('error')
        result['probe_confirmed'] += len(by_probe) > 1
        for p in reps:
            latent_progs += 1; latent_hits += bool(solves(p, root))
        if len(result['examples']) < 6: result['examples'].append({'root': root, 'programs': reps[:3]})
    result['latent_programs'] = latent_progs
    result['latent_task_rate'] = latent_hits / latent_progs if latent_progs else 0
    result['all_task_rate'] = all_hits / all_progs if all_progs else 0
    return result


def main(out, trials=2000, seeds=(11, 42, 73)):
    out = Path(out); out.mkdir(parents=True, exist_ok=False); report = {'trials': trials, 'seeds': list(seeds)}
    port = {seed: run('portfolio', seed, trials) for seed in seeds}
    rand = {seed: run('random6', seed, trials) for seed in seeds}
    # C: random6 gets 3x the trials per seed, pooled over seeds (9x per portfolio run).
    big = {}
    for seed in seeds: big.update(behaviors(run('random6', seed + 1000, 3 * trials)))
    for seed in seeds: big.update(behaviors(rand[seed]))
    A = {}; C = []
    for seed in seeds:
        fp, fr = behaviors(port[seed]), behaviors(rand[seed])
        A[seed] = {'portfolio': {'behaviors': len(fp), 'heaps_slope': heaps(fp, trials)},
                   'random6': {'behaviors': len(fr), 'heaps_slope': heaps(fr, trials)}}
        only = [v for k, v in fp.items() if k not in big]
        C.append({'seed': seed, 'portfolio_behaviors': len(fp), 'portfolio_only': len(only),
                  'only_ops_histogram': {str(o): sum(v['ops'] == o for v in only) for o in sorted({v['ops'] for v in only if v['ops'] is not None})},
                  'only_solving_tasks': [{'program': v['program'], 'tasks': solves(v['program'], v['root'])} for v in only if solves(v['program'], v['root'])],
                  'deepest_examples': [v['program'] for v in sorted(only, key=lambda v: -(v['ops'] or 0))[:4]]})
    report['A_heaps'] = A
    report['B_latent'] = {seed: latent(port[seed]) for seed in seeds}
    report['C_accumulation_only'] = C
    report['C_reference'] = {'random6_pooled_behaviors': len(big), 'random6_trials_pooled': len(seeds) * 4 * trials}
    (out / 'pilots.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps(report, indent=1)[:6000])


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], int(a[1]) if len(a) > 1 else 2000, tuple(int(x) for x in a[2:]) or (11, 42, 73))
