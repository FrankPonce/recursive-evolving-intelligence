"""TEACH pipeline steps other than solving (experiments/TEACH/PREREG.md).

  gen      generated teaching tasks, with evaluation-visible exclusion:
             python -I experiments/TEACH/pipeline.py gen OUT/tasks.jsonl --per-family 30 --seed 0 \
                 --dev 'data/dev/S*-io.json' --dev data/ext3/dev_native_all.jsonl --dev 'experiments/SM-0/dev/SM0-*-io.json'
  distill  verified teaching solutions (teach_solve rows; optional DREAM-1 batches) -> TEACH store:
             python -I experiments/TEACH/pipeline.py distill OUT/store.json --rows OUT/solve --dream BATCH_DIR --dev ...
Only VISIBLE cases of evaluation material are read (for the exclusion filter).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE))


def _git():
    try:
        return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:  # noqa: BLE001
        return None


def cmd_gen(a):
    import families as F
    dev = F.load_dev_visible(a.dev)
    if a.dev and not dev:
        sys.exit('no evaluation visible cases found for the exclusion filter: refusing to generate unfiltered material')
    tasks = F.generate(a.per_family, a.seed)
    keep, dropped = F.exclude_dev(tasks, dev)
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='') as f:
        for t in keep:
            f.write(json.dumps(t) + '\n')
    rep = {'generated': len(tasks), 'kept': len(keep), 'excluded_dev_match': len(dropped), 'dev_visible_tasks': len(dev),
           'families': len({t['family'] for t in keep}), 'excluded_by_family': {}}
    for t in dropped:
        rep['excluded_by_family'][t['family']] = rep['excluded_by_family'].get(t['family'], 0) + 1
    with open(str(out) + '.report.json', 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(rep, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: rep[k] for k in ('generated', 'kept', 'excluded_dev_match', 'dev_visible_tasks', 'families')}))


def _fits_dev(program, dev, replay):
    """Does a program reproduce all visible outputs of any evaluation task? (dream programs: same exclusion)"""
    from exnihilo.cosmos import dump
    for cases in dev:
        if not cases or not all(isinstance(c['input'], list) for c in cases):
            continue
        if all(replay.run(program, c['input'])[0] == 'ok' and dump(replay.run(program, c['input'])[1]) == dump(c['output'])
               for c in cases):
            return True
    return False


def cmd_distill(a):
    import families as F
    from rei import replay, teach
    dev = F.load_dev_visible(a.dev)
    items, stats = [], {'rows': 0, 'fit': 0, 'hidden_valid': 0, 'dream': 0, 'dream_dev_match': 0, 'bad_rows': 0}
    tasks = {}
    for l in open(a.tasks, encoding='utf-8'):
        if l.strip():
            t = json.loads(l); tasks[t['id']] = t
    for f in sorted(Path(a.rows).glob('rows-w*.jsonl')):
        for l in open(f, encoding='utf-8'):
            if not l.strip():
                continue
            try:
                r = json.loads(l)
            except ValueError:                                        # a row cut off when a run was stopped
                stats['bad_rows'] = stats.get('bad_rows', 0) + 1; continue
            stats['rows'] += 1
            stats['fit'] += bool(r.get('fit'))
            if r.get('fit') and r.get('hidden_valid'):                # verified on the generated hidden cases
                stats['hidden_valid'] += 1
                items.append({'program': r['program'], 'cases': tasks[r['id']]['cases'], 'family': r['family'],
                              'source': f"teach-solve:{r['budget']}"})
    for b in a.dream or []:
        with replay._language():
            for rec in replay.read_records(b, kinds=('replay', 'dream')):
                if rec['deps']:
                    continue                                          # library calls: not executable in a fresh REI
                if _fits_dev(rec['program'], dev, replay):
                    stats['dream_dev_match'] += 1; continue
                stats['dream'] += 1
                items.append({'program': rec['program'], 'cases': rec['examples'], 'family': 'dream1',
                              'source': f"dream1:{rec['kind']}"})
    prov = {'profile': 'autonomous', 'git': _git(), 'tasks': str(a.tasks), 'rows': str(a.rows), 'dream': a.dream or [],
            'seed': a.seed, 'stats': stats}
    store = teach.distill(items, n_entries=a.entries, provenance=prov, seed=a.seed)
    sha = teach.save(store, a.out)
    print(json.dumps({'store': a.out, 'sha256': sha, **store['counts'], **stats}))


def main(argv=None):
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    g = sub.add_parser('gen'); g.add_argument('out'); g.add_argument('--per-family', type=int, default=30)
    g.add_argument('--seed', type=int, default=0); g.add_argument('--dev', action='append', default=[])
    d = sub.add_parser('distill'); d.add_argument('out'); d.add_argument('--rows', required=True)
    d.add_argument('--tasks', required=True); d.add_argument('--dream', action='append')
    d.add_argument('--dev', action='append', default=[]); d.add_argument('--entries', type=int, default=64)
    d.add_argument('--seed', type=int, default=0)
    a = ap.parse_args(argv)
    {'gen': cmd_gen, 'distill': cmd_distill}[a.cmd](a)


if __name__ == '__main__':
    main()
