"""STRING-FIX: (1) row-by-row identity of the regression runs; (2) a table of the descriptive correction run.

    python -I experiments/STRING-FIX/compare.py OUT          OUT/{base,fix}_{dev592,dev83,sm55}, OUT/strings
    python -I experiments/STRING-FIX/compare.py --tasks FILE  write the four affected tasks, copied from the frozen files
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AFFECTED = {'experiments/ARGCOMP-1/tasks/eval.jsonl': ('A-upper', 'A-spaces'), 'experiments/CS-1/tasks/eval.jsonl': ('C-digits', 'C-vowels')}
FIELDS = ('found', 'via', 'program', 'fit', 'hidden_kernel', 'units', 'exhausted', 'error')
ARMS = ('BASE', 'FIXED', 'TAUGHT', 'BASE+AC', 'FIXED+AC', 'TAUGHT+AC')


def rows(d):
    return [json.loads(l) for f in sorted(Path(d).glob('rows-w*.jsonl')) for l in open(f, encoding='utf-8') if l.strip()]


def write_tasks(path):
    keep = [l for f, fams in AFFECTED.items() for l in open(ROOT / f, encoding='utf-8') if l.strip() and json.loads(l)['family'] in fams]
    assert len(keep) == 4, len(keep)
    Path(path).write_text(''.join(keep), encoding='utf-8', newline='\n')


def main():
    if sys.argv[1] == '--tasks': return write_tasks(sys.argv[2])
    out = Path(sys.argv[1]); res = {'regression': {}, 'correction': {}}; same = True
    for s in ('dev592', 'dev83', 'sm55'):
        a, b = ({(r['src'], r['id']): r for r in rows(out / f'{t}_{s}')} for t in ('base', 'fix'))
        diff = sorted(k for k in set(a) | set(b) if k not in a or k not in b or any(a[k].get(f) != b[k].get(f) for f in FIELDS))
        ok = lambda d: [sum(bool(r.get('hidden_kernel')) for r in d.values()), sum(r.get('fit') is True and r.get('hidden_kernel') is False for r in d.values())]  # noqa: E731
        res['regression'][s] = {'tasks': [len(a), len(b)], 'hidden_wrong_base': ok(a), 'hidden_wrong_fix': ok(b), 'differing': len(diff), 'examples': [list(k) for k in diff[:10]]}
        same &= bool(a) and not diff
    res['regression_identical'] = same
    for r in rows(out / 'strings'):
        res['correction'].setdefault(r['id'], {})[r['arm']] = {k: r.get(k) for k in ('via', 'fit', 'hidden', 'calls_procedure', 'transformed_argument', 'program')}
    res['errors'] = [str(p.relative_to(out)) for p in out.rglob('*.error')]
    (out / 'STRING_FIX_SUMMARY.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('regression', 'regression_identical', 'errors')}, indent=1))
    print('correction run (descriptive; not a verdict):')
    for t, arms in sorted(res['correction'].items()):
        print(' ', t, {a: ('solved' if arms[a]['hidden'] else 'wrong fit' if arms[a]['fit'] else '-') for a in ARMS if a in arms})
    return 0 if same and not res['errors'] else 1


if __name__ == '__main__':
    sys.exit(main())
