"""NATIVE-CORE: microseconds per call in Python and in Rust on made-up values. For information, decides nothing."""
import sys
import timeit
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rei import native_enum, native_meter, native_run, solver, value_pool, work  # noqa: E402
from exnihilo import cosmos  # noqa: E402

rn = native_enum.rei_native


def us(f, n=20000):
    return min(timeit.repeat(f, number=n, repeat=5)) / n * 1e6


LISTS = [[3, 1, 2], [5, 4, 9, 9], [7, 2]]
TARGETS = [[3, 1, 2, 3], [5, 4], [9]]
for name, x in (('number', 7), ('short list', LISTS[0]), ('list of 40 numbers', list(range(40))), ('program', ['concat', ['d_snoc', ['d_tail', ['input']], ['d_head', ['input']]], ['input']])):
    a, b = us(lambda: cosmos.dump_python(x)), us(lambda: cosmos.dump(x)); print(f'dump, {name}: Python {a:.2f}, now {b:.2f} us, {1 - b / a:.0%} less')
a, b = us(lambda: bytes(value_pool.props_py(v, t) for v, t in zip(LISTS, TARGETS))), us(lambda: rn.prop_bytes(LISTS, TARGETS))
print(f'property bytes, 3 cases: Python with dump in Rust {a:.2f}, Rust {b:.2f} us')
times = []
for install in (native_meter.uninstall, lambda: native_meter.install(rn)):
    install(); m = work.Meter(); m.limit = 10 ** 17
    times.append((us(lambda: m.charge('executions')), us(m.units), us(m.seconds)))
for name, a, b in zip(('charge under a limit', 'units', 'seconds'), *times): print(f'meter, {name}: Python {a:.2f}, Rust {b:.2f} us, {1 - b / a:.0%} less')
p = ['concat', ['d_snoc', ['d_tail', ['input']], ['d_head', ['input']]], ['input']]; cases = [{'input': x, 'output': x[1:] + x[:1] + x} for x in LISTS]; times = []
solver.Rei()
for mode in ('python', 'native'):
    native_run.MODE = mode; native_run.install(rn); native_meter.install(rn)
    with solver.language(), solver.ab_ctx(), work.work_mode(work.Meter()):
        f = cosmos.execute; f(p, LISTS[0], {}); assert native_run.fits(f, p, cases)
        times.append([us(g, 5000) for g in (lambda: f(p, LISTS[0], {}), lambda: native_run.run_all(f, p, LISTS), lambda: native_run.fits(f, p, cases), lambda: native_run.first_fit(f, [['input']] * 100, cases))])
for name, a, b in zip(('one execute', 'one program on 3 inputs', 'fits, 3 cases', 'scan of 100 programs'), *times): print(f'{name}: one call per input {a:.2f}, 2c {b:.2f} us, {1 - b / a:.0%} less')
