"""Build phase (docs/methodology.md): right, wrong and score of every arm of a scoreboard run, against the first arm. No solver.

    python scoreboard.py OUT TASKS SECONDS ARM [ARM ...]        OUT/raw/<arm>/ = bench rows; writes OUT/summary.json (no task ids, no programs)

Exit 1: a row is missing or has an error, or an arm spent more than the allowance where the first arm did not."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments' / 'AUDIT-FIXES'))
sys.path.insert(1, str(ROOT))
import gate as G0  # noqa: E402
from rei import textbook  # noqa: E402

UNIT = 10 ** 11                                             # work units per reference second (rei/work.py SCALE)
SLACK = 0.05                                                # the step that crosses the limit is finished, as without any change


def read(folder):
    rows = G0.bench_rows(folder)                            # refuses an id that is there twice, and drops the times
    for f in Path(folder).glob('rows-w*.jsonl'):
        for r in map(json.loads, filter(str.strip, f.read_text(encoding='utf-8').splitlines())): rows[r['id']]['wall_s'] = r.get('wall_s')
    return rows


def table(raws, n, seconds):
    """({arm: numbers}, [problems]); raws: {arm: {id: row}}, the reference first"""
    names = list(raws); ref = raws[names[0]]; g0, w0 = G0.score(ref); out, bad = {}, []
    for a in names:
        rows = raws[a]; g, w = G0.score(rows); wall = sorted(r.get('wall_s') or 0 for r in rows.values())
        if len(rows) != n or any('error' in r for r in rows.values()): bad.append(f'{a}: {len(rows)} rows for {n} tasks, {sum("error" in r for r in rows.values())} with an error')
        limit = (seconds + SLACK) * UNIT
        over = [i for i, r in rows.items() if (r.get('units') or 0) > max(limit, (ref.get(i) or {}).get('units') or 0)]
        if over: bad.append(f'{a}: {len(over)} tasks spent more than the allowance')
        c = sum('hidden_compiled' in r and r['hidden_compiled'] != r.get('hidden_kernel') for r in rows.values())
        s = len(g) - 2 * len(w)
        out[a] = {'right': len(g), 'wrong': len(w), 'score': s, 'against_first': s - (len(g0) - 2 * len(w0)), 'newly_right': len(set(g) - set(g0)), 'lost': len(set(g0) - set(g)),
                  'wall_s': round(sum(wall)), 'median_wall_s': wall[len(wall) // 2] if wall else None, 'compiled_disagrees': c}
    return out, bad


def volumes(rows):
    """{volume: counts}: how much of it the picker finished (mean per task it ran on), its functions offered and found in answers. No names"""
    ran = [r['textbook'] for r in rows.values() if (r.get('textbook') or {}).get('picker_visits')]
    where = {e['name']: e['volume'] for e in textbook.book()}; out = {}
    offered = [{n.split(' ')[0] for n in t.get('names') or ()} for t in ran]
    used = {i: {textbook.parse(n)[0]['name'] for n in re.findall(r'd_tb_\w+', str(r.get('program') or ''))} for i, r in rows.items() if r.get('fit')}
    for v in sorted(set(where.values())):
        mine = {n for n in where if where[n] == v}
        out[str(v)] = {'reached': round(sum((t.get('reached') or {}).get(str(v), 0) for t in ran) / len(ran), 1) if ran else 0,
                       'offered': len(mine & set().union(*offered)), 'tasks_offered': sum(bool(mine & o) for o in offered), 'in_answers': len(mine & set().union(*used.values())),
                       'answers': sum(bool(mine & u) for u in used.values()), 'right': sum(bool(mine & u) and bool(rows[i].get('hidden_kernel')) for i, u in used.items())}
    return {'picker_ran': len(ran), 'compared': round(sum(t.get('compared') or 0 for t in ran) / len(ran), 1) if ran else 0, 'picker_stopped': sum(bool(t.get('picker_stopped')) for t in ran), 'volumes': out}


def main(out, tasks, seconds, *arms):
    n = sum(1 for l in Path(tasks).read_text(encoding='utf-8').splitlines() if l.strip()); out = Path(out)
    raws = {a: read(out / 'raw' / a) for a in arms}; t, bad = table(raws, n, float(seconds))
    for a in arms: t[a]['textbook'] = volumes(raws[a])
    (out / 'summary.json').write_text(json.dumps({'tasks': n, 'seconds': float(seconds), 'arms': t, 'problems': bad}, indent=1) + '\n', encoding='utf-8')
    print('| arm | right / wrong | score | against the first | newly right | lost | wall s, all tasks | median |\n|---|---|---|---|---|---|---|---|')
    for a, v in t.items():
        print(f"| {a} | {v['right']} / {v['wrong']} | {v['score']} | {v['against_first']:+d} | {v['newly_right']} | {v['lost']} | {v['wall_s']} | {v['median_wall_s']} |")
    print('\n| arm | picker ran / stopped | functions compared per task | volume | functions reached per task | functions offered | on tasks | functions in answers | answers | right |\n|---|---|---|---|---|---|---|---|---|---|')
    for a, v in t.items():
        b = v['textbook']
        for n_, c in b['volumes'].items():
            if c['reached'] or c['offered']: print(f"| {a} | {b['picker_ran']} / {b['picker_stopped']} | {b['compared']} | {n_} | {c['reached']} | {c['offered']} | {c['tasks_offered']} | {c['in_answers']} | {c['answers']} | {c['right']} |")
    for b in bad: print('PROBLEM ', b)
    return 1 if bad else 0


if __name__ == '__main__': sys.exit(main(*sys.argv[1:]))
