"""Check an H28 family against research/task_spec_h28.md, printing AGGREGATES ONLY (safe for sealed families).

  python examples/validate_h28_family.py research/sealed/h28-sealed-v1.json
"""
import json
import sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import execute, dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
from seed_eval import ops, ERR  # noqa: E402


def main(path):
    tasks = json.loads(Path(path).read_text(encoding='utf-8')); problems = Counter(); opsh = Counter(); outk = Counter()
    with installed(A3), higher_installed(HIGHER_OPS):
        bad = 0
        for t in tasks:
            before = sum(problems.values())
            n = ops(t['reference']); opsh['4-5' if n <= 5 else '6-7' if n <= 7 else '8-10' if n <= 10 else '>10'] += 1
            if not 4 <= n <= 10: problems['operator count outside 4-10'] += 1
            cs, hs = t.get('cases', []), t.get('hidden', [])
            if len(cs) != 8 or len(hs) != 8: problems['not 8+8 cases'] += 1
            ins = [dump(c['input']) for c in cs + hs]
            if len(set(ins)) != len(ins): problems['duplicate inputs'] += 1
            if any(not (isinstance(c['input'], list) and 3 <= len(c['input']) <= 9 and all(type(v) is int and 0 <= v <= 99 for v in c['input'])) for c in cs + hs):
                problems['input outside spec'] += 1
            try:
                if any(dump(execute(t['reference'], c['input'], {})) != dump(c['output']) for c in cs + hs): problems['output != reference'] += 1
            except ERR: problems['reference fails'] += 1
            if len({dump(c['output']) for c in cs}) < 3: problems['< 3 distinct visible outputs'] += 1
            if len({dump(c['output']) for c in hs}) < 2: problems['hidden outputs all equal'] += 1
            outk[type(cs[0]['output']).__name__ if cs else '?'] += 1
            bad += sum(problems.values()) > before
    print(json.dumps({'tasks': len(tasks), 'operator_bands': opsh, 'output_types': outk, 'problems': problems,
                      'valid_tasks': len(tasks) - bad}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
