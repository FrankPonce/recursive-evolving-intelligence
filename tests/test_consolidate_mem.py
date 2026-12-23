"""CONSOLIDATE-MEM (rei.context.CONSOLIDATE_MEM): library entries over stored memories, with private dependencies."""
import pickle
import unittest

X = ['input']
XS = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6], [6, 0, 4, 4]]


def _setup():
    from rei.solver import Rei, language, ab_ctx
    from rei import context as CX
    from exnihilo.cosmos import execute
    rei = CX.configure(Rei(memory=False, components=('deduce', 'bidir')), vocab='local', scope='all', act='act')
    CX.set_session(rei, 's1', 'A')
    mem_prog = ['d_scan', ['d_nsort', X]]
    with language():
        with ab_ctx():
            cases = [{'input': x, 'output': execute(mem_prog, x, {})} for x in XS]
        pid = CX.store(rei, {'cases': cases}, mem_prog, 'unit', 'unit')
    name = 'd_m' + pid[:10]
    sol = ['reverse', ['d_tail', [name, X]]]                  # a later solution that called the activated memory
    rei.ctx['solutions_of'].setdefault(rei.ctx['key'], []).extend([sol, sol])
    return rei, name, sol


class TestConsolidateMem(unittest.TestCase):
    def _consolidate(self, on):
        from rei import context as CX
        from rei.solver import language
        rei, name, sol = _setup()
        CX.CONSOLIDATE_MEM = on
        try:
            with language():
                new = rei.consolidate()
        finally:
            CX.CONSOLIDATE_MEM = False
        return rei, name, new

    def test_off_rejects_memory_candidates(self):
        from rei.solver import calls
        rei, name, new = self._consolidate(False)
        self.assertFalse(any(name in calls(e) for e in rei.library))

    def test_on_admits_private_and_executable_after_restore(self):
        from rei.solver import calls, lib_name, language, ab_ctx
        from rei import context as CX
        from exnihilo.cosmos import execute, dump
        rei, name, new = self._consolidate(True)
        mem_entries = [e for e in rei.library if name in calls(e)]
        self.assertTrue(mem_entries)
        self.assertIn(name, rei.ctx['registry'])                       # resolvable as a private dependency
        vocab = rei.ctx['vocab_of'][rei.ctx['key']]
        self.assertNotIn(name, vocab)                                  # never searchable by itself
        self.assertLessEqual(rei.ctx['consolidate_mem']['admitted'], CX.CONSOLIDATE_MEM_MAX)
        self.assertEqual(rei.ctx['consolidate_mem']['cycles'], 0)
        r2 = pickle.loads(pickle.dumps(rei))                           # checkpoint-compatible
        e = mem_entries[0]; n = lib_name(e)
        with language():
            with r2._named(), ab_ctx():
                got = [execute([n, X], x, {}) for x in XS]
            with ab_ctx():
                want = [execute(e, x, CX.private_lib(r2)) for x in XS]
        self.assertEqual(dump(got), dump(want))


if __name__ == '__main__':
    unittest.main()
