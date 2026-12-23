"""Compare replayed chain rows with recorded ones (H moved into rei/taught.py): per concept and arm, every count and
flag the recorded row has must be equal. Prints matches / total and the mismatching ids only.

  python replay_check.py NEW_ROWS RECORDED_ROWS ARM [ARM_IN_RECORD]
"""
import json
import sys
from pathlib import Path

FIELDS = ('acquired', 'kept_wrong_concept', 'taught_outer', 'taught_element', 'kept_outer', 'kept_element', 'kept_wrong',
          'kept_calling_piece', 'skip_bare', 'skip_repeat', 'offered', 'seeded', 'work')


def rows(p, arm):
    return {r['id']: r for r in (json.loads(l) for l in Path(p).read_text(encoding='utf-8').splitlines() if l.strip()) if r['arm'] == arm}


def main(argv):
    new, rec, arm = argv[0], argv[1], argv[2]
    arm_rec = argv[3] if len(argv) > 3 else arm
    a, b = rows(new, arm), rows(rec, arm_rec)
    bad = sorted(i for i in b if i not in a or any(a[i].get(f, 0) != b[i].get(f, 0) for f in FIELDS))
    print(json.dumps({'arm': arm, 'recorded_arm': arm_rec, 'concepts': len(b), 'matches': len(b) - len(bad), 'mismatch_ids': bad}))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main(sys.argv[1:])
