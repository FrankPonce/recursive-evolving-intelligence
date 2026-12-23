"""RELATIVE-1: by which route did the switch change an answer? Descriptive, decides nothing; added after the freeze
(AMENDMENT-1.md, correction). Totals only.   python -I routes.py OUT      |      python -I routes.py selftest

For every task of the 724 whose outcome differs between ss_off_<set> and ss_on_<set>:
  the answer with the switch on is RELATIVE if its program has the row form of STEP0.md (zip over a d_scan of a d_cons).
Lost (right off, not right on) and new wrong (wrong on, not wrong off) are split by route:
  1or3a  relative answer in place of an ordinary DEDUCE answer      (route 1: an input-level relative fit came first)
  2      deduce's answer no longer reached, no relative answer       (route 2: the passes took its time)
  3      relative answer in place of a LATER STAGE's answer          (route 3: deduce answered first)
  4      a later stage's answer lost with no relative answer         (work moved between stages)
What the rows cannot show: whether a relative answer came from the input or from a fallback pass (the program's chain
would have to be read; not done here), so route 1 and a fallback that fired after deduce's own search failed are one row.
"""
import collections
import glob
import json
import sys
from pathlib import Path

SETS = ('dev592', 'dev83', 'sm55')


def rows(d):
    R = {}
    for f in sorted(glob.glob(str(Path(d) / 'rows-*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l); R[r['id']] = r
    return R


def right(r):
    return r.get('hidden_kernel') is True


def wrong(r):
    return r.get('fit') is True and r.get('hidden_kernel') is False


def relative(r):
    p = r.get('program'); p = p if isinstance(p, str) else json.dumps(p)
    return bool(p) and '"zip"' in p and '"d_scan"' in p and '"d_cons"' in p


def stage(r):
    return str(r.get('via')).split(':')[-1]


def route(off, on):
    by_deduce = stage(off).startswith('deduce'); rel = relative(on)
    if by_deduce:
        return '1 relative answer in place of an ordinary deduce answer' if rel else '2 deduce answer no longer reached, no relative answer'
    return '3 relative answer in place of a later stage answer' if rel else '4 later stage answer lost, no relative answer'


def summarize(off, on):
    c = collections.Counter()
    for i in sorted(set(off) & set(on)):
        a, b = off[i], on[i]
        if right(b) and not right(a):
            c['opened: ' + ('by a relative answer' if relative(b) else 'by another answer (work moved)')] += 1
        if right(a) and not right(b):
            c['lost: ' + route(a, b)] += 1
        if wrong(b) and not wrong(a):
            c['new wrong: ' + ('a relative answer' if relative(b) else 'another answer')] += 1
            if right(a):
                c['new wrong where REI was right: ' + route(a, b)] += 1
        if right(a) and right(b) and relative(b) and not relative(a):
            c['still right, answer now relative'] += 1
    return dict(sorted(c.items()))


def selftest():
    rel = json.dumps(['e_mapi', 'v', ['e_filteri', 'p', ['zip', ['input'], ['d_scan', ['d_cons', 'a', 'z']]]]])
    r = lambda hk, via, prog='["reverse", ["input"]]', fit=True: {'hidden_kernel': hk, 'fit': fit, 'via': via, 'program': prog}   # noqa: E731
    off = {'a': r(True, 'deduce'), 'b': r(True, 'deduce'), 'c': r(True, 'x:compose1'), 'd': r(True, 'bidir'), 'e': r(None, None, None, False)}
    on = {'a': r(False, 'deduce', rel), 'b': r(None, None, None, False), 'c': r(False, 'deduce', rel), 'd': r(None, None, None, False), 'e': r(True, 'deduce', rel)}
    s = summarize(off, on)
    ok = {'four lost, one per route': sum(v for k, v in s.items() if k.startswith('lost')) == 4 and len([k for k in s if k.startswith('lost')]) == 4,
          'one opened by a relative answer': s.get('opened: by a relative answer') == 1, 'two new wrong, both relative': s.get('new wrong: a relative answer') == 2}
    print(json.dumps({'selftest': ok, 'passed': all(ok.values())}, indent=1)); sys.exit(0 if all(ok.values()) else 1)


if __name__ == '__main__':
    if sys.argv[1:2] == ['selftest']:
        selftest()
    out = Path(sys.argv[1])
    res = {s: summarize(rows(out / f'ss_off_{s}'), rows(out / f'ss_on_{s}')) for s in SETS}
    text = json.dumps(res, indent=1); print(text); (out / 'routes.json').write_text(text + '\n', encoding='utf-8')
