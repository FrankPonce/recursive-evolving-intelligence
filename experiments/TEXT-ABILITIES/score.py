"""TEXT-ABILITIES scorer: the rule of PLAN.md section 4, nothing else. Prints and writes counts only, no task contents.

    python -I score.py TASKS OUT_A OUT_B OUT_C SUMMARY.json      exit status 0: complete; 1: INCOMPLETE, no verdict
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402


def complete(tasks, rows, configs, sha):
    """what is missing for a verdict (empty: nothing)"""
    bad = []
    try: C.check_design(tasks)
    except ValueError as e: return [str(e)]
    for arm in 'ABC':
        cfg = configs[arm]
        if cfg['arm'] != arm or cfg['secs'] != C.SECS[arm] or cfg['backend'] != 'native3' or cfg['toy'] or cfg['tasks_sha256'] != sha:
            bad.append(f'arm {arm}: other settings than the plan or other tasks')
        if any(r.get('error') for r in rows[arm]): bad.append(f'arm {arm}: rows with errors'); continue
        if arm == 'B' and bad: continue
        want = sorted(t['id'] for t in C.select(tasks, arm, rows['A']))
        if sorted(r['id'] for r in rows[arm]) != want: bad.append(f'arm {arm}: {len(rows[arm])} rows, {len(want)} needed')
    if any((r.get('inside') or {}).get('constants', 0) < 1 for r in rows['C'] if not r.get('error')): bad.append('arm C: a row ran without its constants')
    return bad


def tally(tasks, rows):
    """per ability: pairs, controls right, gaps in A, gaps closed in B ("too slow"), reversed pairs"""
    a = {r['id']: r for r in rows['A']}; b = {r['id']: r for r in rows['B']}; out = {}
    for p in C.pairs(tasks).values():
        t, c = a[p['test']['id']], a[p['control']['id']]
        d = out.setdefault(p['test']['ability'], dict(pairs=0, tests_right=0, controls_right=0, wrong=0, gaps=0, too_slow=0, reversed=0))
        d['pairs'] += 1; d['tests_right'] += t['right']; d['controls_right'] += c['right']; d['wrong'] += t['wrong'] + c['wrong']
        if C.is_gap(t, c): d['gaps'] += 1; d['too_slow'] += b[t['id']]['right']
        d['reversed'] += C.is_reversed(t, c)
    return out


def verdict(tasks, rows):
    ab = tally(tasks, rows); groups = {}
    ids = {r['id'] for r in rows['C']}; A = [r for r in rows['A'] if r['id'] in ids]
    right = sum(r['right'] for r in rows['C']) - sum(r['right'] for r in A); wrong = sum(r['wrong'] for r in rows['C']) - sum(r['wrong'] for r in A)
    c = {'extra_right': right, 'extra_wrong': wrong, 'score': right - 2 * wrong}
    for g, names in C.GROUPS.items():
        s = {k: sum(ab[n][k] for n in names) for k in ('pairs', 'controls_right', 'gaps', 'too_slow', 'reversed')}
        s['net'] = s['gaps'] - s['too_slow'] - s['reversed']
        if 2 * s['controls_right'] < s['pairs']: s['result'] = 'NOT MEASURED'
        elif s['net'] < C.NUMBER: s['result'] = 'NO BUILD PROPOSAL (gap too small)'
        elif g == 'constants' and c['score'] < C.NUMBER: s['result'] = 'NO BUILD PROPOSAL (handing in the constants gains too little)'
        else: s['result'] = 'BUILD PROPOSAL JUSTIFIED'
        groups[g] = s
    ok = [g for g in groups if groups[g]['result'] == 'BUILD PROPOSAL JUSTIFIED']
    top = max((groups[g]['net'] for g in ok), default=None)
    exp = {n: None if C.EXPECTED[n] is None else C.EXPECTED[n][0] <= ab[n]['gaps'] <= C.EXPECTED[n][1] for n in C.ABILITIES}
    return {'abilities': {n: ab[n] for n in C.ABILITIES}, 'constants_handed_in': c, 'groups': groups, 'justified': ok,
            'first': [g for g in ok if groups[g]['net'] == top], 'as_expected': exp}


def table(v):
    out = ['| ability | tests right | controls right | wrong fits | gaps | of these too slow | reversed | as expected |', '|---|---|---|---|---|---|---|---|']
    for n, d in v['abilities'].items():
        e = v['as_expected'][n]
        out.append(f"| {n} | {d['tests_right']} of {d['pairs']} | {d['controls_right']} of {d['pairs']} | {d['wrong']} | {d['gaps']} | {d['too_slow']} | {d['reversed']} | {'open' if e is None else 'yes' if e else 'no'} |")
    out += ['', '| group | pairs | controls right | net gap | result |', '|---|---|---|---|---|']
    out += [f"| {g} | {s['pairs']} | {s['controls_right']} | {s['net']} | {s['result']} |" for g, s in v['groups'].items()]
    c = v['constants_handed_in']
    out += ['', f"Constants handed in (arm C against A, 24 tasks): extra right {c['extra_right']}, extra wrong {c['extra_wrong']}, score {c['score']} ({C.NUMBER} needed).",
            f"First: {' and '.join(v['first']) or 'none'}."]
    return '\n'.join(out)


def main():
    from run import read_rows
    path, dirs, dest = sys.argv[1], dict(zip('ABC', sys.argv[2:5])), Path(sys.argv[5])
    tasks = C.load_tasks(path); rows = {k: read_rows(d) for k, d in dirs.items()}
    configs = {k: json.loads((Path(d) / 'config.json').read_text(encoding='utf-8')) for k, d in dirs.items()}
    bad = complete(tasks, rows, configs, C.sha256(path))
    v = {'verdict': 'INCOMPLETE', 'missing': bad} if bad else dict(verdict='COMPLETE', **verdict(tasks, rows))
    dest.write_text(json.dumps(v, indent=1), encoding='utf-8')
    print('INCOMPLETE, no verdict: ' + '; '.join(bad) if bad else table(v))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
