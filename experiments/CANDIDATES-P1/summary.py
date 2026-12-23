"""P1 CANDIDATES summary: the frozen adoption rule (PREREG.md) + oracle ceiling + diversity statistics.

    python -I summary.py RESULTS_DIR      (RESULTS_DIR/work_<set>/rows-*.jsonl from bench_mode, arms B / MH2 / MH2V)
"""
import glob, json, statistics as S, sys
from collections import Counter
from pathlib import Path

ARMS = {'B': 'NEW+ALL+M2r+W2', 'MH2': 'NEW+ALL+M2r+W2+MH2', 'MH2V': 'NEW+ALL+M2r+W2+MH2V'}
SETS = ('dev592', 'dev83', 'sm55')


def rows(d):
    out = []
    for f in glob.glob(str(Path(d) / 'rows-*.jsonl')):
        out += [json.loads(l) for l in open(f, encoding='utf-8') if l.strip()]
    return [r for r in out if 'arm' in r]


def main():
    root = Path(sys.argv[1]); rep = {'sets': {}}
    primary = sys.argv[2] if len(sys.argv) > 2 else None        # run 2 (PREREG2.md): 'MH2V' is the only adoptable arm
    tot = {a: {'H': 0, 'WF': 0} for a in ARMS}
    for s in SETS:
        rs = rows(root / f'work_{s}')
        if not rs:
            continue
        per = {}
        for a, name in ARMS.items():
            R = {r['id']: r for r in rs if r['arm'] == name}
            H = sum(bool(r.get('hidden_kernel')) for r in R.values())
            WF = sum(r.get('fit') is True and r.get('hidden_kernel') is False for r in R.values())
            per[a] = {'tasks': len(R), 'H': H, 'WF': WF}
            tot[a]['H'] += H; tot[a]['WF'] += WF
            mh = [r['mh'] for r in R.values() if r.get('mh')]
            if mh:
                val = lambda k: [m.get(k) for m in mh if isinstance(m.get(k), (int, float))]
                yields = Counter()
                for m in mh:
                    for src, v in (m.get('sources') or {}).items():
                        if isinstance(v, int):
                            yields[src] += v
                orc = [r['mh_oracle'] for r in R.values() if r.get('mh_oracle')]
                B = {r['id']: r for r in rs if r['arm'] == ARMS['B']}
                bad = [i for i, r in R.items() if r.get('mh_oracle') and not B.get(i, {}).get('hidden_kernel')]
                per[a].update({
                    'solves with record': len(mh), 'selection changes': sum(bool(m.get('replaced')) for m in mh),
                    'candidates mean': round(S.mean(val('candidates')), 2) if val('candidates') else None,
                    'distinct syntax mean': round(S.mean(val('distinct_syntax')), 2) if val('distinct_syntax') else None,
                    'distinct behaviours mean': round(S.mean(val('distinct_behaviours')), 2) if val('distinct_behaviours') else None,
                    'contested (>1 behaviour)': sum((m.get('distinct_behaviours') or 0) > 1 for m in mh),
                    'kept groups mean': round(S.mean(val('kept_groups')), 2) if val('kept_groups') else None,
                    'source yields (candidates)': dict(yields),
                    'oracle: tasks with a hidden-valid candidate': sum(o['any'] for o in orc),
                    "oracle: B wrong or unsolved with a hidden-valid candidate": sum(R[i]['mh_oracle']['any'] for i in bad),
                    'timeouts (selection exhausted)': sum(m.get('note') == 'selection exhausted' for m in mh)})
        rep['sets'][s] = per
    rep['total'] = tot
    verdict = {}
    for a in ('MH2', 'MH2V'):
        if not all(a in rep['sets'][s] and rep['sets'][s][a]['tasks'] for s in rep['sets']):
            verdict[a] = 'incomplete'; continue
        c1 = all(rep['sets'][s][a]['H'] >= rep['sets'][s]['B']['H'] for s in rep['sets'])
        c2 = tot[a]['H'] > tot['B']['H']
        c3 = tot[a]['WF'] <= tot['B']['WF']
        verdict[a] = {'not lower on any set': c1, 'higher in total': c2, 'wrong fits not higher': c3, 'adopt': c1 and c2 and c3}
    ok = [a for a in ('MH2', 'MH2V') if isinstance(verdict.get(a), dict) and verdict[a]['adopt']]
    best = max(ok, key=lambda a: (tot[a]['H'], -tot[a]['WF'], a == 'MH2')) if ok else None
    rep['verdict'] = verdict; rep['adopted'] = best or 'none (KEEP OFF)'
    if primary:
        rep['adopted'] = primary if isinstance(verdict.get(primary), dict) and verdict[primary]['adopt'] else 'none (KEEP OFF)'
        rep['rule'] = f'PREREG2: {primary} primary; others reported only'
    flips = []                                   # selection changes from a hidden-valid incumbent to a wrong answer
    for s_ in SETS:
        rs = rows(root / f'work_{s_}')
        B = {r['id']: r for r in rs if r['arm'] == ARMS['B']}
        for a in ('MH2', 'MH2V'):
            for r in rs:
                if r['arm'] == ARMS[a] and B.get(r['id'], {}).get('hidden_kernel') and not r.get('hidden_kernel'):
                    flips.append({'set': s_, 'arm': a, 'task': r['id'], 'via': r.get('via'), 'note': (r.get('mh') or {}).get('note'),
                                  'replaced': (r.get('mh') or {}).get('replaced'), 'found': r.get('found')})
    rep['losses vs B (per task)'] = flips
    rep['no room'] = {s_: {a: sum((r.get('mh') or {}).get('note') == 'no room' for r in rows(root / f'work_{s_}') if r['arm'] == ARMS[a])
                           for a in ('MH2', 'MH2V')} for s_ in SETS}
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
