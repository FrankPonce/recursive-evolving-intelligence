"""H28 seed E ("discovered"): remembered abstractions from a lifelong-memory store, chosen by memory.select (POLICY,
budget raised to the seed cap) and kept only if they satisfy the seed rules (list input, <= 8 operators, type-check,
run on integer lists). No task is consulted.

  python examples/discovered_seed.py STORE.json OUT.json
"""
import hashlib
import json
import random
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import memory as M  # noqa: E402
from exnihilo.cosmos import execute, infer  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
from seed_eval import check, ops, MAX_ENTRIES, MAX_OPS, ERR  # noqa: E402

PROBES = [[3, 1, 4, 1, 5], [2, 7, 1, 8, 2, 8], [0], [9, 9, 3], [6, 0, 6]]  # generic integer lists, not task data


def usable(body):
    if ops(body) > MAX_OPS: return False
    try:
        with installed(A3), higher_installed(HIGHER_OPS):
            infer(body, 'list', {})
            for x in PROBES: execute(body, x, {})
        return True
    except ERR: return False


def main(store_path, out_path):
    st = M.load(store_path); pol = dict(M.POLICY); pol['budget'] = len(st['entries'])  # rank everything, then filter
    st['budget'] = None
    chosen = M.select(st, {'list'}, 'h28', random.Random(28), pol)
    macros = []
    for pid, why in chosen:
        e = st['entries'][pid]
        if e['input_kind'] == 'list' and usable(e['program']): macros.append({'kind': 'list', 'body': e['program'], 'memory_id': pid, 'reason': why})
        if len(macros) == MAX_ENTRIES: break
    seed = {'designer': 'EX NIHILO (lifelong memory, memory.select, no task consulted)',
            'rationale': f'Remembered abstractions from {Path(store_path).name} (sha256 '
                         f'{hashlib.sha256(Path(store_path).read_bytes()).hexdigest()[:16]}), in memory.select order, filtered to the seed rules.',
            'macros': macros, 'element_functions': []}
    assert not check(seed), check(seed)
    Path(out_path).write_text(json.dumps(seed, indent=1), encoding='utf-8')
    print(f'{len(macros)} macros from {len(chosen)} selected entries -> {out_path}')


if __name__ == '__main__':
    main(*sys.argv[1:3])
