"""ONE REI summary (PLAN.md, frozen rule).

    python -I experiments/ONE-REI/summary.py RESULTS_DIR BENCH_REF_DIR
RESULTS_DIR: run.py's rows (rows-<family>-<arm>.jsonl). BENCH_REF_DIR: bench_mode rows of today's default single-shot
arm (NEW+ALL+M2r+W2) on the same dev592 tasks, for the identity gate (learning OFF must reproduce them exactly).
"""
import glob
import json
import sys
from pathlib import Path

FIELDS = ('found', 'fit', 'hidden_kernel', 'program', 'units')


def rows(pattern):
    R = {}
    for f in glob.glob(pattern):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                R[r['id']] = r
    return R


def hv(r):
    return int(bool(r.get('hidden_kernel')))


def wrong(r):
    return int(r.get('fit') is True and r.get('hidden_kernel') is False)


def main():
    root, ref = Path(sys.argv[1]), Path(sys.argv[2])
    OFF, ON = rows(str(root / 'rows-*-OFF.jsonl')), rows(str(root / 'rows-*-ON.jsonl'))
    B = {i: r for i, r in rows(str(ref / 'rows-*.jsonl')).items() if r.get('arm') == 'NEW+ALL+M2r+W2'}
    rep = {}
    diffs = [{'task': i, 'fields': [k for k in FIELDS if OFF[i].get(k) != B[i].get(k)]} for i in OFF if i in B
             and any(OFF[i].get(k) != B[i].get(k) for k in FIELDS)]
    rep['identity: OFF vs bench_mode default'] = {'compared': sum(1 for i in OFF if i in B), 'missing in reference': sum(1 for i in OFF if i not in B),
                                                  'differing': len(diffs), 'first differences': diffs[:10]}
    rep['OFF on all dev592 tasks (hidden-valid, wrong); scoreboard of record at main ee8d0e9: 182 / 2'] = [
        sum(hv(r) for r in OFF.values()), sum(wrong(r) for r in OFF.values()), len(OFF)]
    scored = [i for i in OFF if OFF[i]['level'] in (2, 3) and i in ON]
    for name, R in (('OFF', OFF), ('ON', ON)):
        rep[f'{name} L2+L3'] = {'tasks': len(scored), 'hidden_valid': sum(hv(R[i]) for i in scored), 'wrong': sum(wrong(R[i]) for i in scored),
                                'units': sum(R[i].get('units') or 0 for i in scored),
                                'units outside solves (eligibility checks)': sum(R[i].get('units_outside_solves') or 0 for i in scored)}
    fams = sorted({OFF[i]['family'] for i in scored})
    rep['per family (OFF, ON hidden-valid on L2+L3)'] = {f: [sum(hv(OFF[i]) for i in scored if OFF[i]['family'] == f),
                                                           sum(hv(ON[i]) for i in scored if ON[i]['family'] == f)] for f in fams}
    rep['all levels (OFF, ON hidden-valid)'] = {str(lv): [sum(hv(OFF[i]) for i in OFF if OFF[i]['level'] == lv and i in ON),
                                                          sum(hv(ON[i]) for i in ON if ON[i]['level'] == lv)] for lv in (0, 1, 2, 3, 'control')}
    gains = [i for i in scored if hv(ON[i]) > hv(OFF[i])]; losses = [i for i in scored if hv(ON[i]) < hv(OFF[i])]
    rec = lambda i: {'task': i, 'offered': len((ON[i].get('onerei') or {}).get('offered') or []), 'used': (ON[i].get('onerei') or {}).get('used'),
                     'used_levels': (ON[i].get('onerei') or {}).get('used_levels'), 'via': ON[i].get('via'), 'off_via': OFF[i].get('via')}
    rep['gains'] = [rec(i) for i in gains]; rep['losses'] = [rec(i) for i in losses]
    used = [i for i in ON if (ON[i].get('onerei') or {}).get('used')]
    rep['trace: ON solves that used a stored entry'] = {
        'solves': len(used), 'hidden-valid': sum(hv(ON[i]) for i in used), 'wrong': sum(wrong(ON[i]) for i in used),
        'by level of the entry': {str(lv): sum(1 for i in used if lv in ON[i]['onerei']['used_levels']) for lv in (0, 1, 2, 3)},
        'on L2+L3': sum(1 for i in used if ON[i]['level'] in (2, 3))}
    off_ = [len((ON[i].get('onerei') or {}).get('offered') or []) for i in ON]
    rep['offered vs used (ON)'] = {'solves offered any entry': sum(1 for x in off_ if x), 'entries offered (total)': sum(off_),
                                   'solves that used one': len(used),
                                   'entries used (total)': sum(len(ON[i]['onerei']['used']) for i in used),
                                   'used by kind': {k: sum(1 for i in used if k in (ON[i]['onerei'].get('used_kinds') or [])) for k in ('whole', 'subtree')}}
    rc = [ON[i].get('onerei') or {} for i in ON]
    rc = [r for r in rc if r.get('eligible')]
    rep['grouping and cap (ON solves with eligible entries)'] = {
        'solves': len(rc), 'eligible entries (total)': sum(r['eligible'] for r in rc), 'distinct groups (total)': sum(r['groups'] for r in rc),
        'solves where the cap cut groups off': sum(1 for r in rc if r.get('cut')), 'groups cut off (total)': sum(r.get('cut', 0) for r in rc)}
    per_level = {}
    for f in glob.glob(str(root / 'consolidations-*-ON.jsonl')):
        for l in open(f, encoding='utf-8'):
            c = json.loads(l)
            if c.get('final'):
                for n, it in (c.get('items') or {}).items():
                    k = (str(it['level']), it.get('kind', 'subtree')); per_level[k] = per_level.get(k, 0) + 1
    rep['entries stored per level and kind (ON, all families)'] = {f'L{lv} {k}': v for (lv, k), v in sorted(per_level.items())}
    rep['beside the rule, not deciding: L0 / L1 / controls (OFF, ON)'] = {k: rep['all levels (OFF, ON hidden-valid)'][k] for k in ('0', '1', 'control')}
    d_hv = rep['ON L2+L3']['hidden_valid'] - rep['OFF L2+L3']['hidden_valid']
    d_wr = rep['ON L2+L3']['wrong'] - rep['OFF L2+L3']['wrong']
    rep['rule'] = {'0 identity: learning OFF reproduces bench_mode rows exactly': len(diffs) == 0 and rep['identity: OFF vs bench_mode default']['compared'] == len(OFF),
                   '1 ON - OFF hidden-valid on L2+L3 >= +20': d_hv >= 20,
                   '2 wrong fits on L2+L3 up by at most 5': d_wr <= 5}
    rep['ON - OFF (hidden-valid, wrong) on L2+L3'] = [d_hv, d_wr]
    failed = [k for k, v in rep['rule'].items() if not v]
    rep['verdict'] = 'PASS: learning ON beats OFF by the frozen margin' if not failed else 'FAIL: ' + '; '.join(failed)
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
