import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import search  # noqa: E402
import ob1_engine as G  # noqa: E402

XS = [[3, 1, 2], [5, 5, 0, 7], [9], [4, 8, 1, 1, 6]]
IMPOSSIBLE = ['no such output'] * len(XS)  # never reproduced, so every run enumerates fully


def guided(mode, pre=None, post=None, share=0.0, levels=3, release_after=None):
    e = G.Guided({'t': {'train': XS, 'probe': XS}}, no_higher=True)
    e.aim(IMPOSSIBLE, mode, pre=pre, post=post, featfn=lambda q, out, lvl: (q, out, lvl), share=share, release_after=release_after)
    e.go(max_level=levels); return e


class TestOB1Engine(unittest.TestCase):
    def test_plain_matches_core_enumerator(self):
        base = search.Enumerator({'t': {'train': XS, 'probe': XS}}, no_higher=True); base.run(1e9, max_level=3)
        g = guided('plain')
        self.assertEqual(base.seen['t'], g.seen['t'])

    def test_guided_release_is_complete(self):
        """Deferring many candidates (structurally and after execution), then releasing at a level boundary, must
        reach exactly the behaviours plain enumeration reaches to the same depth: deferred descendants are not lost."""
        plain = guided('plain')
        pre = lambda q, lvl: q[0] in ('reverse', 'concat')                 # structural deferral
        post = lambda f: isinstance(f[1][0], list) and len(f[1][0]) > 3     # behavioural deferral
        g = guided('guide', pre=pre, post=post, share=0.0)                  # release after level 1
        self.assertEqual(g.release_at, 1)
        self.assertEqual(plain.seen['t'], g.seen['t'])
        g2 = guided('guide', pre=pre, post=post, release_after=2)          # deeper catch-up (levels 2..2 regenerated)
        self.assertEqual(g2.release_at, 2); self.assertGreater(g2.n_pre + g2.n_post, 0)
        self.assertEqual(plain.seen['t'], g2.seen['t'])

    def test_cheapest_representative_restored(self):
        """Codex: defer sum(input) at level 1; an equivalent costlier program admitted later must not hide it."""
        plain = guided('plain')
        g = guided('guide', post=lambda f: f[0][0] == 'sum' and f[2] == 1, release_after=2)
        self.assertEqual(plain.seen['t'], g.seen['t'])
        self.assertEqual({k: v for k, v in plain.level_of['t'].items()}, {k: v for k, v in g.level_of['t'].items()})

    def test_mid_level_release_and_interrupted_release(self):
        plain = guided('plain')
        e = G.Guided({'t': {'train': XS, 'probe': XS}}, no_higher=True)
        e.aim(IMPOSSIBLE, 'guide', pre=lambda q, lvl: q[0] == 'reverse', post=lambda f: len(f[1][0]) > 3 if isinstance(f[1][0], list) else False,
              featfn=lambda q, out, lvl: (q, out, lvl), share=0.3)
        e.go(cands=10 ** 9, max_level=3)  # share of a huge candidate budget is never reached: release at the last level
        self.assertEqual(plain.seen['t'], e.seen['t'])
        small = G.Guided({'t': {'train': XS, 'probe': XS}}, no_higher=True)
        small.aim(IMPOSSIBLE, 'guide', pre=lambda q, lvl: q[0] in ('reverse', 'sort'), featfn=lambda q, out, lvl: None, share=0.5)
        res = small.go(cands=400, max_level=3)  # release triggers mid-level and the budget runs out inside the catch-up
        self.assertIsNotNone(res['released_at']); self.assertFalse(small.catchup)
        self.assertLessEqual(res['executed'], 400 + 64)

    def test_complete_with_higher_order_ops(self):
        from exnihilo.domains import installed
        from substrates import A3, HIGHER_OPS, higher_installed
        with installed(A3), higher_installed(HIGHER_OPS):
            def run(mode, **kw):
                e = G.Guided({'t': {'train': XS, 'probe': XS}}); e.aim(IMPOSSIBLE, mode, featfn=lambda q, out, lvl: (q, out, lvl), **kw)
                e.go(max_level=2); return e
            plain = run('plain'); g = run('guide', pre=lambda q, lvl: q[0].startswith('h_'), post=lambda f: f[0][0] == 'd_head', release_after=1)
            self.assertEqual(plain.seen['t'], g.seen['t'])

    def test_hard_mode_loses_behaviours(self):
        plain = guided('plain'); hard = guided('hard', pre=lambda q, lvl: q[0] == 'reverse')
        self.assertLess(len(hard.seen['t']), len(plain.seen['t']))


if __name__ == '__main__':
    unittest.main()
