"""LIB-RESTORE comparisons (PLAN.md, frozen with it). Ids, flags and counts only.

  python compare.py single OFF_DIR ON_DIR          bench_mode rows: identical except the clock?
  python compare.py gate   REF_DIR NEW_DIR STREAM  ONE-MEM run rows of one stream: identical except the clock?
  python compare.py life   REF_DIR NEW_DIR [LOGDIR] the 8 streams: changed rows, paired net by distinct task, restore log
"""
import collections
import json
import sys
from pathlib import Path

CLOCK = {'wall_s', 'cpu_s'}


def strip(r):
    r = {k: v for k, v in r.items() if k not in CLOCK}
    if isinstance(r.get('consolidation'), dict):
        r['consolidation'] = {k: v for k, v in r['consolidation'].items() if k not in CLOCK}
    return r


def bench_rows(d):
    return {(r.get('arm'), r['id']): strip(r) for f in sorted(Path(d).glob('rows-w*.jsonl'))
            for r in (json.loads(l) for l in open(f, encoding='utf-8') if l.strip())}


def stream_rows(d, stream):
    p = Path(d) / f'ONE__{stream.replace(":", "_")}.jsonl'
    return [strip(json.loads(l)) for l in open(p, encoding='utf-8') if l.strip()]


def single(off, on):
    a, b = bench_rows(off), bench_rows(on)
    diff = sorted(k[1] for k in set(a) | set(b) if a.get(k) != b.get(k))
    return {'rows_off': len(a), 'rows_on': len(b), 'differing': len(diff), 'differing_ids': diff[:50], 'identical': not diff and len(a) == len(b)}


def gate(ref, new, stream):
    a, b = stream_rows(ref, stream), stream_rows(new, stream)
    bad = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    return {'stream': stream, 'rows_ref': len(a), 'rows_new': len(b), 'differing': len(bad) + abs(len(a) - len(b)),
            'first_differing_row': bad[0] if bad else None, 'identical': not bad and len(a) == len(b)}


def life(ref, new, logdir=None):
    changed = 0; total = 0
    per = collections.defaultdict(lambda: [0, 0, 0, 0])        # task -> [right ref, right new, wrong ref, wrong new]
    for f in sorted(Path(ref).glob('ONE__*.jsonl')):
        stream = f.stem[len('ONE__'):]
        a = [strip(json.loads(l)) for l in open(f, encoding='utf-8') if l.strip()]
        g = Path(new) / f.name
        b = [strip(json.loads(l)) for l in open(g, encoding='utf-8') if l.strip()] if g.exists() else []
        for x, y in zip(a, b):
            if x.get('kind') != 'solve':
                continue
            total += 1; changed += x != y
            t = per[x['task_id']]
            t[0] += bool(x.get('hidden_ok')); t[1] += bool(y.get('hidden_ok'))
            t[2] += bool(x.get('visible_fit') and not x.get('hidden_ok')); t[3] += bool(y.get('visible_fit') and not y.get('hidden_ok'))
    wins = sum(1 for t in per.values() if t[1] > t[0]); losses = sum(1 for t in per.values() if t[1] < t[0])
    extra_wrong = sum(1 for t in per.values() if t[3] > t[2]) - sum(1 for t in per.values() if t[3] < t[2])
    out = {'solve_rows': total, 'changed_rows': changed, 'tasks': len(per), 'wins': wins, 'losses': losses,
           'extra_wrong_tasks': extra_wrong, 'net': wins - losses - 2 * extra_wrong}
    if logdir and Path(logdir).exists():
        lines = [json.loads(l) for f in Path(logdir).glob('lib_restore_*.jsonl') for l in open(f, encoding='utf-8') if l.strip()]
        out['installs_with_restore_entries'] = len(lines); out['restore_entries_installed'] = sum(x['special_entries'] for x in lines)
    return out


def main(argv):
    cmd = argv[0]
    r = {'single': lambda: single(argv[1], argv[2]), 'gate': lambda: gate(argv[1], argv[2], argv[3]),
         'life': lambda: life(argv[1], argv[2], argv[3] if len(argv) > 3 else None)}[cmd]()
    print(json.dumps(r))
    return 0 if r.get('identical', True) else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
