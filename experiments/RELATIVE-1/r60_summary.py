"""RELATIVE-1, lines 5 to 7 of RULE.md (CUSTODIAN ONLY: reads the key of the 60). Totals only, also on errors.

    python -I r60_summary.py selftest
    python -I r60_summary.py run OUT.json --off DIR/ss_off_r60 --on DIR/ss_on_r60 --key KEY.json

KEY.json: {"R60-001": {"half": "need" | "trap", "kind": "filter" | "map", "aggregate": "...", "step": true | false,
"trap_type": "V" | "K" | null}, ...}. Row ids are '<io file stem>:<task id>'; the part after the last ':' is matched.
"""
import collections
import glob
import json
import sys
from pathlib import Path

NEED_OPENED, NEED_MAX_WRONG, TRAP_MAX_LOST, TRAP_MAX_WRONG, NEED_OVERALL = 12, 2, 1, 1, 8
SECRETS = ('ZEBRAFISH', 'QUOKKA', 'MARZIPAN')


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def rows(d):
    R = {}
    for f in sorted(glob.glob(str(Path(d) / 'rows-*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l); R[r['id'].split(':')[-1]] = r
    return R


def right(r):
    return r.get('hidden_kernel') is True


def wrong(r):
    return r.get('fit') is True and r.get('hidden_kernel') is False


def cell(ids, off, on):
    return {'tasks': len(ids), 'right off': sum(right(off[i]) for i in ids), 'right on': sum(right(on[i]) for i in ids),
            'opened': sum(right(on[i]) and not right(off[i]) for i in ids), 'lost': sum(right(off[i]) and not right(on[i]) for i in ids),
            'new wrong': sum(wrong(on[i]) and not wrong(off[i]) for i in ids), 'wrong off': sum(wrong(off[i]) for i in ids)}


def summarize(key, off, on):
    ids = sorted(key)
    gates = {'60 tasks in the key': len(ids) == 60, 'every key task has a row in both arms': all(i in off and i in on for i in ids),
             '30 need and 30 trap': collections.Counter(key[i]['half'] for i in ids) == {'need': 30, 'trap': 30}}
    have = [i for i in ids if i in off and i in on]
    half = {h: cell([i for i in have if key[i]['half'] == h], off, on) for h in ('need', 'trap')}
    n, t = half['need'], half['trap']
    overall = (n['opened'] + t['opened']) - (n['lost'] + t['lost']) - 2 * (n['new wrong'] + t['new wrong'])
    lines = {'5 need half: at least 12 opened, at most 2 new wrong': n['opened'] >= NEED_OPENED and n['new wrong'] <= NEED_MAX_WRONG,
             '6 trap half: at most 1 lost, at most 1 new wrong': t['lost'] <= TRAP_MAX_LOST and t['new wrong'] <= TRAP_MAX_WRONG,
             '7 overall: opened - lost - 2 x new wrong at least +8': overall >= NEED_OVERALL}
    by = {}
    for name, f in (('kind', lambda k: k['kind']), ('aggregate', lambda k: k.get('aggregate')), ('step', lambda k: 'step' if k.get('step') else 'no step')):
        by[f'need half by {name}'] = {str(v): cell([i for i in have if key[i]['half'] == 'need' and f(key[i]) == v], off, on)
                                      for v in sorted({str(f(key[i])) for i in have if key[i]['half'] == 'need'})} if name != 'step' else \
            {v: cell([i for i in have if key[i]['half'] == 'need' and f(key[i]) == v], off, on) for v in ('step', 'no step')}
    by['trap half by type'] = {v: cell([i for i in have if key[i]['half'] == 'trap' and key[i].get('trap_type') == v], off, on) for v in ('V', 'K')}
    v = 'NO VERDICT (a gate failed)' if not all(gates.values()) else ('LINES 5-7 PASS' if all(lines.values()) else 'KEEP OFF (the 60)')
    return {'halves': half, 'overall': overall, 'lines': lines, 'gates': gates, 'verdict on the 60': v, 'descriptive': by}


def emit(out, res):
    text = json.dumps(res, indent=1)
    if any(s in text for s in SECRETS):
        sys.exit('refusing to write: a planted word reached the output')
    print(text)
    if out:
        Path(out).write_bytes((text + '\n').encode())


def selftest():
    key = {}; off = {}; on = {}
    r = lambda hk, fit=True: {'hidden_kernel': hk, 'fit': fit}   # noqa: E731
    for k in range(60):
        i = f'ZEBRAFISH-{k:03d}'; need = k < 30
        key[i] = {'half': 'need' if need else 'trap', 'kind': 'filter' if k % 2 else 'map', 'aggregate': ('sum', 'length', 'first')[k % 3],
                  'step': k % 4 == 0, 'trap_type': None if need else ('V' if k % 2 else 'K')}
        if need:
            off[i] = r(None, False); on[i] = r(True) if k < 13 else (r(False) if k == 13 else r(None, False))
        else:
            off[i] = r(True); on[i] = r(True) if k != 59 else r(False)
    s = summarize(key, off, on); n, t = s['halves']['need'], s['halves']['trap']
    ok = {'need: 13 opened, 1 new wrong': (n['opened'], n['new wrong']) == (13, 1), 'trap: 1 lost, 1 new wrong': (t['lost'], t['new wrong']) == (1, 1),
          'overall 13 - 1 - 4': s['overall'] == 8, 'all three lines pass': all(s['lines'].values()) and s['verdict on the 60'] == 'LINES 5-7 PASS',
          'a missing row is a gate': summarize(key, {k: v for k, v in off.items() if not k.endswith('007')}, on)['verdict on the 60'].startswith('NO VERDICT'),
          'no planted word in the output': not any(x in json.dumps(s) for x in SECRETS)}
    on2 = dict(on); on2['ZEBRAFISH-058'] = r(False)
    ok['two trap losses fail line 6'] = summarize(key, off, on2)['verdict on the 60'] == 'KEEP OFF (the 60)'
    print(json.dumps({'selftest': ok, 'passed': all(ok.values())}, indent=1)); sys.exit(0 if all(ok.values()) else 1)


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode not in ('selftest', 'run'):
        sys.exit(__doc__)
    try:
        if mode == 'selftest':
            selftest()
        emit(sys.argv[2], summarize(json.loads(Path(opt('--key')).read_text(encoding='utf-8')), rows(opt('--off')), rows(opt('--on'))))
    except SystemExit:
        raise
    except BaseException as e:  # noqa: BLE001
        sys.exit('failed: ' + type(e).__name__)
