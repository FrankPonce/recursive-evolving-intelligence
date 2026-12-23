"""CS-1: one readable before / after trace of the same task (BASE vs TAUGHT) with the Observatory (rei/observe.py).

    python -I experiments/CS-1/trace.py OUT [--task cs1-C-maxsum] [--secs 10]
Writes OUT/trace_BASE.jsonl, OUT/trace_TAUGHT.jsonl and OUT/TRACE.md (the readable before / after).
"""
import argparse, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common  # noqa: E402


def render(events, title):
    lines = [f'### {title}', '']
    for e in events:
        k = e.get('kind'); mech = e.get('mechanism'); src = e.get('source')
        o = e.get('outputs'); w = e.get('work_units')
        if k in ('STRATEGY_STARTED', 'STRATEGY_FINISHED', 'HYPOTHESIS_SELECTED', 'SOLUTION_VERIFIED', 'SOLUTION_SELECTED',
                 'KNOWLEDGE_REUSED', 'MEMORY_RETRIEVED', 'TASK_RECEIVED', 'EPISODE_FINISHED') or k.startswith('SOLUTION') \
                or k.startswith('KNOWLEDGE'):
            lines.append(f'- `{k}` {mech or ""} {src or ""} work={w} {json.dumps(o)[:160] if o else ""}')
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--task', default='cs1-C-maxsum')
    ap.add_argument('--secs', type=float, default=10.0)
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    from rei import engine  # noqa: F401
    from rei import solver, lesson, observe, work as W
    from rei.solver import Rei, language
    solver.warm_process(1.0)
    t = next(x for x in common.load_jsonl(HERE / 'tasks' / 'eval.jsonl') if x['id'] == a.task)
    L = json.load(open(HERE / 'lesson_rolling.json', encoding='utf-8'))
    reis = {'BASE': Rei(mode='single-shot'), 'TAUGHT': Rei(mode='single-shot')}
    md = [f'# CS-1 before / after: `{a.task}` (work {a.secs} s, single-shot default)', '',
          'The solver input is the declared types and the 5 visible cases only.', '']
    with language(), common.arm_context():
        lr = lesson.learn(reis['TAUGHT'], L, 10.0)
        md += [f"Lesson: acquired `{lr['name']}` = `{json.dumps(lr['program'])}`", '']
        for arm, rei in reis.items():
            path = out / f'trace_{arm}.jsonl'
            if path.exists(): path.unlink()
            with observe.recording('SUMMARY', path=str(path)):
                with W.work_mode(W.Meter()), rei.exam():
                    r = rei.solve(common.solver_task(t), a.secs)
            p = r.get('program')
            ok = bool(p is not None and r['ok'](t['hidden']))
            ev = [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
            md += render(ev, f'{arm}: program `{json.dumps(p)}`, via {r.get("via")}, hidden-correct {ok}') + ['']
    (out / 'TRACE.md').write_text('\n'.join(md), encoding='utf-8')
    print('\n'.join(md)[:4000])


if __name__ == '__main__':
    main()
