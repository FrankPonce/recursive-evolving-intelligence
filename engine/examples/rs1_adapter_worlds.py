"""Our own RS1 v2 worlds behind the research/world_spec.md interface (development only: used to smoke-test the frozen
confirmation harness examples/rs1_confirm.py; never confirmatory)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rs1_v2 as R  # noqa: E402

FAMILIES = ('distract', 'decoy', 'entangled', 'complementary')


def make(family, seed): return R.make_world(1000 + seed, family)
def start(env): return R.start(env)
def observe(env, s): return tuple(s[0]) + tuple(int(t in s[1]) for t in range(len(env['tools']))) + tuple(s[2])
def actions(env, s): return R.actions(env, s)
def step(env, s, a): return R.step(env, s, a)
def achievements(env, s): return frozenset(s[1])
def targets(env): return frozenset(env['targets'])
def reachable_targets(env): return frozenset(set(env['targets']) & R.reachable_tools(env))
