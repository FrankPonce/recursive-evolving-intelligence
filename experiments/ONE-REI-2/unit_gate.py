"""Unit gate for the Verda script: the full suite passes, or every failing / erroring test is in a module that fails the
same way on main 68c6715 on Verda for environment reasons (main session, 2026-12-22): test_eden1, test_eden3d,
test_liquid (the machine has no numpy) and test_paper_sources (the archive has no git history).

    python3 -I experiments/ONE-REI-2/unit_gate.py UNIT_LOG     exit 0 = gate passes
"""
import re
import sys

KNOWN_ENV = {'test_eden1', 'test_eden3d', 'test_liquid', 'test_paper_sources'}


def failing_modules(text):
    mods = set()
    for line in text.splitlines():
        if line.startswith(('FAIL: ', 'ERROR: ')):
            inner = re.search(r'\(([^)]*)\)', line)
            parts = (inner.group(1) if inner else line).replace('unittest.loader._FailedTest.', 'tests.').split('.')
            mods.add(parts[1] if parts[0] == 'tests' and len(parts) > 1 else parts[0])   # tests.<module>.<class>.<test>
    return mods


def main(path):
    with open(path, encoding='utf-8', errors='replace') as fh:
        text = fh.read()
    tail = text.strip().splitlines()[-1] if text.strip() else ''
    if tail.startswith('OK'):
        print('unit gate: full suite OK'); return 0
    mods = failing_modules(text)
    extra = sorted(mods - KNOWN_ENV)
    if mods and not extra:
        print(f'unit gate: passes; failures only in known environment modules {sorted(mods)}'); return 0
    print(f'unit gate: FAILS; failing modules outside the known environment set: {extra or "unparsed"}'); return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
