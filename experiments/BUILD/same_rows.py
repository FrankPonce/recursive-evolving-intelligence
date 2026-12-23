"""Do two scoreboard runs have the same rows (times left out)? python same_rows.py FOLDER_A FOLDER_B TASKS     exit 1: no. Prints counts only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'AUDIT-FIXES'))
import gate as G0  # noqa: E402


def main(a, b, tasks):
    x, y = G0.bench_rows(a), G0.bench_rows(b); n = sum(1 for l in Path(tasks).read_text(encoding='utf-8').splitlines() if l.strip())
    diff = sum(x.get(i) != y.get(i) for i in {*x, *y}); ok = len(x) == len(y) == n and not diff
    print(f'{len(x)} and {len(y)} rows of {n} tasks, {diff} differ: {"SAME" if ok else "NOT THE SAME"}'); return ok


if __name__ == '__main__':
    sys.exit(0 if main(*sys.argv[1:4]) else 1)
