"""CAPABILITY-0: machine-generated inventory of the operators REI can actually use, per solver stage (Astra,
2026-12-20). Development material only (one captured development REI state supplies a real organism and procedural
store); no reference material.

For every operator found in any stage environment (stages.py enters each stage's own context managers):
  name; signature (input kinds, output kind; for higher-order operators the body's input / output kinds); defining
  module and function; the strict version active in the stage; availability per stage (installed / not installed).
  A WITNESS program is generated automatically from the signature and checked to execute in the operator's home stage.
  The witness then probes, empirically:
    execution     in every stage environment (ok / unknown operator / other error)
    store         rei/context.store on a private copy of the captured REI (validation runs in the store stage)
    recall        context.run in the recall stage (how stored memories are scored and reused)
    activation    the stored memory installed as an activated operator and called from the deduce stage and from the
                  decompose-v1 stage
    consolidation the library type filter (infer in the consolidate stage, as candidate_counts)
    checkpoint    the REI copy pickled and restored, the stored memory re-run in the recall stage
    native        rei.native_exec kernel status per stage (native / Python-only operator / no native kernel)
Resource limits (kernel caps, fuel, digit-built constant cost) are recorded from the code.

    py -3.12 -I capability.py OUT_DIR --capture A0_DEV_CAPTURE.pkl.gz
    py -3.12 -I capability.py --check
Writes OUT_DIR/capability_inventory.json and OUT_DIR/capability_matrix.md.
"""
import copy
import gzip
import inspect
import json
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'MBX-A0-S0-diagnostics'))
import run as D  # noqa: E402
import stages as S  # noqa: E402

IN = ['input']
XS = [[3, 1, 4, 1, 5], [9, 2, 6], [5, 3, 5, 8], [2, 7, 1, 8, 2]]


def _src(fn):
    fn = getattr(fn, '__wrapped__', fn)
    try:
        mod = inspect.getmodule(fn).__name__
    except Exception:  # noqa: BLE001
        mod = '?'
    try:
        line = inspect.getsourcelines(fn)[0][0].strip()[:110]
    except Exception:  # noqa: BLE001
        line = getattr(fn, '__name__', '?')
    return mod, line


def snapshot():
    from exnihilo import cosmos, strict
    ops = {n: {'kind': 'first-order', 'inputs': list(v[0]), 'output': v[1], 'module': _src(v[2])[0], 'definition': _src(v[2])[1]}
           for n, v in cosmos.OPS.items() if not n.startswith('d_m')}
    hi = {n: {'kind': 'higher-order', 'body_input': v[0], 'body_output': v[1], 'inputs': list(v[2]), 'output': v[3],
              'module': _src(v[4])[0], 'definition': _src(v[4])[1]} for n, v in cosmos.HIGHER.items()}
    return {**ops, **hi}, (strict._ACTIVE[-1] if strict._ACTIVE else None)


NUM_SOURCES = (['length', IN], ['sum', IN])


def arg_terms(kind):
    if kind in ('list', '*'):
        return [IN, ['zip', IN, IN]]
    if kind == 'number':
        return list(NUM_SOURCES)
    if kind == 'bool':
        return [['equal', IN, IN]]
    if kind == 'record':
        return [['histogram', IN]]
    if kind == 'text':
        return [['render', IN]]
    return []


def body_terms(fin, fout):
    if fout == 'number':
        return [IN, ['sum', IN], ['length', IN]] if fin == 'number' else [['sum', IN], ['length', IN], IN]
    if fout == 'bool':
        return [['equal', IN, IN]]
    if fout == 'list':
        return [IN, ['reverse', IN], ['pair', ['sum', IN], ['length', IN]]]
    return [IN]


def candidates(name, spec):
    import itertools
    if spec['kind'] == 'first-order':
        for args in itertools.product(*[arg_terms(k) for k in spec['inputs']]):
            yield [name, *args]
    else:
        for b in body_terms(spec['body_input'], spec['body_output']):
            for args in itertools.product(*[arg_terms(k) for k in spec['inputs']]):
                yield [name, b, *args]


def runs(p, xs=XS):
    from exnihilo.cosmos import execute
    return [execute(p, x, {}) for x in xs]


def classify_error(e):
    s = str(e)
    return 'unknown operator' if 'unknown operator' in s else f'{type(e).__name__}: {" ".join(s.split()[:4])}'


def witness(name, spec):
    """The first generated program that executes on every probe input in the current (home) environment."""
    for p in candidates(name, spec):
        try:
            outs = runs(p)
        except Exception:  # noqa: BLE001
            continue
        return p, outs
    return None, None


def native_status(p, x):
    from rei import native_exec as nx
    if not nx.ready:
        return 'native unavailable (process)'
    K = nx.kernel()
    if K is None:
        return 'no native kernel for this operator table'
    try:
        status, _v, _n = K.execute_one(p, x, None)
    except Exception as e:  # noqa: BLE001
        return f'native error: {type(e).__name__}'
    return {0: 'native', 1: 'native (raises)', 2: 'Python path (operator not native here)'}.get(status, str(status))


def inventory(cap_file):
    from exnihilo import cosmos
    from rei import context as CX
    cap = pickle.load(gzip.open(cap_file))
    rei0 = pickle.loads(cap['rei'])
    g = rei0.g
    stage_list = S.stage_names()
    envs, strict_of = {}, {}
    for st in stage_list:
        with S.stage_env(st, g=g):
            envs[st], strict_of[st] = snapshot()
    allops = {}
    for st in stage_list:
        for n, spec in envs[st].items():
            allops.setdefault(n, spec)
    home = {n: next(st for st in stage_list if n in envs[st]) for n in allops}
    out = {}
    for n in sorted(allops):
        spec = dict(allops[n])
        spec['installed_in'] = [st for st in stage_list if n in envs[st]]
        spec['home_stage'] = home[n]
        with S.stage_env(home[n], g=g):
            w, outs = witness(n, allops[n])
        spec['witness'] = w
        if w is None:
            spec['note'] = 'no generated witness executes in the home stage'
            out[n] = spec
            continue
        ex, nat = {}, {}
        for st in stage_list:
            with S.stage_env(st, g=g):
                try:
                    ok = runs(w) == outs
                    ex[st] = 'ok' if ok else 'different result'
                except Exception as e:  # noqa: BLE001
                    ex[st] = classify_error(e)
                nat[st] = native_status(w, XS[0]) if n in envs[st] else 'not installed'
        spec['execution'] = ex
        spec['native'] = nat
        list_out = all(isinstance(o, list) and all(type(v) is int for v in o) for o in outs)
        spec['list_to_int_list'] = list_out
        if list_out:
            spec['acquisition'] = acquisition(rei0, w, outs, g)
        out[n] = spec
    limits = {'MAX_NODES': cosmos.MAX_NODES, 'MAX_DEPTH': cosmos.MAX_DEPTH, 'fuel per execute (node visits)': 256,
              'expansion depth limit': 24, 'digit-built constant sizes': const_sizes()}
    return {'diagnostic': 'CAPABILITY-0 operator inventory (machine-generated; development state)',
            'stages': {st: {'operators': len(envs[st]), 'strict': strict_of[st]} for st in stage_list},
            'operators': out, 'limits': limits}


def acquisition(rei0, w, outs, g):
    from exnihilo import cosmos
    from rei import context as CX
    from rei.solver import ab_ctx
    res = {}
    rei = copy.deepcopy(rei0)
    task = {'cases': [{'input': x, 'output': o} for x, o in zip(XS, outs)]}
    rej0 = dict(rei.ctx['rejected'])
    import hashlib
    from exnihilo.cosmos import dump
    want = hashlib.sha256(dump(w).encode()).hexdigest()[:16]
    if any(e['id'] == want for e in rei.ctx['store']):
        pid, res['store'] = want, 'stored (already a memory: duplicate)'
    else:
        with S.stage_env('language'):
            pid = CX.store(rei, task, w, 'capability-probe', 'capability')
        res['store'] = 'stored' if pid else ('rejected: ' + ', '.join(
            k for k, v in rei.ctx['rejected'].items() if v != rej0.get(k, 0)))
    with S.stage_env('consolidate'):
        try:
            res['library type filter'] = 'passes' if cosmos.infer(w, 'list', {}) == 'list' else 'rejected (type)'
        except Exception as e:  # noqa: BLE001
            res['library type filter'] = 'rejected: ' + classify_error(e)
    entry = {'id': 'capprobe0000000000', 'program': w, 'deps': {}}
    for st, label in (('recall', 'recall (context.run)'), ('deduce', 'activated, called from deduce'),
                      ('reibest:decompose-v1', 'activated, called from decompose-v1')):
        with S.stage_env(st, g=g):
            try:
                if st == 'recall':
                    ok = [CX.run(rei, w, x, {}) for x in XS] == outs
                else:
                    with CX.activated(rei, [entry]) as names:
                        ok = runs([names[0], IN]) == outs
                res[label] = 'ok' if ok else 'different result'
            except Exception as e:  # noqa: BLE001
                res[label] = classify_error(e)
    if pid:
        r2 = pickle.loads(pickle.dumps(rei))
        e2 = next(e for e in r2.ctx['store'] if e['id'] == pid)
        with S.stage_env('recall'):
            try:
                res['checkpoint restore, recall'] = 'ok' if [CX.run(r2, e2['program'], x, e2['deps']) for x in XS] == outs else 'different result'
            except Exception as e:  # noqa: BLE001
                res['checkpoint restore, recall'] = classify_error(e)
    else:
        res['checkpoint restore, recall'] = 'n/a (not stored)'
    return res


def const_sizes():
    from rei.deduce import K

    def size(t):
        return 1 + sum(size(c) for c in t[1:] if isinstance(c, list))
    return {str(n): size(K(n)) for n in (0, 5, 9, 10, 13, 25, 37, 50, 99, 100, 128, 250, 999)}


def matrix_md(inv):
    stages = list(inv['stages'])
    short = {s: s.replace('reibest:', 'RB:') for s in stages}
    lines = ['# CAPABILITY-0 operator matrix (machine-generated)', '',
             'Stages: ' + ', '.join(f"{short[s]} ({v['operators']} ops, strict={v['strict']})" for s, v in inv['stages'].items()), '',
             '## Availability (I = installed) and execution of each operator\'s witness', '',
             '| operator | kind | ' + ' | '.join(short[s] for s in stages) + ' |', '|' + '---|' * (len(stages) + 2)]
    for n, sp in inv['operators'].items():
        row = []
        for s in stages:
            if s not in sp['installed_in']:
                row.append('-')
            else:
                ex = (sp.get('execution') or {}).get(s, 'no witness')
                row.append('I' if ex == 'ok' else f'I ({ex})')
        lines.append(f"| `{n}` | {sp['kind'][0]} | " + ' | '.join(row) + ' |')
    lines += ['', '## Acquisition and reuse of witnesses (list -> int list operators)', '',
              '| operator | home | store | recall | activated from deduce | activated from decompose-v1 | library filter | checkpoint |',
              '|---|---|---|---|---|---|---|---|']
    for n, sp in inv['operators'].items():
        a = sp.get('acquisition')
        if not a:
            continue
        lines.append(f"| `{n}` | {short[sp['home_stage']]} | {a['store']} | {a['recall (context.run)']} | "
                     f"{a['activated, called from deduce']} | {a['activated, called from decompose-v1']} | "
                     f"{a['library type filter']} | {a['checkpoint restore, recall']} |")
    lines += ['', '## Native execution of witnesses (where installed)', '']
    nat = {}
    for n, sp in inv['operators'].items():
        for s, v in (sp.get('native') or {}).items():
            if v != 'not installed':
                nat.setdefault(v, set()).add(n)
    for v, ns in sorted(nat.items()):
        lines.append(f'- {v}: {len(ns)} operators' + (f" ({', '.join(sorted(ns))})" if len(ns) <= 20 else ''))
    lines += ['', '## Limits', '', '```', json.dumps(inv['limits'], indent=1), '```']
    return '\n'.join(lines) + '\n'


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    D._init('native2')
    inv = inventory(D.opt('--capture'))
    (out / 'capability_inventory.json').write_text(json.dumps(inv, indent=1))
    (out / 'capability_matrix.md').write_text(matrix_md(inv), encoding='utf-8')
    print(matrix_md(inv))


def check():
    import glob
    D._init('native2')
    caps = sorted(glob.glob('D:/Repos/rei-build/a0s0-DEV/out/a0s0/DEV/caps/*.pkl.gz'))
    cap = caps[0] if caps else sys.argv[2]
    inv = inventory(cap)
    o = inv['operators']
    assert o['e_mapw']['execution']['deduce'] == 'ok', o['e_mapw']
    assert o['e_scan0']['execution']['deduce'] == 'unknown operator' and o['e_scan0']['home_stage'].startswith('reibest:')
    assert o['e_scan0']['acquisition']['store'].startswith('rejected'), o['e_scan0']['acquisition']
    assert o['reverse']['acquisition']['store'].startswith('stored') and o['reverse']['acquisition']['checkpoint restore, recall'] == 'ok'
    assert o['e_mapw']['acquisition']['store'] == 'stored' and o['e_mapn']['acquisition']['store'].startswith('rejected')
    print('capability check PASSED', len(o), 'operators;', json.dumps(o['e_scan0']['acquisition']))


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        check()
    else:
        main()
