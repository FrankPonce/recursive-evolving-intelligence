"""CROSS-1 plugin adapters for mechanisms that already exist (stand-ins and smoke tests; development only).

A CROSS-1 plugin is a callable returning a context manager that switches one mechanism on, optionally with stats().
Sessions building P (polymorphic reuse), A (Stitch abstractions), W (witness instantiation), G (BUSTLE guidance) and
D/Act (dream replay, bounded activation) provide their own; these adapters show the interface:
    --plugin I1=cross1_plugins:i1 --plugin K=cross1_plugins:const --plugin C=cross1_plugins:compose --plugin N=cross1_plugins:noop
"""
import contextlib


class _Plugin(contextlib.AbstractContextManager):
    def __init__(self, enter, name):
        self._enter, self.name, self._st, self.entered = enter, name, None, 0

    def __enter__(self):
        self._st = contextlib.ExitStack(); self._enter(self._st); self.entered += 1
        return self

    def __exit__(self, *a):
        return self._st.__exit__(*a)

    def stats(self):
        return {'entered': self.entered}


def noop(**_):
    return _Plugin(lambda st: None, 'noop')


def i1(**_):
    def enter(st):
        from rei import deduce, induce
        old = deduce.INDUCE; deduce.INDUCE = induce.Inducer('I1'); st.callback(setattr, deduce, 'INDUCE', old)
    return _Plugin(enter, 'I1')


def const(**kw):
    sw = {'S': True, 'A': True, 'B': True, 'C': True, **kw}
    def enter(st):
        from rei import const1
        st.enter_context(const1.installed(**sw))
    return _Plugin(enter, 'K-SABC')


def compose(**kw):
    sw = {'S': True, 'witness': True, 'partial': True, **kw}
    def enter(st):
        from rei import compose1
        st.enter_context(compose1.installed(**sw))
    return _Plugin(enter, 'P-1b')


def fake_neural(**_):
    """TEST ONLY: switches nothing on; reports the standard stat keys so the comparison table can be checked."""
    p = _Plugin(lambda st: None, 'fake-neural')
    p.stats = lambda: {'neural_s': 0.001, 'neural_calls': 1, 'speculative_units': 10, 'discarded_units': 4}
    return p
