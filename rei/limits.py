"""Sequence resource limits shared by the Python engine (exnihilo.cosmos) and the Rust backend (rei_native).

Four separate limits:
  * input length       `input_items`: the longest collection an example input may hold (checked by `admit`, at task
                       admission; inside the engine an input is also bounded by the allocation limit, and every profile
                       has input_items <= items).
  * intermediate size  `items` (collection length), `value_bytes` (serialized size), `text` (string/record-key chars):
                       every value an operator produces is checked against them (cosmos.bounded, native `bounded`).
  * pre-allocation     `precheck`: concat and flatten refuse an over-limit result before building it (off under
                       legacy-256, where results are small and evaluation must stay unchanged).
  * work charging      `accounting`: v7 (legacy-256: one visit per node, bit-identical to earlier runs) or v8
                       (seq-8192: a first-order operator application also costs floor(elements touched / 64) visits,
                       elements touched = top-level lengths of its arguments and result; cosmos.elem_extra). Sets
                       rei.work.ACCOUNTING_VERSION.
  * execution fuel     `fuel`: node visits per program execution (cosmos.execute's safety fuel; native <= 65535).
  * search budget      not set here: the per-solve work allowance (rei.work meter / solve budget), unchanged.

Profiles:
  legacy-256  the historical limits (items 256, value bytes 65,536, text 8,192, fuel 256), accounting v7. With it every
              frozen experiment reproduces bit-identically. The engine's own default (a bare exnihilo import) and the
              harnesses' default (no --limits).
              REI's default (rei.defaults, applied when rei.solver is imported) is seq-8192 for both modes (lifelong and
              single-shot); REI_LEGACY_DEFAULTS=1 selects legacy-256, and REI_LIMITS=<profile> (or an explicit apply()
              before rei.solver is imported) overrides either.
  seq-8192    sequences of 8,192 elements, strings included (lang-str's code-point lists): items 8,192, value bytes
              262,144 (8,192 code points of 7 digits serialize to about 65,536 bytes; 4x leaves room for a pair of them
              or a nested result), text 8,192, fuel 65,535 (one visit per element of a mapped body).

`apply(name)` sets cosmos's module values (read at call time) and rei_native's process-wide limits together. Call it
at process start, before any solve: values cached under one profile are not invalidated by switching (the on-disk
pulsar cache keys on non-legacy limits).
"""
from __future__ import annotations

import sys
from pathlib import Path

PROFILES = {
    'legacy-256': {'input_items': 256, 'items': 256, 'value_bytes': 65536, 'text': 8192, 'fuel': 256, 'precheck': False, 'accounting': 'v7'},
    'seq-8192': {'input_items': 8192, 'items': 8192, 'value_bytes': 262144, 'text': 8192, 'fuel': 65535, 'precheck': True, 'accounting': 'v8'},
}
DEFAULT = 'legacy-256'
_ACTIVE = [DEFAULT]
REI_DEFAULT = 'seq-8192'          # rei.defaults' choice outside the legacy switch
EXPLICIT = [False]                # an explicit apply() (or REI_LIMITS) wins over rei.defaults' choice
_NATIVE = Path(__file__).resolve().parents[1] / 'native' / 'rei_native' / 'target' / 'pyimport'


def _native():
    """rei_native if built (None for a Python-only checkout); imported from the same place as rei/native_*.py."""
    if str(_NATIVE) not in sys.path:
        sys.path.insert(0, str(_NATIVE))
    try:
        import rei_native
    except ImportError:
        return None
    return rei_native if hasattr(rei_native, 'set_limits') else None


def apply(name=DEFAULT, explicit=True):
    """Select a limits profile for the engine and the native backend; returns the profile dict."""
    if name not in PROFILES:
        raise ValueError(f'unknown limits profile {name!r}; known: {sorted(PROFILES)}')
    p = PROFILES[name]
    from rei import engine  # noqa: F401  (puts exnihilo on the path)
    from exnihilo import cosmos
    cosmos.MAX_ITEMS = p['items']; cosmos.MAX_VALUE_BYTES = p['value_bytes']
    cosmos.MAX_TEXT = p['text']; cosmos.MAX_KEY = p['text']; cosmos.FUEL = p['fuel']
    cosmos.PRECHECK = dict(cosmos.PRECHECKS) if p['precheck'] else {}
    cosmos.ELEM_CHARGE = p['accounting'] == 'v8'
    from rei import work
    work.ACCOUNTING_VERSION = p['accounting']
    n = _native()
    if n is not None:
        n.set_limits(p['items'], p['value_bytes'], p['text'], p['fuel'], p['precheck'], cosmos.ELEM_CHARGE)
    _ACTIVE[0] = name
    if explicit: EXPLICIT[0] = True
    return dict(p)


def active():
    return _ACTIVE[0]


def current():
    """The limits actually in force: {'python': (...), 'native': (...) or None}, as (items, value_bytes, text, fuel, precheck, elem_charge)."""
    from rei import engine  # noqa: F401
    from exnihilo import cosmos
    n = _native()
    return {'python': (cosmos.MAX_ITEMS, cosmos.MAX_VALUE_BYTES, cosmos.MAX_TEXT, cosmos.FUEL, bool(cosmos.PRECHECK),
                       cosmos.ELEM_CHARGE),
            'native': tuple(n.get_limits()) if n is not None else None}


def _longest(v):
    if isinstance(v, list):
        return max([len(v)] + [_longest(x) for x in v])
    if isinstance(v, dict):
        return max([len(v)] + [_longest(x) for x in v.values()])
    return 0


def admit(inputs, name=None):
    """Input-length limit: raises ValueError('input length') if any example input holds a collection longer than the
    profile's input_items."""
    cap = PROFILES[name or _ACTIVE[0]]['input_items']
    for x in inputs:
        if _longest(x) > cap:
            raise ValueError('input length')


def apply_default(legacy):
    """rei.defaults: REI_LIMITS if set; else keep an explicit earlier choice; else legacy-256 under the legacy switch
    and seq-8192 otherwise. Returns the active profile name."""
    import os
    env = os.environ.get('REI_LIMITS', '')
    if env:
        apply(env)
    elif not EXPLICIT[0]:
        apply('legacy-256' if legacy else REI_DEFAULT, explicit=False)
    return _ACTIVE[0]


def from_argv(argv):
    """Test harnesses: apply the profile named by `--limits NAME` in argv (legacy-256 when absent); returns its name."""
    name = argv[argv.index('--limits') + 1] if '--limits' in argv else DEFAULT
    apply(name)
    return name
