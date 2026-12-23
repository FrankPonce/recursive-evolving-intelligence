"""RULE-CHECK step 1 (measurement; no new mechanism): how many rules do a lesson's worked cases leave standing, and is there an ordinary
input on which two of them differ?

    python -I standing.py OUT.json --lessons DIR [--syllabus FILE] [--full DIR] [--extra 600] [--only id,id]

Each lesson is learned as always (rei/patterns.py) and the procedure stored. Then the same search goes on, for at most --extra reference
seconds of work per setting, and every further assembly that reproduces all worked cases is kept:
    same    today's limits
    wider   more rules per unknown, two more cost levels, more loop combinations, five times the assemblies
    deeper  wider, and four times the candidates per unknown
Procedures are compared on ordinary inputs of the declared types (inputs(), fixed seed). --full: lessons with the author's Python (may
be the same folder); used here, never by the learner, to say whether the stored rule or a rival is right on those inputs, and to play
out the questions: ask the smallest input on which two standing rules differ, drop the rules that disagree with the teacher, at most
QUESTIONS times. Inputs whose right answer REI's own arithmetic cannot hold count as outside the lesson.
--only: measure these lessons; what they require is learned first and not measured. OUT is rewritten after every setting.
PRINTS AND WRITES COUNTS ONLY: lesson ids, never a rule, a case or an input.
"""
import argparse
import importlib.util
import json
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'native' / 'rei_native' / 'target' / 'pyimport')]
_s = importlib.util.spec_from_file_location('curriculum2_run', ROOT / 'experiments' / 'CURRICULUM-2' / 'run.py')
C2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(C2); C = C2.C

SETTINGS = {'same': {}, 'wider': {'KEEP': 40, 'MARGIN': 3, 'LOOPS': 300, 'ASSEMBLIES': 3000}}
SETTINGS['deeper'] = {**SETTINGS['wider'], 'MAX_CANDIDATES': 160000}
MOST = 400                                 # fitting assemblies kept per setting
QUESTIONS = 5
BOUND = 1e12                               # the kernel's numeric bound (engine/exnihilo/cosmos.py)
INTS = (0, 1, -1, 2, 3, -4, 5, 6, 7, 10, -12, 25, 60, 185, 1000)


def number(rng, wide):
    return rng.choice(INTS) if rng.random() < 0.3 else rng.randint(-20, 20) if not wide else rng.randint(-1000, 1000)


def value(t, rng, wide):
    from rei import seqtypes as ST
    if t == ST.Int: return number(rng, wide)
    if t == ST.Bool: return rng.random() < 0.5
    if isinstance(t, ST.Tup): return [value(i, rng, wide) for i in t.items]
    n = rng.choice((0, 1, 2, 3, 4, 5, 6, 8, 12, 20)); out = [value(t.elem, rng, wide) for _ in range(n)]
    how = rng.random()
    if out and how < 0.25: out = [rng.choice(out[:3]) for _ in out]                 # repeated items
    if t.elem == ST.Int:
        if 0.25 <= how < 0.45: out = [abs(v) for v in out]                          # no negative item
        elif how < 0.55: out.sort(reverse=rng.random() < 0.5)
    return out


def inputs(tin, n, seed):
    """Ordinary inputs of the declared type: small first. Conditions a lesson states only in words are not known here."""
    from exnihilo.cosmos import dump
    rng = random.Random('rule-check-' + seed); out, seen = [], set()
    for k in range(20 * n):
        x = value(tin, rng, k % 4 == 3); d = dump(x)
        if d not in seen: seen.add(d); out.append(x)
        if len(out) == n: break
    return sorted(out, key=lambda x: len(dump(x)))


def ask(mine, rivals, truth):
    """Play the questions. Behaviors are tuples of outputs over the inputs, the stored one first; the inputs are ordered small first."""
    left, asked, first, dropped = [mine] + rivals, 0, None, None
    for j, t in enumerate(truth):
        if asked == QUESTIONS: break
        if t is None or len({b[j] for b in left}) < 2: continue            # no answer from the teacher, or nothing to tell apart
        asked += 1; left = [b for b in left if b[j] == t]
        if mine[j] != t and dropped is None: dropped = asked
        if first is None: first = mine[j] != t
    ok = [j for j, t in enumerate(truth) if t is not None]
    return {'questions': asked, 'first_question_exposes_stored': first, 'stored_dropped_at_question': dropped, 'behaviors_left': len(left),
            'first_left_is_right': all(left[0][j] == truth[j] for j in ok) if left else None}


def held(v): return all(map(held, v)) if isinstance(v, (list, tuple)) else abs(v) <= BOUND


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out'); ap.add_argument('--lessons', required=True); ap.add_argument('--syllabus'); ap.add_argument('--full')
    ap.add_argument('--extra', type=float, default=600.0); ap.add_argument('--inputs', type=int, default=400); ap.add_argument('--only', default='')
    ap.add_argument('--backend', default='native3', choices=('native3', 'python')); a = ap.parse_args(argv)
    from rei import engine, backend  # noqa: F401
    backend.apply(a.backend)
    from rei import patterns, seqtypes as ST, solver, taught, work as W
    from exnihilo.cosmos import dump
    solver.warm_process(1.0); rei = solver.Rei(mode='single-shot'); known, rows = {}, []
    syl = json.loads(Path(a.syllabus).read_text(encoding='utf-8')) if a.syllabus else None
    refs, done = {}, {}
    if a.full:
        for i, d in C.load(a.full, syl).items(): done[i] = refs[i] = C.Lesson(d, done)
    today = {k: getattr(patterns, k) for k in SETTINGS['deeper']}

    def outputs(rec, xs):
        out = []
        for x in xs:
            try: out.append(dump(taught.run(rec['program'], x, rec['helpers'])))
            except taught.ERR: out.append(None)                                      # undefined
        return out

    def right(L, xs):
        out = []
        for x in xs:
            try: v = C.plain(L.ref(*json.loads(json.dumps(x if L.multi else [x])))); out.append(dump(v) if held(v) else None)
            except Exception: out.append(None)  # noqa: BLE001  (outside the lesson's stated inputs)
        return out

    def save(): Path(a.out).write_text(json.dumps({'settings': SETTINGS, 'extra_reference_s': a.extra, 'questions': QUESTIONS, 'lessons': rows}, indent=1) + '\n', encoding='utf-8', newline='\n')

    views = C2.lesson_views(a.lessons, syl); chosen = set(a.only.split(',')) if a.only else set(views); needed = set(chosen)
    if chosen - set(views): sys.exit('no such lesson')
    for i in reversed(list(views)):                                                 # prerequisites come first in views
        if i in needed: needed |= set(views[i]['requires'])
    with solver.language(), taught.installed():
        for i, view in views.items():
            if i not in needed: continue
            if i not in chosen:
                with W.work_mode(W.Meter()): patterns.learn(rei, view, known, 30.0, True)
                continue
            before = dict(known); m = W.Meter(); w0 = time.perf_counter()
            with W.work_mode(m): r = patterns.learn(rei, view, known, 30.0, True)
            row = {'lesson': i, 'route': r['route'], 'learn_reference_s': round(m.units() / W.SCALE, 1), 'learn_wall_s': round(time.perf_counter() - w0, 1)}
            rows.append(row); save()
            if r['route'] != 'steps': print(json.dumps(row), flush=True); continue
            stored = rei.learned_procedures[r['name']]; xs = inputs(ST.parse_type(view['types']['in']), a.inputs, i)
            mine = outputs(stored, xs); truth = right(refs[i], xs) if i in refs else None
            row['inputs'] = len(xs)
            if truth: row.update(teacher_defined=sum(t is not None for t in truth), stored_right=sum(t is not None and t == v for t, v in zip(truth, mine)), stored_undefined=sum(t is not None and v is None for t, v in zip(truth, mine)))
            for name, limits in SETTINGS.items():
                got = []; m = W.Meter(); mark = {}; w0 = time.perf_counter()

                def more(rec):
                    if not mark: mark['u'] = m.units(); m.limit = m.units() + round(a.extra * W.SCALE)      # noqa: B023
                    got.append(rec); return len(got) < MOST                                                 # noqa: B023
                for k, v in {**today, **limits}.items(): setattr(patterns, k, v)
                stop = 'the search ended'
                with W.work_mode(m):
                    try: patterns.acquire(rei, view, before, more)
                    except W.WorkExhausted: stop = 'extra work spent'
                    m.limit = None
                for k, v in today.items(): setattr(patterns, k, v)
                if len(got) >= MOST: stop = 'enough rules'
                beh = {}
                for rec in got: beh.setdefault(tuple(outputs(rec, xs)), []).append(rec)
                beh.pop(tuple(mine), None); rivals = list(beh)
                both = [j for j in range(len(xs)) if mine[j] is not None and any(b[j] is not None and b[j] != mine[j] for b in rivals)]
                sep = [j for j in range(len(xs)) if any(b[j] != mine[j] for b in rivals)]
                texts = {}
                for rec in got:
                    for s, u in rec['provenance']['constructed'].items(): texts.setdefault(s, set()).add(repr(u))
                q = row[name] = {'fitting': len(got), 'behaviors_besides_stored': len(rivals), 'rules_per_step': [len(v) for v in texts.values()], 'stop': stop,
                                 'extra_reference_s': round((m.units() - mark.get('u', m.units())) / W.SCALE, 1), 'all_reference_s': round(m.units() / W.SCALE, 1), 'wall_s': round(time.perf_counter() - w0, 1),
                                 'separating_inputs': len(sep), 'separating_with_two_values': len(both), 'tried_until_first': sep[0] + 1 if sep else None}
                if truth:
                    ok = [j for j, t in enumerate(truth) if t is not None]
                    q.update(rivals_right=sum(all(b[j] == truth[j] for j in ok) for b in rivals), best_rival_right=max((sum(b[j] == truth[j] for j in ok) for b in rivals), default=None),
                             exposing_inputs=sum(mine[j] != truth[j] for j in sep if truth[j] is not None), **ask(tuple(mine), rivals, truth))
                save()
            print(json.dumps(row), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
