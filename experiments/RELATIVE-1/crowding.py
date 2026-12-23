"""RELATIVE-1 crowding report (RULE.md, "reported with the verdict"; decides nothing). With the switch on, how much charged
work do relative candidates take on tasks where deduce returned no relative answer? One process, one solve per task in
its own exam, work budget, single-shot default. Totals only.

    REI_RELATIVE=1 python -I crowding.py OUT.json --secs 10 --sets 'dev592|io|DIR|GLOB;dev83|jsonl|FILE;sm55|io|DIR|GLOB' [--limit N]

Reads rei.deduce.RELATIVE_STATS ({'tries', 'units', 'answers'}, cumulative; the build provides it).
"""
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def load_sets(spec):
    out = {}
    for part in spec.split(';'):
        f = part.split('|'); tasks = []
        if f[1] == 'io':
            for p in sorted(Path(f[2]).glob(f[3])):
                tasks += [t['cases'] for t in json.loads(p.read_text(encoding='utf-8'))['tasks']]
        else:
            tasks = [json.loads(l)['cases'] for l in Path(f[2]).read_text(encoding='utf-8').splitlines() if l.strip()]
        out[f[0]] = tasks
    return out


def main():
    out = Path(sys.argv[1]); secs = float(opt('--secs', 10)); limit = int(opt('--limit', 0))
    from rei import backend
    from rei.solver import Rei, language
    import rei.work as W
    from rei import deduce as D
    backend.apply_default()
    rei = Rei(mode='single-shot')
    res = {'switch on': bool(getattr(D, 'RELATIVE', False)), 'counter present': hasattr(D, 'RELATIVE_STATS'), 'secs': secs}
    stats = lambda: dict(getattr(D, 'RELATIVE_STATS', {}) or {})   # noqa: E731
    with language():
        for name, tasks in load_sets(opt('--sets')).items():
            tot = {'tasks': 0, 'solved (a program was returned)': 0, 'deduce returned a relative answer': 0, 'tries': 0,
                   'units, all charged work': 0, 'units, relative candidates': 0, 'units, relative candidates on tasks without a relative answer': 0,
                   'errors': 0}
            shares = []
            for cases in (tasks[:limit] if limit else tasks):
                s0 = stats(); m = W.Meter()
                try:
                    with W.work_mode(m), rei.exam():
                        r = rei.solve({'cases': cases}, secs)
                except Exception:  # noqa: BLE001
                    tot['errors'] += 1; continue
                s1 = stats(); u = (m.solves[-1] if m.solves else {}).get('units') or m.units()
                du = s1.get('units', 0) - s0.get('units', 0); ans = s1.get('answers', 0) - s0.get('answers', 0)
                tot['tasks'] += 1; tot['solved (a program was returned)'] += r.get('program') is not None
                tot['deduce returned a relative answer'] += ans > 0; tot['tries'] += s1.get('tries', 0) - s0.get('tries', 0)
                tot['units, all charged work'] += u; tot['units, relative candidates'] += du
                if ans == 0:
                    tot['units, relative candidates on tasks without a relative answer'] += du
                    if u:
                        shares.append(du / u)
            a = tot['units, all charged work']
            tot['share of all charged work taken on tasks without a relative answer'] = round(
                tot['units, relative candidates on tasks without a relative answer'] / a, 5) if a else None
            tot['per task without a relative answer: median and largest share'] = [round(statistics.median(shares), 5), round(max(shares), 5)] if shares else None
            res[name] = tot
    text = json.dumps(res, indent=1); print(text); out.write_text(text + '\n', encoding='utf-8')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main()
