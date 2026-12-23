"""EDEN-3D lesson 5: lesson 3's design (visual_task3.py: starts, arms, statistics, rule) at a sharp 256-pixel frame, with the
every-pixel encoder and marks made hard by thinness alone, at lesson 2's full slant (PLAN-LESSON5.md).

    py -3.12 -I experiments/EDEN-3D/visual_task5.py OUT_DIR --mark A|B|C|D|E --seeds 21-44 --size 256 [--check] [--eye godot|sketch]
    py -3.12 -I experiments/EDEN-3D/visual_task5.py OUT_DIR --merge [--check]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import visual_task3 as L3  # noqa: E402

# thickness (share of the stone's height), slant of the slash (degrees); from easy to hard. Lessons 1-2: 0.10, 38
MARKS = {'A': (0.02, 38), 'B': (0.015, 38), 'C': (0.01, 38), 'D': (0.007, 38), 'E': (0.005, 38)}


def main():
    if '--merge' not in sys.argv:
        mark = MARKS[sys.argv[sys.argv.index('--mark') + 1]]; plain = L3.episode
        L3.episode = lambda life, env, **kw: plain(life, env, mark=mark, **kw)
    L3.main()


if __name__ == '__main__':
    main()
