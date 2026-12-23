"""TEXT-ABILITIES: the writer's file (format text-abilities-v1) into the frozen runner's tasks.jsonl. Added after the freeze (194d620), before any run;
no frozen file changes. For the custodian or the run machine: prints counts and hashes only, and faults without contents.

    python -I experiments/TEXT-ABILITIES/convert_v1.py TASKS_V1.json SHA256 CONSTANTS.json OUT.jsonl

CONSTANTS.json: {"format": "text-abilities-constants-v1", "constants": {"X07": ["fixed text"], ...}}: one entry for each of the 12 tests of T2, T3
and T4, the fixed texts of its rule in the order of use (T2 two, T3 one, T4 two: old, new), 1 to 8 characters each. Only arm C uses them.
Changed: type names, a single argument leaves its list, several become Pack[...]. Values, ids, pairs, roles and order stay."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

KIND = {'str': ('Str', str), 'int': ('Int', int), 'bool': ('Bool', bool)}
N_CONST = {'T2': 2, 'T3': 1, 'T4': 2}             # as in check_tasks.py
FIELDS = {'id', 'pair', 'ability', 'role', 'types', 'cases', 'hidden'}


def convert(v1, consts):
    if v1.get('format') != 'text-abilities-v1' or consts.get('format') != 'text-abilities-constants-v1': raise ValueError('format name')
    consts = consts['constants']; out = []
    need = {t['id'] for t in v1['tasks'] if t['role'] == 'test' and t['ability'] in C.GROUPS['constants']}
    if set(consts) != need: raise ValueError(f'constants: {len(need - set(consts))} tests without an entry, {len(set(consts) - need)} entries for other ids')
    for n, t in enumerate(v1['tasks'], 1):
        if set(t) != FIELDS: raise ValueError(f'task {n}: fields')
        tin, tout = t['types']['in'], t['types']['out']
        if not (isinstance(tin, list) and 1 <= len(tin) <= 3 and all(x in KIND for x in tin) and tout in KIND): raise ValueError(f'task {n}: types')
        if len(t['cases']) != 5 or len(t['hidden']) != 10: raise ValueError(f'task {n}: number of cases')

        def case(c):
            if set(c) != {'input', 'output'} or not isinstance(c['input'], list) or len(c['input']) != len(tin): raise ValueError(f'task {n}: form of a case')  # noqa: B023
            if any(type(v) is not KIND[k][1] for v, k in zip(c['input'] + [c['output']], tin + [tout])): raise ValueError(f'task {n}: a value is not of its type')  # noqa: B023
            return {'input': c['input'][0] if len(tin) == 1 else c['input'], 'output': c['output']}  # noqa: B023
        k = consts.get(t['id'], [])
        if t['id'] in need and not (isinstance(k, list) and len(k) == N_CONST[t['ability']] and all(isinstance(x, str) and 1 <= len(x) <= 8 for x in k)): raise ValueError(f'task {n}: constants')
        names = [KIND[x][0] for x in tin]
        out.append({'id': t['id'], 'pair': t['pair'], 'ability': t['ability'], 'role': t['role'], 'types': {'in': names[0] if len(names) == 1 else f'Pack[{",".join(names)}]', 'out': KIND[tout][0]},
                    'constants': k, 'cases': [case(c) for c in t['cases']], 'hidden': [case(c) for c in t['hidden']]})
    C.check_design(out)
    return out


def main(src, sha, consts, dst):
    if C.sha256(src) != sha.lower(): raise ValueError('TASKS_V1 does not have the given hash')
    ts = convert(*(json.loads(Path(p).read_text(encoding='utf-8')) for p in (src, consts)))
    with open(dst, 'x', encoding='utf-8', newline='\n') as f: f.writelines(json.dumps(t) + '\n' for t in ts)
    print(f'{len(ts)} tasks, {sum(bool(t["constants"]) for t in ts)} with constants; constants file sha256 {C.sha256(consts)}; TASKS_SHA256={C.sha256(dst)}')


if __name__ == '__main__':
    if len(sys.argv) != 5: sys.exit(__doc__)
    try: main(*sys.argv[1:])
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as e: sys.exit(f'refused: {e if type(e) is ValueError else type(e).__name__}')
