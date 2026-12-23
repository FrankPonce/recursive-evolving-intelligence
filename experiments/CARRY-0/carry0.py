"""CARRY-0 (PLAN.md): piece-first search alone, with PICK6's six textbook functions as the entries (one or two required), on
the tasks of the 724 that PICK6 leaves without a right answer. Custodian run: the runner reads the tasks; rows hold ids,
flags and counts only, never programs, inputs or outputs.

  python3 carry0.py run --tasks all.jsonl --targets targets.json --out DIR [--workers N] [--limit N] [--budgets 1,2]

Per task and setting (budget 1 s or 2 s of work, KEPT_NAME_FIX off or on), in a fresh process:
  the picker (TEXTBOOK-1's offer.chosen('PICK6'), unedited) chooses at most 6 functions from the visible cases; its work is
  recorded apart (picker_work), not inside the budget, because a build would share LAST's picker call; the chosen functions are installed as operators exactly as TEXTBOOK-1 does (offer.spec, the k variant too);
  rei.lessons.piece_first then searches programs calling one or two of them (need=(1, 2)), typed over the live first-order
  table, smallest first, sizes up to 2 in full and size 3 only while the search's work is under the budget.
A find is judged on the task's hidden cases (rei.solver._fits, as the kernel check).
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'TEXTBOOK-1'))

BUDGETS = (1.0, 2.0)      # reference s of work for the search (the picker's work is recorded apart; fixed before the run)
FIXES = (False, True)     # False: COMPONENT-1's name filter as co2 measured it; True: kept-piece names only
NEED = (1, 2)
ALWAYS = 2
MAX_OPS = 3
N = 6
KILL_NET = 5              # net (right - 2 x wrong) new finds on the no-answer tasks at the better budget, measured version


def settings(budgets=BUDGETS):
    return [(b, f) for b in budgets for f in FIXES]


def _uses(p, names):
    found = set()

    def walk(t):
        if isinstance(t, list) and t and isinstance(t[0], str):
            if t[0] in names:
                found.add(t[0])
            for a in t[1:]:
                walk(a)
    walk(p)
    return len(found)


def job(args):
    task, line, budgets = args
    out = {'id': task['id'], 'line': line, 'settings': []}
    try:
        from rei import engine  # noqa: F401  (puts the engine on the path)
        import offer as T
        from exnihilo import cosmos
        from rei import lessons as LS, solver, work as W
        solver.Rei(mode='single-shot')
        with solver.language(), solver.ab_ctx():
            vis, hid = task['cases'], task.get('hidden') or []
            offer, spent = T.chosen('PICK6', {'id': task['id'], 'cases': vis}, N)
            pm = W.Meter(); pm.charge('visits_logical', spent)
            out.update(offered=len(offer), picker_visits=spent, picker_work=round(pm.units() / W.SCALE, 3), hidden=len(hid))
            names = []
            try:
                for i, k in sorted(offer, key=lambda o: o[0]):
                    e = T.book()[i]
                    for name, op in [T.spec(e)] + ([T.spec(e, k)] if k is not None else []):
                        if name in cosmos.OPS:
                            raise ValueError('operator already installed')
                        cosmos.OPS[name] = op; names.append(name)
                for budget, fix in settings(budgets):
                    s = {'budget': budget, 'fix': fix, 'found': False, 'right': None, 'size': None, 'level_done': 0,
                         'candidates': 0, 'work': 0.0, 'uses': 0}
                    if names:
                        m = W.Meter()
                        with W.work_mode(m):
                            ops = LS.live_first_order(set(names), exact=fix)
                            p, done, cnt = LS.piece_first(vis, set(names), ops, m, cap=budget, always=ALWAYS, max_ops=MAX_OPS,
                                                          higher=dict(cosmos.HIGHER), need=NEED)
                        s.update(level_done=done, candidates=cnt, work=round(m.units() / W.SCALE, 3),
                                 table=len(ops), found=p is not None)
                        if p is not None:
                            s.update(size=cosmos.size(p), uses=_uses(p, set(names)),
                                     right=bool(solver._fits(p, hid)) if hid else None)
                    out['settings'].append(s)
            finally:
                for name in names:
                    cosmos.OPS.pop(name, None)
    except Exception as e:  # noqa: BLE001  (type and place only, never content)
        tb = e.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        out['error'] = f'{type(e).__name__} at {Path(tb.tb_frame.f_code.co_filename).name}:{tb.tb_lineno}'
    return out


def _pool(jobs, workers):
    with get_context('spawn').Pool(max(1, workers), maxtasksperchild=1) as pool:
        return list(pool.imap_unordered(job, jobs))


def summarize(rows, targets, budgets=BUDGETS):
    last = {t['id']: t['LAST'] for t in targets}
    s = {'tasks': len(rows), 'errors': dict(collections.Counter(r['error'] for r in rows if 'error' in r)),
         'by_line': dict(collections.Counter(r['line'] for r in rows))}
    ok = [r for r in rows if 'error' not in r]
    for budget, fix in settings(budgets):
        key = f"budget {budget:g} s, {'fix' if fix else 'measured'}"
        part = {}
        for line in ('no_answer', 'wrong'):
            st = [(r, x) for r in ok if r['line'] == line for x in r['settings'] if x['budget'] == budget and x['fix'] == fix]
            ran = [(r, x) for r, x in st if r['offered']]
            right = sum(x['found'] and x['right'] is True for _, x in st)
            wrong = sum(x['found'] and x['right'] is False for _, x in st)
            nl = [(r, x) for r, x in st if last[r['id']] == 'none']         # neither PICK6 nor LAST answered
            part[line] = {
                'tasks': len(st), 'offered': len(ran), 'found': sum(x['found'] for _, x in st), 'right': right, 'wrong': wrong,
                'unjudged': sum(x['found'] and x['right'] is None for _, x in st), 'net': right - 2 * wrong,
                'right_where_LAST_not_right': sum(x['found'] and x['right'] is True and last[r['id']] != 'right' for r, x in st),
                'where_LAST_none': {'tasks': len(nl), 'right': sum(x['found'] and x['right'] is True for _, x in nl),
                                    'wrong': sum(x['found'] and x['right'] is False for _, x in nl)},
                'k1_size3_done': sum(x['level_done'] >= 3 or (x['found'] and x['size'] is not None) for _, x in ran),
                'level_done': dict(sorted(collections.Counter(x['level_done'] for _, x in ran).items())),
                'size_found': dict(sorted(collections.Counter(x['size'] for _, x in st if x['found']).items())),
                'uses_found': dict(sorted(collections.Counter(x['uses'] for _, x in st if x['found']).items())),
                'work_median': (sorted(x['work'] for _, x in ran)[len(ran) // 2] if ran else 0.0),
                'picker_work_median': (sorted(r.get('picker_work', 0.0) for r, _ in ran)[len(ran) // 2] if ran else 0.0)}
            nw = part[line]['where_LAST_none']; nw['net'] = nw['right'] - 2 * nw['wrong']
        s[key] = part
    measured = [s[f'budget {b:g} s, measured']['no_answer']['net'] for b in budgets]
    best = max(measured) if measured else 0
    s['kill'] = {'rule': f'fewer than {KILL_NET} net (right - 2 x wrong) new on the no-answer tasks at the better budget, '
                         'measured version (KEPT_NAME_FIX off)',
                 'best_net': best, 'verdict': 'NOT WORTH BUILDING FOR SINGLE SHOT' if best < KILL_NET else 'PASSED'}
    fixed = [s[f'budget {b:g} s, fix']['no_answer']['net'] for b in budgets]
    s['fix_best_net'] = max(fixed) if fixed else 0
    return s


def write_outputs(out, rows, targets, budgets=BUDGETS):
    rows.sort(key=lambda r: r['id'])
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    s = summarize(rows, targets, budgets)
    (out / 'summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    return s


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    targets = json.loads(Path(a.targets).read_text(encoding='utf-8'))['tasks']
    line = {t['id']: t['line'] for t in targets}
    tasks = [t for t in (json.loads(x) for x in Path(a.tasks).read_text(encoding='utf-8').splitlines() if x.strip()) if t['id'] in line]
    missing = sorted(set(line) - {t['id'] for t in tasks})
    if missing and not a.limit:
        print(f'harness fault: {len(missing)} target ids not among the tasks'); sys.exit(2)
    tasks.sort(key=lambda t: t['id'])
    if a.limit:
        tasks = tasks[:a.limit]
    budgets = tuple(float(b) for b in a.budgets.split(','))
    rows = _pool([(t, line[t['id']], budgets) for t in tasks], a.workers)
    s = write_outputs(out, rows, targets, budgets)
    if s['errors']:
        print('harness fault: row errors'); sys.exit(2)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--tasks', required=True); r.add_argument('--targets', default=str(HERE / 'targets.json'))
    r.add_argument('--out', required=True); r.add_argument('--workers', type=int, default=1); r.add_argument('--limit', type=int, default=0)
    r.add_argument('--budgets', default=','.join(f'{b:g}' for b in BUDGETS))
    a = ap.parse_args(argv)
    {'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
