"""LIB-RESTORE, a dated addition (2026-12-23, after run rb2): compare.py's single-shot check also treats the per-worker
memory reading rss_peak_mb as a clock-like field. compare.py stays as frozen; this file only widens its set of
ignored fields for the single comparison. Ids, flags and counts only.

  python compare_mem.py single OFF_DIR ON_DIR
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as C  # noqa: E402

MEASURED = {'rss_peak_mb'}     # a process memory high-water mark, like the clock not an outcome


def main(argv):
    C.CLOCK = set(C.CLOCK) | MEASURED
    r = C.single(argv[1], argv[2]) if argv[0] == 'single' else None
    if r is None:
        raise SystemExit('only "single" is widened here')
    r['ignored_fields'] = sorted(C.CLOCK)
    print(json.dumps(r))
    return 0 if r['identical'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
