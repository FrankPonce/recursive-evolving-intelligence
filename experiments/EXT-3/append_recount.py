"""Recount of bench_mode output folders that hold the rows of a smoke run and of the full run (P0_ERRATUM.md,
BENCH_ERRATUM.md). Reads saved rows only; the folders are not changed.

    python -I experiments/EXT-3/append_recount.py REI_BUILD OUT.json     (REI_BUILD holds p0b/ and ext3bench/)

Workers append, so in each rows-w<k>.jsonl the smoke rows come first. With k = the number of rows in the file whose
(arm, task) occurs again, the first k rows are the smoke run's; the split is accepted only if the rest holds every (arm,
task) of the file exactly once and the full run is complete (config.json's tasks x arms). The full rows are then counted
by bench_mode.summarize, and P0's rule is applied by the frozen p0_summary.py, both in a temporary copy.
OUT.json holds counts only (no task ids, no task data).
"""
import collections
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bench_mode as BM  # noqa: E402
import p0_summary as P0  # noqa: E402

KEEP = ('tasks', 'visible_fit', 'hidden_valid', 'wrong_fit', 'compiled_disagree', 'errors', 'vs_NEW')
SCREEN = ('screen_dev592', 'screen_dev77')


def key(r): return r['arm'], r['id']


def split(folder):
    """{file name: (smoke rows, full rows)}"""
    out = {}
    for f in sorted(folder.glob('rows-w*.jsonl')):
        rows = [json.loads(l) for l in open(f, encoding='utf-8') if l.strip()]
        k = len(rows) - len({key(r) for r in rows}); smoke, full = rows[:k], rows[k:]
        assert len({key(r) for r in full}) == len(full) and {key(r) for r in smoke} <= {key(r) for r in full}, f
        out[f.name] = smoke, full
    return out


def recount(folder, tmp):
    """recorded and corrected counts per arm; leaves the full rows and their summary.json in tmp"""
    cfg = json.loads((folder / 'config.json').read_text(encoding='utf-8')); arms = cfg['arms']; parts = split(folder); tmp.mkdir()
    for name, (_, full) in parts.items():
        (tmp / name).write_text(''.join(json.dumps(r) + '\n' for r in full), encoding='utf-8')
    new = BM.summarize(tmp, arms); (tmp / 'summary.json').write_text(json.dumps({'arms': new}), encoding='utf-8')
    assert all(new[a]['tasks'] == cfg['tasks'] for a in arms), folder
    old = json.loads((folder / 'summary.json').read_text(encoding='utf-8'))['arms']; again = BM.summarize(folder, arms)
    pick = lambda s: {k: s[k] for k in KEEP if k in s}  # noqa: E731
    assert all(pick(old[a]) == pick(again[a]) for a in arms), f'{folder}: summary.json is not the count of its rows'
    rows = [r for _, full in parts.values() for r in full]
    unscored = len({r['id'] for r in rows if r.get('found') and r.get('fit') and r.get('hidden_kernel') is None})
    return {'tasks': cfg['tasks'], 'smoke_rows_per_arm': sum(len(s) for s, _ in parts.values()) // len(arms),
            'tasks_fitted_without_hidden_cases': unscored, 'recorded': {a: pick(old[a]) for a in arms}, 'corrected': {a: pick(new[a]) for a in arms}}


def adoption(sets, which):
    """the EXT-3 screen's proposed adoption rule: hidden-valid >= NEW + 3, wrong fits <= NEW's, losses <= wins / 3"""
    tot = collections.defaultdict(collections.Counter)
    for s in SCREEN:
        for a, c in sets[s][which].items():
            tot[a].update(hidden_valid=c['hidden_valid'], wrong_fit=c['wrong_fit'], wins=c['vs_NEW']['wins'], losses=c['vs_NEW']['losses'])
    n = tot['NEW']
    return {a: {**{k: t[k] for k in ('hidden_valid', 'wrong_fit', 'wins', 'losses')},
                'conditions': [t['hidden_valid'] >= n['hidden_valid'] + 3, t['wrong_fit'] <= n['wrong_fit'], t['losses'] <= t['wins'] / 3]}
            for a, t in tot.items() if a != 'NEW'} | {'NEW': {k: n[k] for k in ('hidden_valid', 'wrong_fit')}}


def main():
    build, dest = Path(sys.argv[1]), Path(sys.argv[2]); rep = {}
    with tempfile.TemporaryDirectory() as t:
        for name, root in (('p0', build / 'p0b/out/p0'), ('ext3bench', build / 'ext3bench/out/ext3bench')):
            (Path(t) / name).mkdir()
            rep[name] = {p.parent.name: recount(p.parent, Path(t) / name / p.parent.name) for p in sorted(root.glob('*/config.json'))}
        combined, verdict = P0.single_shot(Path(t) / 'p0')
    was = json.loads((build / 'p0b/out/p0/P0_SUMMARY.json').read_text(encoding='utf-8'))
    rep['p0_rule'] = {'recorded': {'combined': was['single_shot']['combined'], **was['single_shot_verdict']},
                      'corrected': {'combined': combined['combined'], **verdict}}
    rep['ext3bench_rule'] = {w: adoption(rep['ext3bench'], w) for w in ('recorded', 'corrected')}
    dest.write_text(json.dumps(rep, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({'p0_rule': rep['p0_rule'], 'ext3bench_rule': rep['ext3bench_rule']}, indent=1))


if __name__ == '__main__':
    main()
