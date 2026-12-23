"""CLASSIFY-V: kernel verification of classifier-written REI programs (CLASSIFY-BRIEF.md section 8). CUSTODIAN ONLY.
LABELLED DIAGNOSTIC: development and spent material.

The classifier writes, for each concept it judged expressible ("yes" or "with_A2"), one REI program in term syntax.
This script builds the same single-concept task as concept_screen.py (same builder, same seed), runs the program with
the kernel (exnihilo.cosmos.execute inside REI's language contexts) on the visible and hidden inputs, and reports counts:
verified, size, operators. A2's probe-only operators (e_mapS_<stat>, e_filterS_<stat>; body over [s, x]) are installed
for the verification only and removed afterwards; they are not part of REI.

Program syntax: nested lists, ['input'] is the operator's input (the whole list at top level; inside a body: the element
for h_map / h_filter, [i, x] for e_mapi / e_filteri, [left, x, right] for e_mapw / e_filterw, [s0, s1, x] for e_scan2 /
e_scan2h with body returning ['pair', a, b], [s, x] for e_mapS_* / e_filterS_*). ['lit', n] is an integer constant
(expanded to REI's digit-constant form).

    py -3.12 -I verify_programs.py PROGRAMS.jsonl --a0 A0_OUT --families FAMILY_JSON_DIR [--full CPSFULL_JSONL] [--out SUMMARY.json]
                                   [--rows ROWS.jsonl] [--errs ERRS.json]   (custodian-side detail)
    py -3.12 -I verify_programs.py --check
"""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as D  # noqa: E402
import concept_screen as CS  # noqa: E402

STATS = {'len': len, 'sum': sum, 'max': max, 'min': min, 'first': lambda l: l[0], 'last': lambda l: l[-1]}


def expand(t):
    from rei.deduce import K
    if isinstance(t, list) and t and t[0] == 'lit':
        return K(int(t[1]))
    if isinstance(t, list):
        return [expand(x) if isinstance(x, list) else x for x in t]
    return t


def size(t):
    return 1 + sum(size(x) for x in t[1:] if isinstance(x, list)) if isinstance(t, list) else 0


def ops(t, acc):
    if isinstance(t, list) and t and isinstance(t[0], str):
        acc[t[0]] += 1
        for x in t[1:]:
            ops(x, acc)
    return acc


def a2_installed():
    import contextlib
    from exnihilo import cosmos

    def num(v):
        if type(v) is not int:
            raise ValueError('number required')
        return v

    @contextlib.contextmanager
    def cm():
        added = []
        for sn, st in STATS.items():
            for name, spec in ((f'e_mapS_{sn}', ('list', 'number', ('list',), 'list',
                                                (lambda st: lambda f, x: [num(f([st(x), e])) for e in x] if x else [])(st))),
                               (f'e_filterS_{sn}', ('list', 'bool', ('list',), 'list',
                                                   (lambda st: lambda f, x: [e for e in x if f([st(x), e]) is True] if x else [])(st)))):
                if name not in cosmos.HIGHER:
                    cosmos.HIGHER[name] = spec; added.append(name)
        try:
            yield
        finally:
            for n in added:
                cosmos.HIGHER.pop(n, None)
    return cm()


def rei_best_ops():
    """REI-best's extended higher-order operators (folds, numeric, typed: e_fold0, e_reduce, e_scan0, e_fold2(h), e_map,
    e_mapn, e_filter), which REI's decomposition stage runs with; CLASSIFY-BRIEF section 3 lists them."""
    import contextlib
    from exnihilo import folds, numeric, typed
    st = contextlib.ExitStack()
    for m in (folds, numeric, typed):
        st.enter_context(m.installed())
    return st


def kernel_size(program):
    return size(expand(program))


def verify(program, task):
    """('hidden' | 'visible' | 'wrong' | 'error', size)."""
    from exnihilo.cosmos import execute
    p = expand(program)
    try:
        vis = all(execute(p, c['input'], {}) == c['output'] for c in task['cases'])
        if not vis:
            return 'wrong', size(program)
        hid = all(execute(p, c['input'], {}) == c['output'] for c in task['hidden'])
    except Exception:  # noqa: BLE001
        return 'error', size(program)
    return ('hidden' if hid else 'visible'), size(program)


def main():
    import analyst as A
    import classify_aggregate as CA
    progs = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8') if l.strip()]
    a0, fam_dir = D.opt('--a0'), D.opt('--families')
    grp = CA.groups_of(a0)
    rch = CA.reached(a0, D.opt('--full'))
    src = {}
    fams = {json.loads(l)['meta']['family'] for l in open(Path(a0) / 'acquirability.jsonl', encoding='utf-8')}
    for fam in sorted(fams):
        srcs, _ = A.load_family(fam_dir, fam)
        env = {}
        for s in srcs.values():
            exec(s, env)  # noqa: S102  (custodian-side author code)
        for label, s in srcs.items():
            src[A.op_id(fam, label, s)] = env[label]
    D._init(json.loads((Path(a0) / 'trunk_config.json').read_text())['cfg']['backend'])
    from rei.solver import ab_ctx, language
    rows = []
    with language(), ab_ctx(), rei_best_ops(), a2_installed():
        for r in progs:
            fn = src.get(r['id'])
            task = CS.make_task(fn, int(r['id'][:8], 16)) if fn else None
            if task is None:
                rows.append({'id': r['id'], 'result': 'no task'}); continue
            res, sz = verify(r['program'], task)
            err = None
            if res == 'error':
                from exnihilo.cosmos import execute
                try:
                    for c in task['cases'] + task['hidden']:
                        execute(expand(r['program']), c['input'], {})
                except Exception as e:  # noqa: BLE001
                    err = f"{type(e).__name__}: {' '.join(''.join(ch for ch in str(e) if not ch.isdigit()).split()[:3])}"
            rows.append({'id': r['id'], 'result': res, 'size': sz, 'kernel_size': kernel_size(r['program']), 'error': err,
                         'ops': dict(ops(r['program'], collections.Counter())),
                         'a2': any(k.startswith(('e_mapS_', 'e_filterS_')) for k in ops(r['program'], collections.Counter()))})

    def block(rs):
        ok = [x for x in rs if x['result'] == 'hidden']
        return {'submitted': len(rs), 'results': dict(collections.Counter(x['result'] for x in rs)),
                'hidden-valid using A2 probe ops': sum(x.get('a2', False) for x in ok),
                'size of hidden-valid programs': dict(sorted(collections.Counter(x['size'] for x in ok).items())),
                'kernel size (constants expanded) of hidden-valid programs': dict(sorted(collections.Counter(
                    x['kernel_size'] for x in ok).items())),
                'errors by kind': dict(collections.Counter(x['error'] for x in rs if x.get('error')).most_common()),
                'programs using REI-best extended operators': sum(any(k in x['ops'] for k in (
                    'e_fold0', 'e_reduce', 'e_scan0', 'e_fold2', 'e_fold2h', 'e_map', 'e_mapn', 'e_filter')) for x in rs),
                'operators in hidden-valid programs (programs naming each)': dict(collections.Counter(
                    k for x in ok for k in x['ops'] if k not in ('input', 'lit', 'd_k0', 'd_k1', 'd_k2', 'd_k3', 'd_k4', 'd_k5',
                                                                  'd_k6', 'd_k7', 'd_k8', 'd_k9')).most_common())}
    out = {'diagnostic': 'CLASSIFY-V: kernel verification of classifier-written programs (LABELLED DIAGNOSTIC; counts only)',
           'all': block(rows)}
    for g in ('never held', 'ever held'):
        out[g] = block([x for x in rows if grp.get(x['id']) == g])
    out['never held, reached by nothing (CPS / CPS-FULL)'] = block(
        [x for x in rows if grp.get(x['id']) == 'never held' and not rch.get(x['id'])])
    if D.opt('--out'):
        Path(D.opt('--out')).write_text(json.dumps(out, indent=1))
    if D.opt('--rows'):                                   # custodian-side: id / result / sizes / error kind only
        with open(D.opt('--rows'), 'w', encoding='utf-8') as f:
            for x in rows:
                f.write(json.dumps({k: x.get(k) for k in ('id', 'result', 'size', 'kernel_size', 'error')}) + '\n')
    if D.opt('--errs'):
        Path(D.opt('--errs')).write_text(json.dumps(dict(collections.Counter(x['error'] for x in rows if x.get('error'))), indent=1))
    print(json.dumps(out, indent=1))


def check():
    D._init('native2')
    from rei.solver import ab_ctx, language
    X = ['input']
    cases = {
        'k01': (lambda xs: [3 * v + 2 for v in xs], ['h_map', ['add', ['d_mul', X, ['lit', 3]], ['lit', 2]], X], 'hidden'),
        'k05': (lambda xs: [xs[i] + (xs[i + 1] if i + 1 < len(xs) else xs[i]) for i in range(len(xs))],
                ['e_mapw', ['add', ['d_nth', X, ['lit', 1]], ['d_last', X]], X], 'hidden'),
        'k06': (lambda xs: [v + i for i, v in enumerate(xs)], ['e_mapi', ['add', ['d_head', X], ['d_last', X]], X], 'hidden'),
        'k03': (lambda xs: [v for v in xs if v * len(xs) > sum(xs)], None, 'skip'),
        'k10': (lambda xs: [v if v > 10 else -v for v in xs],
                ['h_map', ['d_ifn', ['d_gt', X, ['lit', 10]], X, ['subtract', ['lit', 0], X]], X], 'hidden'),
        'A2': (lambda xs: [v - max(xs) for v in xs], ['e_mapS_max', ['subtract', ['d_last', X], ['d_head', X]], X], 'hidden'),
        'wrong': (lambda xs: [3 * v + 2 for v in xs], ['h_map', ['add', ['d_mul', X, ['lit', 3]], ['lit', 1]], X], 'wrong'),
        'overfit': (lambda xs: [v for v in xs if v > 25], ['h_filter', ['d_gt', X, ['lit', 30]], X], None),
        'fold scan0': (lambda xs: [sum(xs[:k + 1]) for k in range(len(xs))], ['e_scan0', ['add', ['d_head', X], ['d_last', X]], X], 'hidden'),
        'typed e_mapn over pairs': (lambda xs: [a + b for a, b in zip(xs, xs[::-1])],
                                    ['e_mapn', ['add', ['d_head', X], ['d_last', X]], ['zip', X, ['reverse', X]]], 'hidden'),
    }
    got = {}
    with language(), ab_ctx(), rei_best_ops(), a2_installed():
        for k, (fn, prog, want) in cases.items():
            if prog is None:
                continue
            res, sz = verify(prog, CS.make_task(fn, 5))
            got[k] = (res, sz)
            if want:
                assert res == want, (k, res)
    from exnihilo import cosmos
    assert not any(n.startswith('e_mapS_') for n in cosmos.HIGHER), 'A2 probe operators must be removed afterwards'
    # REI-best operators are installed: a fold verifies, and typed e_mapn consumes zip's pairs
    print('verify_programs check PASSED', json.dumps(got))


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        check()
    else:
        main()
