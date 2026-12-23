"""Check (and with --fill complete) CURRICULUM-2b's invented problems: CURRICULUM-2's checker with a fourth kind, 'twist'
(one title, changed inside). Prints ids and counts, never a problem.

    py -3.12 check_problems.py FILE --syllabus SYLLABUS.json [--fill]
"""
import collections
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'CURRICULUM-2')]
import check_tests as T  # noqa: E402

T.N_TITLES['twist'] = 1
WANT = {'direct': 11, 'twist': 11, 'composition': 14, 'control': 12}

if __name__ == '__main__':
    r = T.main()
    rows = [json.loads(x) for x in pathlib.Path(sys.argv[1]).read_text(encoding='utf-8').splitlines() if x.strip()]
    n = dict(collections.Counter(d.get('kind') for d in rows))
    if n != WANT: print('counts', n, 'want', WANT); r = 1
    for k in ('direct', 'twist'):
        t = collections.Counter(d['titles'][0] for d in rows if d.get('kind') == k and d.get('titles'))
        if any(v > 1 for v in t.values()): print(f'{k}: a title is used twice'); r = 1
    sys.exit(r)
