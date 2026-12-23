"""RULE-CHECK step 1: put the per-lesson counts together. python -I summary.py EACH_DIR OUT.json   (counts only)"""
import json
import sys
from pathlib import Path


def tally(rows, setting):
    """A stored rule is right when it agrees with the teacher on every tried input the teacher answers."""
    rows = [r for r in rows if setting in r and 'questions' in r[setting] and r.get('teacher_defined')]
    right = [r[setting] for r in rows if r['stored_right'] == r['teacher_defined']]; wrong = [r[setting] for r in rows if r['stored_right'] < r['teacher_defined']]
    return {'stored_wrong': len(wrong), 'wrong_exposed_by_first_question': sum(q['first_question_exposes_stored'] is True for q in wrong),
            'wrong_exposed_within_the_questions': sum(q['stored_dropped_at_question'] is not None for q in wrong),
            'wrong_with_a_right_rival': sum(q['rivals_right'] > 0 for q in wrong), 'wrong_repaired': sum(q['first_left_is_right'] is True for q in wrong),
            'stored_right': len(right), 'right_asked_needlessly': sum(q['questions'] > 0 for q in right), 'needless_questions': sum(q['questions'] for q in right)}


def main(each, out):
    sets = {}
    for f in sorted(Path(each).glob('*.json')): sets.setdefault(f.name.split('.')[0], []).extend(json.loads(f.read_text(encoding='utf-8'))['lessons'])
    res = {s: {'lessons': len(rows), 'learned_by_steps': sum(r['route'] == 'steps' for r in rows), **{k: tally(rows, k) for k in ('same', 'wider', 'deeper')}, 'rows': rows} for s, rows in sets.items()}
    Path(out).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({s: {k: v for k, v in r.items() if k != 'rows'} for s, r in res.items()}, indent=1))


if __name__ == '__main__': main(*sys.argv[1:])
