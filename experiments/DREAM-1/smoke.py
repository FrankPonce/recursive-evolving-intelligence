"""DREAM-1 local smoke: one small batch from REI's living lineage HEAD (read-only; never committed)."""
import argparse, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', default='lineage', help="'lineage' (REI's living lineage, read-only) or a pickle path")
    ap.add_argument('--dreams', type=int, default=300)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--depth3', action='store_true')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    from rei import replay
    from rei.solver import Rei, LIVING
    rei = Rei(persistent=True, lineage=str(LIVING)) if a.source == 'lineage' else replay.load_rei(a.source)
    cfg = replay.Config(seed=a.seed, dreams=a.dreams, depth3=a.depth3)
    t = time.perf_counter()
    man = replay.generate(rei, cfg=cfg, out_dir=a.out, force=True, note=f'smoke source={a.source}')
    print(json.dumps({k: man[k] for k in ('batch', 'sources', 'library', 'records', 'by_kind', 'families', 'rejects',
                                          'work', 'wall_seconds', 'path')}, indent=1))


if __name__ == '__main__':
    main()
