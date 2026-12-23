"""AB-2 development: enumeration depth and candidates in a fixed time, reference vs PULSAR 'accelerated' profile."""
import random, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import deduce as D  # noqa: E402
from exnihilo import pulsar  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import HIGHER_OPS, higher_installed  # noqa: E402
import libenum  # noqa: E402

if __name__ == '__main__':
    rng = random.Random(0); xs = [[rng.randrange(100) for _ in range(rng.randint(3, 9))] for _ in range(8)]
    for prof in ('reference', 'accelerated'):
        pulsar.profile(prof)
        with installed(D.A5), higher_installed(HIGHER_OPS):
            e = libenum.Enumerator({'t': {'train': xs, 'probe': xs}}, []); e.run(0.0); t0 = time.time(); lv = e.run(float(sys.argv[1]))
            print(prof, 'levels done', lv, 'trials', len(e.trials), 'secs', round(time.time() - t0, 1), flush=True)
