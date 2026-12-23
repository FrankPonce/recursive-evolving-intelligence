"""NATIVE-CORE 2a: cosmos.dump and NEURO-C2's property bytes written in Rust (native/rei_native/src/text.rs).

Both are pure functions with the same result in either language, uncharged in both. Rust returns None for anything unusual and
Python does that case itself, with its own result or error. REI_TEXT, read at import: 'native' (default, while a native build is
in use), 'python', or 'check': both, compared at every call, Python's result used; a difference is one line in the file
REI_TEXT_LOG, and each process writes its counts there at its end."""
from __future__ import annotations

import atexit
import os
import sys

from rei import engine  # noqa: F401
from exnihilo import cosmos

MODE = os.environ.get('REI_TEXT', '') or ('python' if os.environ.get('REI_LEGACY_DEFAULTS', '') == '1' else 'native')      # the switch wins over the legacy one
if MODE not in ('native', 'python', 'check'):
    raise ValueError(f'REI_TEXT={MODE!r}: native, python or check')
LOG = os.environ.get('REI_TEXT_LOG', '')
PROP_BYTES = None                                      # neuro_c2.Pool.add reads it at each call
COUNTS = {'dump': 0, 'dump_left_to_python': 0, 'props': 0, 'props_left_to_python': 0, 'different': 0}   # 'check' only


def _log(text):
    if LOG:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(text + '\n')


def _run(f, *a):
    try:
        return f(*a)
    except Exception as e:  # noqa: BLE001  (an error is a result here: compared, then raised again by the caller's Python path)
        return type(e), str(e)


def _compare(what, got, want, about):
    COUNTS[what] += 1
    if got is None:
        COUNTS[what + '_left_to_python'] += 1
    elif got != want:
        COUNTS['different'] += 1; _log(f'DIFFERENT {what} {about!r:.300} native={got!r:.300} python={want!r:.300}')


def install(rn):
    """Use rn (rei_native) as MODE says. A build from before 2a leaves Python in place, with one warning."""
    global PROP_BYTES
    if MODE == 'python':
        uninstall(); return
    if not hasattr(rn, 'dump_text'):
        if not getattr(install, 'warned', False):
            install.warned = True; print('WARNING: JSON text is written in Python: rei_native has no dump_text, build it again', file=sys.stderr, flush=True)
        return
    if MODE == 'native':
        cosmos.DUMP_NATIVE = rn.dump_text; PROP_BYTES = rn.prop_bytes; return

    def dump(x):
        _compare('dump', rn.dump_text(x), _run(cosmos.dump_python, x), x)

    def props(vals, targets):
        from rei.value_pool import props_py
        _compare('props', rn.prop_bytes(vals, targets), _run(lambda: bytes(props_py(v, t) for v, t in zip(vals, targets))), (vals, targets))
    cosmos.DUMP_NATIVE = dump; PROP_BYTES = props         # both return None, so the caller goes on in Python


def uninstall():
    global PROP_BYTES
    cosmos.DUMP_NATIVE = None; PROP_BYTES = None


if MODE == 'check':
    atexit.register(lambda: _log('counts ' + ' '.join(f'{k}={v}' for k, v in COUNTS.items())))
