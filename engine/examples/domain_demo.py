"""Domain-adapter demo on clearly synthetic load profiles (Gen 18 setting).

Profiles: 6 daily time slots, load levels 0-3. Baseline metrics a utility already
bills on: total energy (`sum`) and number of distinct load levels. Profiles equal on
both are "lumped"; the engine looks for compact measurements that split them, i.e.
candidate unpriced dimensions such as timing or flexibility. Synthetic data:
demonstrates the mechanism only, establishes no market.
Usage: python examples/domain_demo.py [MODE] [TRIALS]
"""
import json
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exnihilo.domains import discover

mode = sys.argv[1] if len(sys.argv) > 1 else 'portfolio'; trials = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
rng = random.Random(5); profiles = []
while len(profiles) < 60:
    p = [rng.choice([0, 1, 1, 2, 3]) for _ in range(6)]
    if p not in profiles: profiles.append(p)
r = discover(profiles, [['sum', ['input']], ['length', ['unique', ['input']]]], trials=trials, seed=1, mode=mode)
print(json.dumps({k: v for k, v in r.items() if k != 'unpriced_dimensions'}))
for d in r['unpriced_dimensions'][:8]:
    print(d['separates'], 'pairs |', d['classes'], 'classes |', d['operators'], 'ops |', d['program'], '|', d['example_pair'], '->', d['readings'])
