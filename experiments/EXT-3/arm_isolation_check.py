"""ARM-ISOLATION: compare the rows of two identical arms run together with those of the same arm run alone.

    python -I experiments/EXT-3/arm_isolation_check.py OUT      (OUT/<set>_twin and OUT/<set>_single from bench_mode)
    ... OUT --smoke      an unused work bank is not a failure

Every field must match except the arm label and the machine's own readings. Exit status 1 on any differing row, any missing
row, any error row, or if no solve of a run used the work bank (then the run could not have shown a leak).
"""
import json
import sys
from pathlib import Path

ARM = 'NEW+ALL+M2r+W2'
MACHINE = ('arm', 'wall_s', 'cpu_s', 'rss_peak_mb')


def rows(d, arm):
    out = {}
    for f in sorted(Path(d).glob('rows-w*.jsonl')):
        for l in open(f, encoding='utf-8'):
            r = json.loads(l)
            if r['arm'] == arm:
                if r['id'] in out: raise SystemExit(f'{d}: {r["id"]} appears twice in arm {arm} (an old run in the same folder?)')
                out[r['id']] = r
    return out


def main(out, smoke=False, sets=('sm55', 'dev83')):
    rep, bad = {}, 0
    for s in sets:
        one = rows(f'{out}/{s}_single', ARM); a = rows(f'{out}/{s}_twin', ARM); b = rows(f'{out}/{s}_twin', ARM + '@2')
        rep[s] = {'tasks': len(one), 'solves_with_a_bonus': sum((r.get('meta1_bank') or {}).get('bonus', 0) > 0 for r in one.values()),
                  'errors': sum('error' in r for x in (one, a, b) for r in x.values()),
                  'hidden_valid_single_first_second': [sum(bool(r.get('hidden_kernel')) for r in x.values()) for x in (one, a, b)]}
        bad += rep[s]['errors'] + (not one)
        for name, x, y in (('first_vs_single', a, one), ('second_vs_single', b, one), ('first_vs_second', a, b)):
            diff = {}
            for k in sorted(set(x) | set(y)):
                if k not in x or k not in y: diff[k] = ['missing']; continue
                f = [g for g in sorted(set(x[k]) | set(y[k])) if g not in MACHINE and x[k].get(g) != y[k].get(g)]
                if f: diff[k] = f
            rep[s][name] = {'differing_rows': len(diff), 'fields': dict(list(diff.items())[:20])}; bad += len(diff)
    used = any(v['solves_with_a_bonus'] for v in rep.values())
    rep['verdict'] = 'OK: 0 differing rows' if not bad and used else 'NOT SHOWN: the bank was never used' if not bad else 'DIFFERS'
    text = json.dumps(rep, indent=1)
    Path(out, 'ARM_ISOLATION_SUMMARY.json').write_text(text + '\n', encoding='utf-8'); print(text)
    return 1 if bad or not (used or smoke) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], '--smoke' in sys.argv[2:]))
