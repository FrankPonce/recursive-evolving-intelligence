"""EXT-3 split of BIG-bench list_functions into development / training / evaluation (2026-12-20).

Three disjoint parts, decided by salted SHA-256 only (no content is looked at to choose):
  development  the compatibility audit's split: SHA-256("EXT3-dev-v1|list_functions|<id>") in the lowest 20 %
               (61 sub-tasks; the dev pilot used these), plus any FORCED-DEV ids (the paper session's exclusions:
               c001 and the sub-tasks whose functions appear among the README's worked examples; pass them with
               --force-dev, the implementer does not read the README)
  training     of the rest, the TRAIN_N lowest SHA-256("EXT3-train-v1|<id>"): material REI may learn from before the
               benchmark (the pre-learned library), never evaluated
  evaluation   everything else: evaluation-only, run once after the freeze
Writes the id lists (ids only) to OUT/lf_split.json and the training tasks in REI format (visible 8 / hidden rest, the
same conversion as compat_audit) to OUT/lf_train.jsonl (outside git). Prints counts only.

    python -I experiments/EXT-3/lf_split.py --data D:/Repos/rei-build/ext3-data --out D:/Repos/rei-build/ext3-data-converted \
        [--train-n 89] [--force-dev c001,...]
"""
import argparse
import hashlib
import json
from pathlib import Path


def h(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:12], 16) / float(16 ** 12)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--train-n', type=int, default=89); ap.add_argument('--force-dev', default='c001')
    a = ap.parse_args(argv)
    root = Path(a.data) / 'list_functions'
    ids = sorted(p.name for p in root.glob('c[0-9][0-9][0-9]') if (p / 'task.json').exists())
    forced = {x for x in a.force_dev.split(',') if x}
    dev = sorted(i for i in ids if h(f'EXT3-dev-v1|list_functions|{i}') < 0.2 or i in forced)
    rest = sorted(set(ids) - set(dev), key=lambda i: h(f'EXT3-train-v1|{i}'))
    train = sorted(rest[:a.train_n]); evl = sorted(rest[a.train_n:])
    assert not (set(dev) & set(train)) and not (set(dev) & set(evl)) and not (set(train) & set(evl))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / 'lf_split.json').write_text(json.dumps({'salts': ['EXT3-dev-v1', 'EXT3-train-v1'], 'forced_dev': sorted(forced),
                                                   'development': dev, 'training': train, 'evaluation': evl}, indent=1), encoding='utf-8')
    n = 0
    with open(out / 'lf_train.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        for i in train:
            t = json.loads((root / i / 'task.json').read_text(encoding='utf-8'))
            cases = []
            for ex in t.get('examples', []):
                tgt = ex['target'] if isinstance(ex['target'], str) else ex['target'][0]
                cases.append({'input': json.loads(ex['input']), 'output': json.loads(tgt)})
            nvis = min(8, max(1, len(cases) // 4))
            fh.write(json.dumps({'id': f'list_functions/{i}', 'cases': cases[:nvis], 'hidden': cases[nvis:]}) + '\n'); n += 1
    print(json.dumps({'total': len(ids), 'development': len(dev), 'training': len(train), 'evaluation': len(evl),
                      'forced_dev': len(forced), 'training_tasks_written': n}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
