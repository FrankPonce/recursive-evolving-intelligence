"""EDEN-1 P1: REI's persistent life in the original Ex Nihilo world, headless (no viewer). Development.

    py -3.12 -I experiments/EDEN-1/live.py LINEAGE_DIR [--acts 500] [--cpu 0.25] [--fresh] [--seed 1]
Resumes the canonical lineage from its newest intact checkpoint unless --fresh; checkpoints every 50 acts; one writer.
The owner page (tools/eden_ui.py) runs the same life with a viewer.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from eden.planet.adapter import PlanetEnv  # noqa: E402
from rei import checkpoint, inhabit, lifecycle  # noqa: E402


def main():
    d = sys.argv[1]; arg = lambda k, v: type(v)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else v  # noqa: E731
    store = checkpoint.Store(d)
    if '--fresh' in sys.argv or store.load('canonical') is None:
        life = lifecycle.Life.start(store, 'canonical', PlanetEnv(seed=arg('--seed', 1)), inhabit.Mind())
    else:
        life = lifecycle.Life.resume(store, 'canonical', PlanetEnv, inhabit.Mind)
    try:
        life.run(acts=arg('--acts', 500), cpu=arg('--cpu', 0.25))
    finally:
        life.close()
    print(life.status())


if __name__ == '__main__':
    main()
