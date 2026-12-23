"""PEER-METER: is the merged default what was measured? (an identity check after the result; it decides no arm)

    python check_default.py OUT --ref REF [--smoke] [--unit-ok 0|1]
REF: the measured run's folder (ss_B/rows-w*.jsonl, life_B/FIXED__S0-S3_XYZW.jsonl). OUT: ss_DEFAULT, ss_LEGACY, ss_LEGACY_BASE, life_DEFAULT.
--smoke: the new rows are a part of the measured ones (24 tasks; the first sessions of the stream). Exit 1 if a check fails."""
import argparse
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('verdict', HERE / 'verdict.py'); V = importlib.util.module_from_spec(spec); spec.loader.exec_module(V)
STREAM = 'FIXED__S0-S3_XYZW.jsonl'


def single(new, ref, smoke, label):
    """Differences in the fields two runs must agree on (verdict.SAME), and in the accounting label."""
    a, b = V.rows(new), V.rows(ref)
    if smoke: b = {k: r for k, r in b.items() if k in a}
    bad = V.identical(a, b); wrong = sorted(k for k, r in a.items() if r.get('accounting') != label)
    n = [V.state(r) for r in a.values()]
    return len(a), bad, wrong, f'{n.count("valid")} / {n.count("wrong")}'


def life(new, ref, smoke):
    keys = V.module(HERE / 'life_keys.py').KEYS; pick = lambda f: [{k: r.get(k) for k in keys} for r in V.load(f)]  # noqa: E731
    a, b = pick(new), pick(ref)
    if smoke: b = b[:len(a)]
    return len(a), [i for i in range(max(len(a), len(b))) if i >= len(a) or i >= len(b) or a[i] != b[i]] if a else ['no rows']


def main():
    p = argparse.ArgumentParser(); p.add_argument('out', type=Path); p.add_argument('--ref', type=Path, required=True)
    p.add_argument('--smoke', action='store_true'); p.add_argument('--unit-ok', default='1'); a = p.parse_args()
    print('| check | rows | valid / wrong | differing | |\n|---|---|---|---|---|'); ok = a.unit_ok == '1'; need = 1 if a.smoke else 724; notes = []
    for name, new, ref, label, part in (('default without switches = arm B as measured', a.out / 'ss_DEFAULT', a.ref / 'ss_B', 'v8+graph0', a.smoke),
                                        ('REI_LEGACY_DEFAULTS=1 = main before the merge', a.out / 'ss_LEGACY', a.out / 'ss_LEGACY_BASE', 'v7', False)):
        n, bad, wrong, score = single(new, ref, part, label); good = n >= need and not bad and not wrong; ok &= good
        print(f'| {name}, label {label} | {n} | {score} | {len(bad)} rows, {len(wrong)} labels | {"PASS" if good else "FAIL"} |')
        if bad or wrong: notes.append(f'- {name}: first {(bad or wrong)[:5]}')
    n, bad = life(a.out / 'life_DEFAULT' / STREAM, a.ref / 'life_B' / STREAM, a.smoke); ok &= not bad
    print(f'| lifelong default = arm B as measured, stream XYZW | {n} | - | {len(bad)} | {"PASS" if not bad else "FAIL"} |')
    if bad: notes.append(f'- lifelong: first {bad[:5]}')
    print(f'| unit tests | - | - | - | {"PASS" if a.unit_ok == "1" else "FAIL"} |\n\n' + ''.join(x + '\n' for x in notes) + f'\n**{"IDENTICAL" if ok else "NOT IDENTICAL"}**' + (' (smoke)' if a.smoke else ''))
    return 0 if ok else 1


if __name__ == '__main__': sys.exit(main())
