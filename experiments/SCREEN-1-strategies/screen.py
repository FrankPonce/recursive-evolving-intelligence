"""SCREEN-1: standalone reasoning-strategy screen at 10 / 30 / 120 s (development; see PLAN.md). Each author concept of
the development families is posed as a task by itself (8 visible random cases, as in LANG-1). Run with `python -I`
from a folder outside the repository (the authors' code is used by the evaluator only):
    python -I screen.py OUT.json FAMILY.json [FAMILY.json ...] [--workers 5]
Strategies (each alone, on a fresh fork of checkpoint 14, language v2 + extras, no library, no memory):
  deduce      rei/deduce.py
  bidir       PULSAR enumerator + backward search with the 15 certified witnesses (Rei._bidir)
  dec1        decompose-v1 (reasoning peer)
  dec2fix     decompose-v2 with the completeness fix
  dec2ndfix   decompose-v2-nd with the fix (no COGITO deliberation)
Budgets escalate 10 -> 30 -> 120 s, stopping at the first budget whose program fits the visible cases.
Evaluator-only checks of the program found: `raw` (50 curriculum-like inputs) and `wide` (50 inputs in -50..250).
"""
import json, random, re, sys, time
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
STRATS = ('deduce', 'bidir', 'dec1', 'dec2fix', 'dec2ndfix')
BUDGETS = (10.0, 30.0, 120.0)


def _ins(seed, n, lo, hi, lmin, lmax):
    rng = random.Random(seed); return [[rng.randint(lo, hi) for _ in range(rng.randint(lmin, lmax))] for _ in range(n)]


def job(a):
    fam_path, c, strat = a
    from rei.solver import Rei, language, ab_ctx, _fits, ERR
    from rei import deduce as D
    from rei.decompose2_patch import patched
    from exnihilo import reasoning
    fam = json.load(open(fam_path, encoding='utf-8-sig')); env = {}
    for s in fam['concepts'].values(): exec(s, env)
    f = env[c]
    vis = _ins(f'{c}:v', 8, 0, 99, 3, 9)
    task = {'cases': [{'input': x, 'output': f(list(x))} for x in vis]}
    checks = {}
    for tag, ins in (('raw', _ins(f'{c}:raw', 50, 0, 99, 3, 9)), ('wide', _ins(f'{c}:wide', 50, -50, 250, 0, 12))):
        cs = []
        for x in ins:
            try: cs.append({'input': x, 'output': f(list(x))})
            except Exception: pass                                   # concept undefined there: not checked
        checks[tag] = cs
    rei = Rei(memory=False, library=False)
    peer = {'dec1': 'decompose-v1', 'dec2fix': 'decompose-v2', 'dec2ndfix': 'decompose-v2-nd'}.get(strat)
    row = {'family': fam['family'], 'concept': c, 'strategy': strat,
           'conditional': bool(re.search(r'\bif\b.*\belse\b', fam['concepts'][c])), 'attempts': []}
    with language():
        for secs in BUDGETS:
            t0 = time.perf_counter(); c0 = time.process_time(); info = {}
            try:
                if strat == 'deduce':
                    with ab_ctx(): p = D.deduce(task, [], secs); p = p if p is not None and _fits(p, task['cases']) else None
                    ok = None
                elif strat == 'bidir':
                    with ab_ctx(): p = rei._bidir(task, [], secs); p = p if p is not None and _fits(p, task['cases']) else None
                    ok = None
                else:
                    if strat.endswith('fix'):
                        with patched(): a_ = reasoning.run(peer, rei.g, task, secs)
                    else: a_ = reasoning.run(peer, rei.g, task, secs)
                    p = a_['program']; info = {k: v for k, v in (a_['info'] or {}).items() if k in ('how', 'found_via', 'fits', 'contested', 'alternatives', 'disagreement')}
            except ERR as e:
                p = None; info = {'error': type(e).__name__}
            att = {'budget': secs, 'wall': round(time.perf_counter() - t0, 2), 'cpu': round(time.process_time() - c0, 2), 'fit': p is not None, 'info': info}
            if p is not None:
                for tag, cs in checks.items():
                    if peer: good = reasoning.fits(peer, rei.g, p, cs) if cs else None
                    else:
                        with ab_ctx(): good = _fits(p, cs) if cs else None
                    att[tag] = good
                att['program_size'] = len(json.dumps(p))
            row['attempts'].append(att)
            if p is not None: break
    last = row['attempts'][-1]
    row.update(solved_budget=last['budget'] if last['fit'] else None, raw=last.get('raw'), wide=last.get('wide'))
    return row


if __name__ == '__main__':
    a = sys.argv[1:]; out = a[0]; workers = int(a[a.index('--workers') + 1]) if '--workers' in a else 5
    fams = [x for x in a[1:] if x.endswith('.json')]
    jobs = []
    for fp in fams:
        for c in sorted(json.load(open(fp, encoding='utf-8-sig'))['concepts']):
            for s in STRATS: jobs.append((fp, c, s))
    with Pool(workers, maxtasksperchild=4) as pool:
        rows = list(pool.imap_unordered(job, jobs))
    summ = {}
    for s in STRATS:
        R = [r for r in rows if r['strategy'] == s]
        summ[s] = {f'raw@{int(b)}': sum(1 for r in R if r['solved_budget'] is not None and r['solved_budget'] <= b and r['raw']) for b in BUDGETS}
        summ[s].update({'wide-correct among raw-correct': sum(1 for r in R if r['raw'] and r['wide']),
                        'fit but raw-wrong': sum(1 for r in R if r['solved_budget'] is not None and not r['raw']),
                        'conditional raw@120': sum(1 for r in R if r['conditional'] and r['raw']), 'conditional n': sum(r['conditional'] for r in R),
                        'cpu s': round(sum(x['cpu'] for r in R for x in r['attempts']), 1)})
    Path(out).write_text(json.dumps({'summary': summ, 'rows': rows}, indent=1))
    print(json.dumps(summ, indent=1))
