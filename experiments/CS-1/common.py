"""CS-1 shared pieces: the arm context (the language extension every arm gets) and task helpers."""
import contextlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent
SELECTORS = ('d_a0l', 'd_a1n')


def arm_context():
    """Installed in EVERY arm (baseline, fixed library, taught): the EDUCATED profile's language, rei.lesson.educated()
    (rei/scanz.py's e_zscan and the generic argument selectors d_a0l / d_a1n)."""
    from rei import lesson
    return lesson.educated()


def load_jsonl(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]


def solver_task(t):
    """What the solver receives: visible cases and declared types only (no id, family or hidden cases)."""
    return {'cases': t['cases'], 'types': t['types']}
