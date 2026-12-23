"""TRACE-LOOP (experiments/TRACE-LOOP/PLAN-B.md): which binary kernel operators are commutative for the trace report's
"repeats prunable before execution" count. An operator qualifies only if both argument slots accept the same kinds and,
on every pair of sample values of every accepted kind, swapping the arguments gives the same value AND the same error
behaviour (error type). Nothing learned; the list is regenerated and compared by tests/test_trace_report.py.

  py -3.12 tools/commutative_ops.py            # writes tools/commutative_ops.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SAMPLES = {
    'number': [-7, -2, -1, 0, 1, 2, 3, 5, 12, 10 ** 6],
    'list': [[], [0], [1], [3, 1, 2], [2, 2], [-1, 5, 0, 7], [1, 2, 3, 4, 5, 6]],
    'bool': [True, False],
}
SAMPLES['*'] = SAMPLES['number'] + SAMPLES['list'] + SAMPLES['bool']


def outcome(fn, a, b):
    from exnihilo.cosmos import dump
    try:
        return ('ok', dump(fn(a, b)))
    except Exception as e:  # noqa: BLE001
        return ('error', type(e).__name__)


def commutative_ops():
    from rei import engine  # noqa: F401
    from exnihilo import cosmos
    from rei import solver
    res = {}
    with solver.language(), solver.ab_ctx():
        for name, (ins, out, fn) in sorted(cosmos.OPS.items()):
            if len(ins) != 2:
                continue
            if ins[0] != ins[1] or ins[0] not in SAMPLES:
                res[name] = {'commutative': False, 'why': f'argument kinds differ or are unsampled: {list(ins)}'}
                continue
            vals = SAMPLES[ins[0]]
            bad = next(((a, b) for a in vals for b in vals if outcome(fn, a, b) != outcome(fn, b, a)), None)
            res[name] = {'commutative': bad is None, 'why': 'all sampled pairs agree' if bad is None else 'a swapped pair differs'}
    return res


def main():
    res = commutative_ops()
    data = {'commutative': sorted(n for n, r in res.items() if r['commutative']), 'checked': res,
            'samples': {k: v for k, v in SAMPLES.items() if k != '*'},
            'rule': 'same argument kinds; equal value and equal error type on every sampled pair, both orders'}
    (ROOT / 'tools' / 'commutative_ops.json').write_text(json.dumps(data, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({'commutative': data['commutative'], 'binary_checked': len(res)}))


if __name__ == '__main__':
    main()
