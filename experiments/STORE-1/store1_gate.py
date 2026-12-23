"""STORE-1 verdict (docs/research/store-1-prereg.md) from two cascade OUT directories: B0 (FIXED) and S (FIXED with
--store-translate), development rotations.

    py -3.12 -I store1_gate.py B0_OUT S_OUT [--out GATE.json]
    py -3.12 -I store1_gate.py --check
"""
import collections
import glob
import json
import sys
from pathlib import Path


def load(d):
    out = {}
    for p in glob.glob(str(Path(d) / 'FIXED__*.jsonl')):
        out[Path(p).stem.split('__', 1)[1]] = [json.loads(l) for l in open(p, encoding='utf-8')]
    return out


def exam_ok(rs):
    return sum(bool(r['hidden_ok']) for r in rs if r.get('kind') == 'solve' and r['phase'] != 'learn')


def gate(b0, s):
    streams = sorted(set(b0) & set(s))
    diff = {st: exam_ok(s[st]) - exam_ok(b0[st]) for st in streams}
    translated = sum(max([r.get('translated_total', 0) for r in s[st] if r.get('kind') == 'session'] or [0]) for st in streams)
    reuse = sum(1 for st in streams for r in s[st] if r.get('kind') == 'solve' and r.get('hidden_ok') and (r.get('reuse_translated') or 0) > 0)
    learn = {k: sum(bool(r['hidden_ok']) for st in streams for r in d[st] if r.get('kind') == 'solve' and r['phase'] == 'learn')
             for k, d in (('B0', b0), ('S', s))}
    tot = sum(diff.values())
    if translated < 3:
        verdict = 'inconclusive (fewer than 3 translated stores)'
    elif tot < 0 or any(v < -1 for v in diff.values()):
        verdict = 'fail (regression)'
    elif tot >= 2 and reuse >= 2:
        verdict = 'improvement (integrity checked separately)'
    else:
        verdict = 'safe to adopt (integrity checked separately)'
    return {'streams': streams, 'translated stores': translated, 'exam diff S - B0 per stream': diff, 'exam diff total': tot,
            'later hidden-valid solves reusing translated memories': reuse, 'learning hidden-valid': learn, 'verdict': verdict}


def check():
    def sess(t): return {'kind': 'session', 'translated_total': t}
    def ex(ok, reuse=0): return {'kind': 'solve', 'phase': 'eval', 'hidden_ok': ok, 'reuse_translated': reuse}
    b0 = {f's{i}': [sess(0), ex(True), ex(False)] for i in range(4)}
    s = {f's{i}': [sess(1), ex(True), ex(True, reuse=1)] for i in range(4)}
    assert gate(b0, s)['verdict'].startswith('improvement')
    s2 = {f's{i}': [sess(0), ex(True), ex(False)] for i in range(4)}
    assert gate(b0, s2)['verdict'].startswith('inconclusive')
    s3 = {f's{i}': [sess(1), ex(False), ex(False)] for i in range(4)}
    assert gate(b0, s3)['verdict'].startswith('fail')
    print('store1_gate check PASSED')


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        check()
    else:
        g = gate(load(sys.argv[1]), load(sys.argv[2]))
        if '--out' in sys.argv:
            Path(sys.argv[sys.argv.index('--out') + 1]).write_text(json.dumps(g, indent=1))
        print(json.dumps(g, indent=1))
