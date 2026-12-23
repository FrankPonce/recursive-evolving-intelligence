"""EDEN-3D lesson 4: lesson 3's design (visual_task3.py: starts, arms, statistics, rule) at a sharp 256-pixel frame, with
thinner marks instead of a coarse image, and the every-pixel encoder (PLAN-LESSON4.md).

    py -3.12 -I experiments/EDEN-3D/visual_task4.py OUT_DIR --mark A|B|C|D --seeds 21-44 --size 256 [--check] [--eye godot|sketch]
    py -3.12 -I experiments/EDEN-3D/visual_task4.py OUT_DIR --merge [--check]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import visual_task3 as L3  # noqa: E402

# thickness (share of the stone's height), slant of the slash (degrees); from easy to hard. Lessons 1-2: 0.10, 38
MARKS = {'A': (0.03, 14), 'B': (0.02, 10), 'C': (0.015, 8), 'D': (0.01, 6)}


def main():
    if '--merge' not in sys.argv:
        mark = MARKS[sys.argv[sys.argv.index('--mark') + 1]]; plain = L3.episode
        L3.episode = lambda life, env, **kw: plain(life, env, mark=mark, **kw)
    L3.main()


if __name__ == '__main__':
    main()
