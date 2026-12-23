"""MULTIHYP step 0 (offline, existing development outputs): how many wrong first fits have a correct alternative that
another strategy reached at the same budget, and what selection rules over all visible fits would do.

    python -I offline.py --data NAME=DIR[:BASE] ... [--out OUT.json]

For each task the hypotheses are the distinct visible-fitting programs found by any arm of that run (each arm ran at the
same allowance: an upper bound on what independent strategies could produce within ONE allowance). Selection rules are
scored against the BASE arm's own first fit (the incumbent): fixes = incumbent hidden-wrong -> pick hidden-valid,
breaks = incumbent hidden-valid -> pick hidden-wrong. Probes are REI's own generated inputs (rei/study.py
probe_inputs); their outputs are never known, they only measure agreement.
"""
import argparse, glob, json, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def load(d):
    rows = []
    for f in glob.glob(str(Path(d) / 'rows-*.jsonl')):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                if 'arm' in r:
                    p = r.get('program')
                    if isinstance(p, str):
                        try: p = json.loads(p)
                        except ValueError: p = None
                    hid = r.get('hidden_ok', r.get('hidden_kernel'))
                    rows.append({'arm': r['arm'], 'task': r.get('task', r.get('id')), 'session': r.get('session'),
                                 'fit': bool(r.get('fit')) and p is not None, 'hidden': bool(hid), 'program': p})
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--data', action='append', required=True); ap.add_argument('--out')
    ap.add_argument('--io', default='D:/automata-eval/ab1/dev9/io'); ap.add_argument('--jsonl', action='append', default=[])
    a = ap.parse_args()
    from rei import engine  # noqa: F401
    from rei import const1, study
    from rei.solver import language, ab_ctx
    from exnihilo import cosmos, folds, numeric, typed
    from exnihilo.cosmos import dump
    import contextlib
    cases_of = {}
    for f in Path(a.io).glob('S*-io.json'):
        for t in json.load(open(f))['tasks']:
            cases_of[t['id']] = t['cases']
    for j in a.jsonl:
        for l in open(j, encoding='utf-8'):
            if l.strip():
                t = json.loads(l); cases_of[t['id']] = t['cases']

    def run(p, x):
        return cosmos.execute(p, x, {})

    def score_occam(p):
        s = const1.sizes(p); return (s['expanded_nodes'], len(s['constants']), dump(p))

    def score_occam_const(p):
        s = const1.sizes(p); c = const1.compacted(p)
        return (const1.dl(c) + 2 * len([v for v in s['constants'] if abs(v) >= 10]), dump(p))
    report = {}
    for spec in a.data:
        name, rest = spec.split('=', 1)
        d, sep, base = rest.rpartition(':')
        if not sep or '/' in base or '\\' in base:        # no BASE given (the colon was a drive letter)
            d, base = rest, ''
        rows = load(d); arms = sorted({r['arm'] for r in rows}); base = base or arms[0]
        by = defaultdict(dict)
        for r in rows:
            by[r['task']][r['arm']] = r
        res = {'base': base, 'arms': arms, 'tasks': len(by), 'base_fit': 0, 'base_correct': 0, 'base_wrong': 0,
               'wrong_with_correct_alternative': 0, 'rules': {}}
        rules = {'occam': lambda hs: min(hs, key=lambda h: score_occam(h['program'])),
                 'occam_const': lambda hs: min(hs, key=lambda h: score_occam_const(h['program']))}
        tallies = {k: {'fixes': 0, 'breaks': 0, 'kept': 0} for k in list(rules) + ['agreement', 'occam_if_contested']}
        dis_wrong, dis_right = [], []
        with contextlib.ExitStack() as st:
            st.enter_context(language()); st.enter_context(ab_ctx()); st.enter_context(folds.installed())
            st.enter_context(numeric.installed()); st.enter_context(typed.installed())
            for t, arm_rows in sorted(by.items()):
                b = arm_rows.get(base)
                if not b or not b['fit']:
                    continue
                res['base_fit'] += 1; res['base_correct' if b['hidden'] else 'base_wrong'] += 1
                hs = {}
                for r in arm_rows.values():
                    if r['fit']:
                        hs.setdefault(dump(r['program']), {'program': r['program'], 'hidden': r['hidden'], 'arms': set()})['arms'].add(r['arm'])
                hs = list(hs.values())
                if not b['hidden'] and any(h['hidden'] for h in hs):
                    res['wrong_with_correct_alternative'] += 1
                cases = cases_of.get(t) or cases_of.get(str(t).split(':')[-1])
                probes = study.probe_inputs(cases, n=24) if cases else []
                sig = {}
                for h in hs:
                    out = []
                    for x in probes:
                        try: out.append(dump(run(h['program'], x)))
                        except Exception: out.append('err')  # noqa: BLE001
                    sig[dump(h['program'])] = tuple(out)
                groups = defaultdict(list)
                for h in hs:
                    groups[sig[dump(h['program'])]].append(h)
                contested = len(groups) > 1
                (dis_wrong if not b['hidden'] else dis_right).append(contested)
                picks = {k: f(hs) for k, f in rules.items()}
                # agreement: the behaviour group backed by the most arms (strategies), ties by Occam
                best_g = max(groups.values(), key=lambda g: (len(set().union(*[h['arms'] for h in g])), -min(score_occam(h['program'])[0] for h in g)))
                picks['agreement'] = min(best_g, key=lambda h: score_occam(h['program']))
                picks['occam_if_contested'] = picks['occam'] if contested else next(h for h in hs if base in h['arms'])
                for k, p in picks.items():
                    if p['hidden'] and not b['hidden']: tallies[k]['fixes'] += 1
                    elif b['hidden'] and not p['hidden']: tallies[k]['breaks'] += 1
                    else: tallies[k]['kept'] += 1
        res['rules'] = tallies
        res['contested among base-wrong'] = (sum(dis_wrong), len(dis_wrong))
        res['contested among base-correct'] = (sum(dis_right), len(dis_right))
        report[name] = res
    s = json.dumps(report, indent=1, default=str)
    if a.out:
        Path(a.out).write_text(s, encoding='utf-8')
    print(s)


if __name__ == '__main__':
    main()
