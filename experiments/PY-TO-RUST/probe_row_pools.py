"""Can the Rust pool builder that already exists make typed.row_pools?      python probe_row_pools.py      (probe only: nothing is installed)

Compares pools (programs, levels, order) and seconds, for the plain tables, under strict-v1 as decompose uses them, and with a named library operator."""
import contextlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from rei import backend, bench, solver  # noqa: E402
backend.apply('native3')
import rei_native  # noqa: E402
from rei import native_enum as NE  # noqa: E402
from exnihilo import cosmos, folds, numeric, pulsar, strict, typed  # noqa: E402


def native(cap, max_ops=3):
    ne = rei_native.Enumerator(cosmos.OPS, {}, typed.sample_rows(), {}, python_only=NE.python_only(), strict=NE._strict_on())
    items = ne.run_capped(cap, max_ops)
    return {('list', f): [(q, lvl) for q, lvl, k in items if lvl >= 1 and k == f] for f in ('list', 'number', 'bool')}


def compare(name):
    typed._ROW_POOLS.clear(); t = time.perf_counter(); a = typed.row_pools(); ta = time.perf_counter() - t
    t = time.perf_counter(); b = native(max(pulsar.POOL['cap'], 1500)); tb = time.perf_counter() - t
    same = {k: json.dumps(a[k]) == json.dumps(b[k]) for k in a}
    print(f'{name}: equal {same}, sizes {[len(v) for v in a.values()]} and {[len(v) for v in b.values()]}, Python {ta:.3f} s, Rust {tb:.3f} s'); return all(same.values())


with solver.language(), solver.ab_ctx():
    bench.require_language(); pulsar.profile('accelerated'); ok = [compare('plain')]
    cosmos.OPS['d_lprobe'] = (('list',), 'list', lambda x, e=['d_tail', ['reverse', ['input']]]: cosmos.execute(e, x, {}))
    with contextlib.ExitStack() as st:
        for c in (folds.installed(), numeric.installed(), typed.installed(), strict.installed('strict-v1')): st.enter_context(c)
        ok.append(compare('strict-v1, folds, numeric, typed, one named operator'))
    cosmos.OPS.pop('d_lprobe')
sys.exit(0 if all(ok) else 1)
