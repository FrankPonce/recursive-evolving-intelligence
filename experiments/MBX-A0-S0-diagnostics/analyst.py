"""Analyst-side diagnostic for A0's unresolved failures (Astra's reviews of 7c16e43 and 0d0f27d). CUSTODIAN ONLY.

The authors' reference concepts and task code are read HERE, for diagnostic interventions only, on development and
spent material (LABELLED DIAGNOSTIC). Nothing derived from them enters REI's learned state: every intervention is a
private branch of a captured pre-task state (rei/intervene.py), discarded afterwards. Outputs hold task keys, labels,
flags and counts only (no programs, cases, values or reference code); errors carry only the exception type and this
repository's frames.

    py -3.12 -I analyst.py A0_OUT --families FAMILY_JSON_DIR [--workers 8] [--limit N]

Family JSON (as experiments/ORACLE-1-factorial/oracle.py): {'concepts': {'c1': 'def c1(xs): ...'}, 'tasks':
[{'id': ..., 'code': 'def f(xs): ...'}]}.

Interventions on every binding A0 task that ACT left hidden-unsolved, at its captured state:
  R16       ACT's activation at 16x the allowance (search reach without added knowledge; A0 tested 4x)
  K_TASK    ACT's top 4 + the task's own reference concepts as extra activated operators
  K_ALL     ACT's top 4 + all of the family's concepts
  K_TASK4, K_TASK16    K_TASK at 4x and 16x
Injected operator names are a stable digest of (family, concept label, concept definition), so identically labelled
concepts of different families never share a name or a process-level cache entry (regression: analyst_check.py).
Hidden validity is judged by intervene.branch (main c241860) after the charged solve has exited and before the patches
are restored: uncharged, after acceptance, with the injected operators still present. Every judged branch must report
hidden_uncharged = True (else the task errors). Positive control at the budget boundary: analyst_check.py. No hidden
verdict influences any program or trajectory.

Evidence (all flags are kept; the primary label only orders them):
  knowledge_access      K_TASK or K_ALL solves (hidden) at 1x       k_task_1x / k_all_only (K_ALL but not K_TASK:
                                                                     the reference decomposition is not shown to explain it)
  search_reach          R16 solves, or A0's ACTx4 did
  combined              only K_TASK4 / K_TASK16 solve (knowledge AND more search needed)
  expressibility_demonstrated    some intervention (here or in A0) found a hidden-valid program
  unresolved            nothing solves; with: reference shape (chain / concat / zip / other) and non-unary use as
                        EXPLANATORY features, never as proof of a language limitation
  wrong_generalization  some A0 branch found a visible-fit program that fails the hidden cases
Primary labels: knowledge-access headroom demonstrated; search-reach headroom demonstrated; combined knowledge/search
headroom; selection headroom demonstrated (A0); unresolved compositional limitation (chain reference, knowledge and
16x given); possible parameterization limitation (non-unary reference use, unresolved); genuinely unknown (incl.
unresolved non-chain references). 'Expressibility limitation established' is never assigned automatically: it needs
an analyst's proof, not a failed finite search.

Operator coverage of the task's reference concepts, by level (finite behavioral matching, NOT verified semantic
equivalence): present (some retained memory, memory dependency or library entry reproduces the concept on the values
the reference applies it to, visible inputs); probe-supported (also on independently generated probe inputs whose
expected outputs come from the reference function); executable (an in-scope memory or registry entry, runnable in the
current context); searchable (a library entry in the working vocabulary, or a memory in ACT's activation set);
selected (a memory in ACT's activation set); used (called by an accepted A0 branch program).
"""
import gzip
import hashlib
import json
import multiprocessing as mp
import pickle
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as D  # noqa: E402

N_PROBES = 12


def shape(code):
    src = code.strip()
    if re.fullmatch(r'def f\(xs\):\s*return (?:c\d\()+xs\)+', src):
        return 'chain'
    return 'zip' if 'zip' in src else ('concat' if ' + ' in src else 'other')


def nonunary(code):
    return bool(re.search(r'c\d\([^()]*,', code) or 'lambda' in code)


def depth(code):
    return len(re.findall(r'\bc\d\(', code))


def used_concepts(code, names):
    return [c for c in names if re.search(rf'\b{c}\(', code)]


def op_id(family, c, src):
    """Stable digest of (family, label, definition): the injected operator's identity."""
    return hashlib.sha256(f'analyst-concept\x1f{family}\x1f{c}\x1f{src}'.encode()).hexdigest()[:16]


def concept_op(env, c):
    def fn(x):
        try:
            y = env[c](list(x))
        except Exception as e:  # noqa: BLE001  (author code: any failure is an operator error)
            raise ValueError(f'concept failure: {type(e).__name__}')
        if not (isinstance(y, list) and all(type(v) is int for v in y)):
            raise ValueError('not an int list')
        return y
    return fn


def synthetic(family, c, src):
    h = op_id(family, c, src)
    return {'id': h, 'concept': c, 'deps': {}, 'program': ['d_m' + h[:10], ['input']]}   # fields _solve_ctx reads


def knowledge_branch(cap, env, family, srcs, concepts, scale, judge=True):
    """ACT's top 4 + concept operators as activated memories. Hidden validity is judged by intervene.branch itself after
    the charged solve has exited (uncharged, after acceptance) but before the patches are restored, so the injected
    operators still exist (main c241860). Returns (fit, hidden_ok, units, accepted, contaminated, program hash,
    hidden_uncharged, effective allowance units)."""
    import contextlib
    from exnihilo import cosmos
    from rei import context as CX
    from rei import intervene as I
    syn = [synthetic(family, c, srcs[c]) for c in concepts]
    real_activated = CX.activated

    def act_set(rei, task, ranked):
        return list(ranked[:4]) + syn

    @contextlib.contextmanager
    def activated(rei, entries):
        real = [e for e in entries if 'concept' not in e]
        added = []
        for e in entries:
            if 'concept' in e:
                n = 'd_m' + e['id'][:10]
                if n not in cosmos.OPS:
                    cosmos.OPS[n] = (('list',), 'list', concept_op(env, e['concept'])); added.append(n)
        try:
            with real_activated(rei, real) as names:
                yield list(names) + ['d_m' + e['id'][:10] for e in entries if 'concept' in e]
        finally:
            for n in added:
                cosmos.OPS.pop(n, None)
    b = I.branch(cap, patches=[(CX, 'activation_set', act_set), (CX, 'activated', activated)], hidden=judge,
                 seconds_scale=scale)
    s = b['solve'] or {}
    if judge and b['program'] is not None and b.get('hidden_uncharged') is not True:
        raise RuntimeError('hidden evaluation was charged: intervene.branch reported hidden_uncharged != True')
    return (b['program'] is not None, bool(b.get('hidden_ok')), s.get('units'), s.get('accepted'), b['contaminated'],
            b['program'], b.get('hidden_uncharged'), s.get('allowance_units'))


def applied_values(env, code, names, inputs):
    log = {c: [] for c in names}
    loc = dict(env)
    for c in names:
        loc[c] = (lambda c: lambda xs: (log[c].append(list(xs)), env[c](xs))[1])(c)
    exec(code, loc)  # noqa: S102  (custodian-side author code)
    for x in inputs:
        try:
            loc['f'](list(x))
        except Exception:  # noqa: BLE001
            pass
    return log


def probes(seed, n=N_PROBES):
    rng = random.Random(seed)
    return [[rng.randrange(0, 20) for _ in range(rng.randrange(3, 9))] for _ in range(n)]


def coverage(cap, env, code, used, act_ids, accepted_calls, family):
    """Per-level operator coverage counts of the task's reference concepts (finite behavioral matching)."""
    lv = {k: 0 for k in LEVELS}
    for c, levels in concept_levels(cap, env, code, used, act_ids, accepted_calls, family).items():
        for k in LEVELS:
            lv[k] += bool(levels and levels[k])
    return lv


LEVELS = ('present', 'probe_supported', 'executable', 'searchable', 'selected', 'used')


def concept_levels(cap, env, code, used, act_ids, accepted_calls, family):
    """Per concept of the task's reference: None when the reference never applies it to the visible inputs, else a
    dict of coverage levels (all False when no retained candidate reproduces it)."""
    from exnihilo.cosmos import dump
    from rei import context as CX
    from rei.solver import ab_ctx, language
    rei = pickle.loads(cap['rei']); task = pickle.loads(cap['task'])
    vals = applied_values(env, code, used, [c['input'] for c in task['cases']])
    reg = rei.ctx.get('registry', {})
    vocab = set(CX.working(rei)) if getattr(rei, 'ctx', None) else set()
    scope_ids = {e['id'] for e in CX.scope_entries(rei)}
    cands = []                                         # (kind, name or id, program, deps)
    for e in rei.ctx['store']:
        cands.append(('memory', e['id'], e['program'], e['deps']))
        for n, body in e.get('deps', {}).items():
            cands.append(('memory_dep', n, body, CX.deps_of(rei, body)))
    for n in reg:
        cands.append(('library', n, [n, ['input']], CX.deps_of(rei, [n, ['input']])))
    out = {}
    with language(), ab_ctx():
        for c in used:
            out[c] = None
            if not vals[c]:
                continue
            lv = out[c] = {k: False for k in LEVELS}
            want = [dump(env[c](list(v))) for v in vals[c]]
            pr = []
            for p in probes(int(op_id(family, c, '')[:8], 16)):
                try:
                    pr.append((p, dump(env[c](list(p)))))
                except Exception:  # noqa: BLE001
                    continue
            hits = []
            for kind, ident, prog, deps in cands:
                try:
                    if all(dump(CX.run(rei, prog, v, deps)) == w for v, w in zip(vals[c], want)):
                        hits.append((kind, ident, prog, deps))
                except Exception:  # noqa: BLE001
                    continue
            if not hits:
                continue
            lv['present'] = True

            def probe_ok(prog, deps):
                try:
                    return len(pr) >= 5 and all(dump(CX.run(rei, prog, p, deps)) == w for p, w in pr)
                except Exception:  # noqa: BLE001
                    return False
            lv['probe_supported'] = any(probe_ok(p, d) for _, _, p, d in hits)
            lv['executable'] = any((k == 'memory' and i in scope_ids) or k == 'library' for k, i, _, _ in hits)
            lv['searchable'] = any((k == 'library' and i in vocab) or (k == 'memory' and i in act_ids) for k, i, _, _ in hits)
            lv['selected'] = any(k == 'memory' and i in act_ids for k, i, _, _ in hits)
            lv['used'] = any((k == 'memory' and ('d_m' + i[:10]) in accepted_calls) or (k == 'library' and i in accepted_calls)
                             for k, i, _, _ in hits)
    return out


def a0_class(r):
    B = {}
    for b in r['branches']:
        B.setdefault(b['kind'], []).append(b)
    act = B['ACT'][0]
    h = lambda b: bool(b.get('hidden_ok'))  # noqa: E731
    if any(h(b) for b in B.get('SLOT4', [])) or any(h(b) for b in B.get('RANDOM', []) if len(set(b['ids']) - set(act['ids'])) == 1):
        return 'ranking'
    if any(h(b) for b in B.get('OUTSIDE', [])):
        return 'retrieval'
    if any(h(b) for b in B.get('PAIR', []) + B.get('RANDOM', [])):
        return 'combination'
    if any(h(b) for b in B.get('ACTx4', [])):
        return 'search reach'
    return 'unknown'


def safe_error():
    """Exception type and repository frames only (paths relative to rei/, experiments/ or engine/, wherever the
    checkout lives): no values, cases or reference code."""
    import traceback as tb
    et, ev, etb = sys.exc_info()
    frames = []
    for f in tb.extract_tb(etb):
        p = f.filename.replace('\\', '/')
        for root in ('/rei/', '/experiments/', '/engine/'):
            if root in p:
                frames.append(f'{root.strip("/")}/{p.split(root, 1)[1]}:{f.lineno} {f.name}'); break
    return {'type': et.__name__ if et else None, 'frames': frames[-8:]}


def load_family(fam_dir, family):
    """Both family formats. Custodian format: {'family', 'concepts': {name: code}, 'sessions': {'A': [task], 'B':
    [task]}} with tasks {'id', 'level', 'uses', 'code'}; ORACLE-1 format: {'concepts', 'tasks': [{'id', 'code'}]}.
    Returns (concept sources, {session letter or '': {task id: task}})."""
    fam = json.load(open(Path(fam_dir) / f'{family}.json', encoding='utf-8-sig'))
    if 'sessions' in fam:
        by = {str(k): {t['id']: t for t in v} for k, v in fam['sessions'].items()}
    else:
        by = {'': {t['id']: t for t in fam['tasks']}}
    return dict(fam['concepts']), by


def find_task(by, task_id, session_name):
    """The task by id, preferring the session whose letter ends the capture's session name (e.g. 'F6A' -> 'A'), so
    ids repeated across sessions cannot be confused."""
    letter = (session_name or '')[-1:]
    if letter in by and task_id in by[letter]:
        return by[letter][task_id], letter
    hits = [(k, v[task_id]) for k, v in by.items() if task_id in v]
    if len(hits) == 1:
        return hits[0][1], hits[0][0]
    return None, ('ambiguous' if hits else None)


def one(args):
    rec, fam_dir = args
    try:
        from rei import intervene as I
        m = rec['meta']
        srcs, by = load_family(fam_dir, m['family'])
        env = {}
        for s in srcs.values():
            exec(s, env)  # noqa: S102  (custodian-side author code, as ORACLE-1)
        ftask, letter = find_task(by, m['task_id'], m.get('session'))
        code = ftask.get('code') if ftask else None
        names = sorted(srcs)
        out = {'key': rec['key'], 'meta': m, 'diagnostic': 'LABELLED DIAGNOSTIC (analyst-side)'}
        B = {}
        for b in rec['branches']:
            B.setdefault(b['kind'], []).append(b)
        out['a0_class'] = rec['a0_class']
        out['wrong_generalization'] = any(b['program'] is not None and not b.get('hidden_ok') for bs in B.values() for b in bs)
        out['task_lookup'] = letter
        if code is None:
            out['primary'] = 'genuinely unknown'; out['note'] = f'no reference code for this task ({letter})'; return out
        out['shape'], out['nonunary'], out['depth'] = shape(code), nonunary(code), depth(code)
        from_code = used_concepts(code, names)
        uses = [c for c in (ftask.get('uses') or []) if c in srcs]
        used = sorted(uses) if uses else from_code          # the family file's own declaration wins when present
        out['used_concepts'] = len(used)
        out['uses_source'] = 'uses' if uses else 'code'
        out['uses_agree_with_code'] = (set(uses) == set(from_code)) if uses else None
        with gzip.open(rec['file'], 'rb') as fh:
            cap = pickle.load(fh)
        act_ids = set(B['ACT'][0]['ids'])
        accepted_calls = set()
        for bs in B.values():
            for b in bs:
                if b['program'] is not None:
                    accepted_calls |= set((b.get('knowledge') or {}).get('calls') or [])
        out['coverage'] = coverage(cap, env, code, used, act_ids, accepted_calls, m['family'])
        r16 = I.branch(cap, activation=B['ACT'][0]['ids'], seconds_scale=16)
        res = {'R16': {'fit': r16['program'] is not None, 'hidden_ok': bool(r16.get('hidden_ok')),
                       'units': (r16['solve'] or {}).get('units'), 'contaminated': r16['contaminated']}}
        for name, cs, sc in (('K_TASK', used, 1), ('K_ALL', names, 1), ('K_TASK4', used, 4), ('K_TASK16', used, 16)):
            fit, ok, units, acc, contam, _, unch, allow = knowledge_branch(cap, env, m['family'], srcs, cs, sc)
            res[name] = {'fit': fit, 'hidden_ok': ok, 'units': units, 'accepted': acc, 'contaminated': contam,
                         'hidden_uncharged': unch, 'allowance_units': allow}
        out['interventions'] = res
        h = lambda k: res[k]['hidden_ok']  # noqa: E731
        f = out['flags'] = {
            'k_task_1x': h('K_TASK'), 'k_all_only': h('K_ALL') and not h('K_TASK'),
            'knowledge_access': h('K_TASK') or h('K_ALL'),
            'search_reach': h('R16') or rec['a0_class'] == 'search reach',
            'combined': (h('K_TASK4') or h('K_TASK16')) and not (h('K_TASK') or h('K_ALL') or h('R16')),
            'selection_a0': rec['a0_class'] in ('ranking', 'retrieval', 'combination'),
            'wrong_generalization': out['wrong_generalization']}
        f['expressibility_demonstrated'] = any(v['hidden_ok'] for v in res.values()) or f['selection_a0'] or f['search_reach']
        f['unresolved'] = not f['expressibility_demonstrated']
        if f['knowledge_access']:
            p = 'knowledge-access headroom demonstrated'
        elif f['search_reach']:
            p = 'search-reach headroom demonstrated'
        elif f['combined']:
            p = 'combined knowledge/search headroom'
        elif f['selection_a0']:
            p = 'selection headroom demonstrated (A0)'
        elif out['nonunary']:
            p = 'possible parameterization limitation'
        elif out['shape'] == 'chain':
            p = 'unresolved compositional limitation'
        else:
            p = 'genuinely unknown'
        out['primary'] = p
        return out
    except BaseException:  # noqa: BLE001
        return {'key': rec.get('key'), 'error': safe_error()}


def main():
    out = Path(sys.argv[1]).resolve()
    fam_dir = D.opt('--families')
    if not fam_dir:
        raise SystemExit('--families FAMILY_JSON_DIR is required (custodian path)')
    sample = {t['key']: t for t in json.loads((out / 'sample.json').read_text())['a0']['tasks']}
    recs = []
    for l in open(out / 'a0.jsonl', encoding='utf-8'):
        r = json.loads(l)
        if 'error' in r or not r.get('verified') or not r.get('binding'):
            continue
        if next(b for b in r['branches'] if b['kind'] == 'ACT').get('hidden_ok'):
            continue
        r['file'] = D.resolve_cap(out, sample[r['key']]['file'])     # recorded path, else A0_OUT/caps/<basename>
        r['a0_class'] = a0_class(r)
        recs.append(r)
    if D.opt('--limit'):
        recs = recs[:int(D.opt('--limit'))]
    backend = json.loads((out / 'trunk_config.json').read_text())['cfg']['backend']
    path = out / 'analyst.jsonl'
    with mp.get_context('spawn').Pool(int(D.opt('--workers', 4)), initializer=D._init, initargs=(backend,)) as pool, \
            path.open('w', encoding='utf-8') as f:
        for r in pool.imap_unordered(one, [(r, fam_dir) for r in recs]):
            f.write(json.dumps(r) + '\n'); f.flush()
    labels, flags, cov = {}, {}, {}
    for l in open(path, encoding='utf-8'):
        r = json.loads(l)
        lb = r.get('primary', 'ERROR')
        labels[lb] = labels.get(lb, 0) + 1
        for k, v in (r.get('flags') or {}).items():
            flags[k] = flags.get(k, 0) + bool(v)
        for k, v in (r.get('coverage') or {}).items():
            cov[k] = cov.get(k, 0) + v
    summary = {'diagnostic': 'MBX-A0 analyst-side taxonomy (LABELLED DIAGNOSTIC; development or spent material)',
               'tasks': sum(labels.values()), 'primary labels': labels, 'flag counts (non-exclusive)': flags,
               'coverage levels (summed over tasks; finite behavioral matching)': cov}
    (out / 'analyst_summary.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
