"""NATIVE-CORE 2b: the work meter's arithmetic in Rust (native/rei_native/src/meter.rs).

work.Meter stays the reference. While this is installed, `work.Meter()` makes a Fast meter: a subclass whose charge, units, check
and seconds run in Rust on the same counter dictionary; everything else is work.Meter's own code. A meter made before the native
build was loaded, or of a class derived from work.Meter, stays in Python. REI_METER, read at import: 'native' (default, while a
native build is in use), 'python', or 'check': every call is done in Python and compared with Rust on a copy; a difference is one
line in the file REI_METER_LOG, and each process writes its counts there at its end."""
from __future__ import annotations

import atexit
import os
import sys

from rei import work

MODE = os.environ.get('REI_METER', '') or ('python' if os.environ.get('REI_LEGACY_DEFAULTS', '') == '1' else 'native')      # the switch wins over the legacy one
if MODE not in ('native', 'python', 'check'):
    raise ValueError(f'REI_METER={MODE!r}: native, python or check')
LOG = os.environ.get('REI_METER_LOG', '')
COUNTS = {'calls': 0, 'exhausted': 0, 'different': 0}      # 'check' only
_CLASSES = {}                                              # (Rust base class, mode) -> the Python class


def _log(text):
    if LOG:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(text + '\n')


def _fast(core):
    P = work.PLAIN_METER

    class Fast(core, P):
        _exhausted = work.WorkExhausted
        _charge_python, _check_python, _units_python, _seconds_python = P.charge, P.check, P.units, P.seconds
    return Fast


def _checked(fast):
    P = work.PLAIN_METER

    def outcome(f, *a):
        try:
            return 'returned', f(*a), None
        except BaseException as e:  # noqa: BLE001  (WorkExhausted is one; raised again below)
            return 'raised', (type(e), str(e)), e

    def both(name):
        python = getattr(P, name)

        def call(self, *a):
            twin = fast.__new__(fast); twin.c = dict(self.c); twin.units_rate = self.units_rate; twin.limit = self.limit; twin.defer = self.defer
            got = outcome(getattr(twin, name), *a); want = outcome(python, self, *a)
            COUNTS['calls'] += 1; COUNTS['exhausted'] += want[0] == 'raised'
            if got[:2] != want[:2] or type(got[1]) is not type(want[1]) or twin.c != self.c:
                COUNTS['different'] += 1; _log(f'DIFFERENT {name}{a!r:.200} native={got[:2]!r:.300} python={want[:2]!r:.300} counters={twin.c!r:.600} {self.c!r:.600}')
            if want[2] is not None:
                raise want[2]
            return want[1]
        call.__name__ = name
        return call
    return type('Checked', (P,), {n: both(n) for n in work.ACCOUNTING_METHODS})


def install(rn):
    """New meters as MODE says. A build from before 2b leaves Python in place, with one warning."""
    if MODE == 'python':
        uninstall(); return
    core = getattr(rn, 'MeterCore', None)
    if core is None or work.SCALE != 10 ** 11:
        uninstall()
        if not getattr(install, 'warned', False):
            install.warned = True; print('WARNING: the work meter runs in Python: rei_native has no MeterCore, build it again', file=sys.stderr, flush=True)
        return
    if (core, MODE) not in _CLASSES:
        if (core, 'native') not in _CLASSES:
            _CLASSES[core, 'native'] = fast = _fast(core); work.OWN_METERS.append(fast)
        fast = _CLASSES[core, 'native']
        if MODE == 'check':
            _CLASSES[core, 'check'] = c = _checked(fast); work.OWN_METERS.append(c)
    work.NEW_METER[0] = _CLASSES[core, MODE]


def uninstall():
    work.NEW_METER[0] = None


if MODE == 'check':
    atexit.register(lambda: _log('counts ' + ' '.join(f'{k}={v}' for k, v in COUNTS.items())))
