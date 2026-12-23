"""SEQ-MEM: memory of REI's forward search on long sequences under seq-8192 (input for the compact-storage decision).

    python -I experiments/SEQ-MEM/mem_seq.py OUT.jsonl [--lengths 8,64,256,1024,4096,8192] [--secs 3] [--inputs 3]
           [--engines native,python]

Each (engine, length) runs in a FRESH subprocess: one unsolvable task with `--inputs` random integer lists of that length,
the bidir stage's forward enumerator (native: rei.native_enum.NativeEnumerator, Python: exnihilo.search.Enumerator with
PULSAR's cache) inside REI's search context, run for `--secs` seconds. Reported per run: kept entries, generated, the
native cache's deep heap bytes (rei_native.Enumerator.cache_bytes: values, per-entry vectors) and bytes per kept entry
and per cached element, process RSS before / after / peak (Linux /proc; psutil elsewhere), wall seconds.
"""
import json, os, random, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

CHILD = r'''
import json, os, random, sys, time
sys.path.insert(0, {root!r})
def rss():
    try:
        d = dict(l.split(':', 1) for l in open('/proc/self/status') if ':' in l)
        kb = lambda k: int(d[k].split()[0]) / 1024
        return round(kb('VmRSS'), 1), round(kb('VmHWM'), 1)
    except OSError:
        try:
            import psutil; m = psutil.Process().memory_info()
            return round(m.rss / 2 ** 20, 1), round(getattr(m, 'peak_wset', m.rss) / 2 ** 20, 1)
        except ImportError:
            return None, None
from rei import solver  # noqa: F401  (REI's defaults: seq-8192 unless REI_LIMITS says otherwise)
from rei import backend, bench, limits
backend.apply('native3' if {engine!r} == 'native' else 'python')   # as Rei() does: clean-state capture before any context
from rei.native_enum import NativeEnumerator
from exnihilo import search
engine, L, secs, k = {engine!r}, {L}, {secs}, {k}
rng = random.Random(L)
xs = [[rng.randint(-50, 50) for _ in range(L)] for _ in range(k)]
with bench._search_contexts():
    warm = (NativeEnumerator if engine == 'native' else search.Enumerator)({{'t': {{'train': [[1, 2, 3]], 'probe': [[1, 2, 3]]}}}}); warm.run(0.0); warm.run(0.2)
    r0 = rss(); t0 = time.perf_counter()
    e = (NativeEnumerator if engine == 'native' else search.Enumerator)({{'t': {{'train': xs, 'probe': xs}}}}); e.run(0.0); lvl = e.run(secs)
    wall = time.perf_counter() - t0; r1 = rss()
    row = {{'engine': engine, 'length': L, 'inputs': k, 'secs': secs, 'profile': limits.active(), 'levels_done': lvl, 'wall_s': round(wall, 2),
           'rss_before_mb': r0[0], 'rss_after_mb': r1[0], 'rss_peak_mb': r1[1]}}
    if engine == 'native':
        kept, vals, b, vsize = e._ne.cache_bytes()
        row.update(kept=kept, values=vals, cache_mb=round(b / 2 ** 20, 2), bytes_per_entry=round(b / max(kept, 1)),
                   bytes_per_element=round(b / max(1, vals * L), 1), size_of_V=vsize, generated=e._ne.n)
    else:
        row.update(kept=len(e._vc['t']), generated=e.n)
print(json.dumps(row))
'''


def main():
    a = sys.argv[1:]; out = Path(a[0])
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    lengths = [int(x) for x in opt('--lengths', '8,64,256,1024,4096,8192').split(',')]
    secs, k = float(opt('--secs', 3)), int(opt('--inputs', 3))
    engines = opt('--engines', 'native,python').split(',')
    with open(out, 'a', encoding='utf-8') as f:
        for engine in engines:
            for L in lengths:
                code = CHILD.format(root=str(ROOT), engine=engine, L=L, secs=secs, k=k)
                p = subprocess.run([sys.executable, '-I', '-c', code], capture_output=True, text=True, timeout=3600)
                line = p.stdout.strip().splitlines()[-1] if p.returncode == 0 and p.stdout.strip() else json.dumps(
                    {'engine': engine, 'length': L, 'error': p.stderr[-800:]})
                print(line, flush=True); f.write(line + '\n')


if __name__ == '__main__':
    main()
