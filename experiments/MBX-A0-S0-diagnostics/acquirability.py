"""Acquirability of the concepts REI lacked (evidence for CTX-2 Track N / ACQUIRE-1). CUSTODIAN ONLY. LABELLED
DIAGNOSTIC: development and spent material.

For every task in analyst.py's output (binding A0 tasks that ACT left hidden-unsolved), each of the task's reference
concepts is classified by whether REI held it at the captured pre-task state (analyst.concept_levels: finite
behavioral matching against retained memories, their dependencies and library entries) and by REI's EARLIER
exposure to it in the same trajectory: the earlier tasks of the same family (earlier sessions and earlier in the same
session) whose reference uses the concept, and whether REI solved any of them (hidden-valid, the trunk's own row).

Classes of a concept that is NOT held:
  never_exposed       no earlier task of the family used it: experience could not have taught it (curriculum,
                      transfer or invention needed)
  exposed_unsolved    used by earlier tasks, none of which REI solved: acquisition blocked by failing those tasks
                      (search during learning; S0's cascade is about this)
  exposed_solved      REI solved an earlier task that used it but retained nothing reproducing it: the concept was
                      not extracted from REI's own solution (abstraction / library learning, consolidation)
Held concepts are counted by exposure too (held_exposed_solved, held_other). No hidden verdict is used except the
trunk's own recorded per-task outcome; nothing here enters any learned state. Output: counts per task and aggregates
(no programs, values, cases, concept code or labels).

    py -3.12 -I acquirability.py A0_OUT --families FAMILY_JSON_DIR [--analyst ANALYST_JSONL] [--workers 2] [--limit N]
    py -3.12 -I acquirability.py --check CAPTURE.pkl.gz      (fake families and synthetic trunk rows only)

A0_OUT must contain sample.json and trunk/<stream>/sessions/<job>/s<i>.r0.json (the trunk's runner rows), and the
captures (recorded path or A0_OUT/caps/<basename>).
"""
import collections
import glob
import gzip
import json
import multiprocessing as mp
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as D  # noqa: E402
import analyst as A  # noqa: E402

CLASSES = ('never_exposed', 'exposed_unsolved', 'exposed_solved', 'held_exposed_solved', 'held_other', 'not_applied')


def trunk_rows(out):
    """{stream: [row, ...]} in execution order (session index, then row order), learning and exam rows alike."""
    res = {}
    for d in sorted(glob.glob(str(Path(out) / 'trunk' / '*' / 'sessions' / '*'))):
        files = sorted(glob.glob(str(Path(d) / 's*.r0.json')), key=lambda p: int(Path(p).name[1:].split('.')[0]))
        for f in files:
            s = json.loads(Path(f).read_text())
            res.setdefault(s['stream'], []).extend(dict(r, si=s['si'], session=s['session'], identity=s['identity'])
                                                   for r in s['rows'])
    return res


def row_phase(capture_phase):
    """The runner row's phase for a capture phase: a task can occur twice in a session (cold, then as a learning task
    after L0), so the target row is located by (session index, task id, phase)."""
    p = capture_phase or ''
    return 'learn' if p.startswith('learn') else ('cold' if p == 'cold' else 'eval')


def earlier_exposure(rows, meta, by, concepts):
    """For each concept label: (earlier family tasks using it, of which solved hidden-valid by the trunk)."""
    ph = row_phase(meta.get('phase'))
    pos = [i for i, r in enumerate(rows) if r['si'] == meta['si'] and r['task'] == meta['task_id'] and r['phase'] == ph]
    if len(pos) != 1:
        raise RuntimeError(f"target task located {len(pos)} times in the trunk rows (session index, task id, phase)")
    pos = pos[0]
    exp = {c: [0, 0] for c in concepts}
    for r in rows[:pos]:
        if r['identity'] != meta['family']:
            continue
        t, _ = A.find_task(by, r['task'], r['session'])
        if not t:
            continue
        for c in set(t.get('uses') or []) & set(concepts):
            exp[c][0] += 1
            exp[c][1] += bool(r.get('hidden_ok'))
    return exp


def exposure_detail(rows, meta, by, concepts):
    """Per concept: earlier same-family exposures split by whether the concept was the task's ONLY reference concept
    (isolated) and by phase (learning vs exam): counts seen / solved for 'isolated', 'learning', 'isolated_learning'."""
    ph = row_phase(meta.get('phase'))
    pos = [i for i, r in enumerate(rows) if r['si'] == meta['si'] and r['task'] == meta['task_id'] and r['phase'] == ph][0]
    det = {c: {k: [0, 0] for k in ('isolated', 'learning', 'isolated_learning')} for c in concepts}
    for r in rows[:pos]:
        if r['identity'] != meta['family']:
            continue
        t, _ = A.find_task(by, r['task'], r['session'])
        if not t:
            continue
        uses = set(t.get('uses') or [])
        for c in uses & set(concepts):
            iso, learn, ok = len(uses) == 1, r['phase'] == 'learn', bool(r.get('hidden_ok'))
            for k, on in (('isolated', iso), ('learning', learn), ('isolated_learning', iso and learn)):
                if on:
                    det[c][k][0] += 1; det[c][k][1] += ok
    return det


def fine_class(cls, det):
    """Refines a missing concept's exposure class by its best learning opportunity."""
    if cls == 'exposed_unsolved':
        if det['isolated'][0]:
            return 'unsolved: failed a task using the concept alone'
        if det['learning'][0]:
            return 'unsolved: met only in composite learning tasks'
        return 'unsolved: met only in composite exam tasks'
    if cls == 'exposed_solved':
        return 'solved: solved a task using the concept alone' if det['isolated'][1] else 'solved: solved only composite tasks'
    return None


def coarse(cls):
    return {'never_exposed': 'missing', 'exposed_unsolved': 'missing', 'exposed_solved': 'missing',
            'held_exposed_solved': 'held', 'held_other': 'held'}.get(cls, 'not applied')


def concept_audit_summary(rs):
    """Distinct concepts (digest of family, label, definition): 'ever held' if held at any audited task, else 'never
    held'; construct frequencies per group (share of distinct concepts with the construct)."""
    seen = {}
    for r in rs:
        for e in r.get('concept_audit') or []:
            d = seen.setdefault(e['id'], {'held': False, 'constructs': e['constructs']})
            d['held'] |= e['class'] == 'held'
    out = {}
    for grp in ('ever held', 'never held'):
        cs = [d['constructs'] for d in seen.values() if d['held'] == (grp == 'ever held')]
        cnt = collections.Counter(c for x in cs for c in x)
        out[grp] = {'distinct concepts': len(cs), 'constructs (share)': {k: round(v / max(1, len(cs)), 2) for k, v in cnt.most_common()}}
    return out


def classify(levels, exposure):
    if levels is None:
        return 'not_applied'
    seen, solved = exposure
    if levels['present']:
        return 'held_exposed_solved' if solved else 'held_other'
    if not seen:
        return 'never_exposed'
    return 'exposed_solved' if solved else 'exposed_unsolved'


def one(args):
    rec, cap_file, fam_dir, rows = args
    try:
        m = rec['meta']
        srcs, by = A.load_family(fam_dir, m['family'])
        env = {}
        for s in srcs.values():
            exec(s, env)  # noqa: S102  (custodian-side author code, as analyst.py)
        ftask, _ = A.find_task(by, m['task_id'], m.get('session'))
        code = ftask.get('code') if ftask else None
        if code is None:
            return {'key': rec['key'], 'note': 'no reference code'}
        uses = [c for c in (ftask.get('uses') or []) if c in srcs]
        used = sorted(set(uses)) if uses else A.used_concepts(code, sorted(srcs))
        with gzip.open(cap_file, 'rb') as fh:
            cap = pickle.load(fh)
        levels = A.concept_levels(cap, env, code, used, set(), set(), m['family'])
        exp = earlier_exposure(rows, m, by, used)
        cls = collections.Counter(classify(levels[c], exp[c]) for c in used)
        det = exposure_detail(rows, m, by, used)
        fine = collections.Counter(f for f in (fine_class(classify(levels[c], exp[c]), det[c]) for c in used) if f)
        from expressibility import constructs as _constructs
        concept_audit = [{'id': A.op_id(m['family'], c, srcs[c]), 'class': coarse(classify(levels[c], exp[c])),
                          'constructs': _constructs(srcs[c], [])} for c in used]
        return {'key': rec['key'], 'meta': m, 'primary': rec.get('primary'), 'concepts': len(used),
                'classes': {k: cls.get(k, 0) for k in CLASSES}, 'fine': dict(fine), 'concept_audit': concept_audit,
                'present_matches_analyst': (sum(bool(v and v['present']) for v in levels.values())
                                            == (rec.get('coverage') or {}).get('present'))}
    except BaseException:  # noqa: BLE001
        return {'key': rec.get('key'), 'error': A.safe_error()}


def summarize(rs):
    ok = [r for r in rs if 'classes' in r]
    tot = collections.Counter()
    by_label = collections.defaultdict(collections.Counter)
    task_kind = collections.Counter()
    fine = collections.Counter()
    fine_rec = collections.Counter()
    for r in ok:
        fine.update(r.get('fine') or {})
        if r['primary'] in ('knowledge-access headroom demonstrated', 'combined knowledge/search headroom'):
            fine_rec.update(r.get('fine') or {})
        tot.update(r['classes'])
        by_label[r['primary']].update(r['classes'])
        c = r['classes']
        missing = c['never_exposed'] + c['exposed_unsolved'] + c['exposed_solved']
        if not missing:
            task_kind['nothing missing'] += 1
        elif c['never_exposed'] == missing:
            task_kind['every missing concept never exposed'] += 1
        elif c['exposed_solved']:
            task_kind['some missing concept was in an earlier SOLVED task'] += 1
        else:
            task_kind['missing concepts exposed only in unsolved tasks (or mixed with never exposed)'] += 1
    return {'diagnostic': 'acquirability of reference concepts (LABELLED DIAGNOSTIC; analyst-side)',
            'tasks': len(ok), 'errors': sum('error' in r for r in rs), 'no_reference': sum('note' in r for r in rs),
            'present_mismatch_vs_analyst': sum(not r['present_matches_analyst'] for r in ok),
            'concept classes (instances)': dict(tot), 'tasks by missing-concept exposure': dict(task_kind),
            'missing concepts by best earlier opportunity (instances)': dict(fine),
            'same, knowledge-recoverable tasks only': dict(fine_rec),
            'concept classes by primary label': {k: dict(v) for k, v in sorted(by_label.items())},
            'concept-introduction audit (distinct concepts)': concept_audit_summary(ok)}


def main():
    out = Path(sys.argv[1]).resolve()
    fam_dir = D.opt('--families')
    if not fam_dir:
        raise SystemExit('--families FAMILY_JSON_DIR is required (custodian path)')
    an = Path(D.opt('--analyst', str(out / 'analyst.jsonl')))
    recs = [json.loads(l) for l in open(an, encoding='utf-8')]
    recs = [r for r in recs if 'error' not in r and r.get('meta')]
    if D.opt('--limit'):
        recs = recs[:int(D.opt('--limit'))]
    sample = {t['key']: t for t in json.loads((out / 'sample.json').read_text())['a0']['tasks']}
    rows = trunk_rows(out)
    missing = {r['meta']['stream'] for r in recs} - set(rows)
    if missing:
        raise SystemExit(f'no trunk rows for streams {sorted(missing)} under {out}/trunk')
    jobs = [(r, D.resolve_cap(out, sample[r['key']]['file']), fam_dir, rows[r['meta']['stream']]) for r in recs]
    backend = json.loads((out / 'trunk_config.json').read_text())['cfg']['backend']
    path = out / 'acquirability.jsonl'
    res = []
    with mp.get_context('spawn').Pool(int(D.opt('--workers', 2)), initializer=D._init, initargs=(backend,)) as pool, \
            path.open('w', encoding='utf-8') as f:
        for r in pool.imap_unordered(one, jobs):
            f.write(json.dumps(r) + '\n'); f.flush(); res.append(r)
    summary = summarize(res)
    (out / 'acquirability_summary.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def check(cap_file):
    """Fake family and synthetic trunk rows: exposure ordering, family filter, session-letter lookup, classes."""
    by = {'A': {'T1': {'id': 'T1', 'uses': ['c1']}, 'T2': {'id': 'T2', 'uses': ['c2']}},
          'B': {'T1': {'id': 'T1', 'uses': ['c3']}, 'T9': {'id': 'T9', 'uses': ['c1', 'c2', 'c3', 'c4']}}}
    rows = [{'si': 0, 'session': 'XA', 'identity': 'X', 'task': 'T1', 'hidden_ok': True},
            {'si': 0, 'session': 'XA', 'identity': 'X', 'task': 'T2', 'hidden_ok': False},
            {'si': 1, 'session': 'YA', 'identity': 'Y', 'task': 'T1', 'hidden_ok': True},    # other family: ignored
            {'si': 2, 'session': 'XB', 'identity': 'X', 'task': 'T9', 'hidden_ok': False},   # the target
            {'si': 2, 'session': 'XB', 'identity': 'X', 'task': 'T1', 'hidden_ok': True}]    # later: ignored
    for r in rows:
        r['phase'] = 'learn'
    rows.insert(3, {'si': 2, 'session': 'XB', 'identity': 'X', 'task': 'T9', 'hidden_ok': False, 'phase': 'cold'})
    exp = earlier_exposure(rows, {'si': 2, 'task_id': 'T9', 'family': 'X', 'phase': 'learn_L2'}, by, ['c1', 'c2', 'c3', 'c4'])
    assert exp == {'c1': [2, 1], 'c2': [2, 0], 'c3': [1, 0], 'c4': [1, 0]}, exp      # its own earlier cold attempt counts
    exp = earlier_exposure(rows, {'si': 2, 'task_id': 'T9', 'family': 'X', 'phase': 'cold'}, by, ['c1', 'c2', 'c3', 'c4'])
    assert exp == {'c1': [1, 1], 'c2': [1, 0], 'c3': [0, 0], 'c4': [0, 0]}, exp
    by['A']['T2']['uses'] = ['c2', 'c4']                     # T2 becomes composite
    det = exposure_detail(rows, {'si': 2, 'task_id': 'T9', 'family': 'X', 'phase': 'cold'}, by, ['c1', 'c2', 'c3', 'c4'])
    assert det['c1']['isolated'] == [1, 1] and det['c1']['isolated_learning'] == [1, 1], det
    assert det['c2']['isolated'] == [0, 0] and det['c2']['learning'] == [1, 0], det
    assert fine_class('exposed_unsolved', det['c2']) == 'unsolved: met only in composite learning tasks'
    assert fine_class('exposed_solved', det['c1']) == 'solved: solved a task using the concept alone'
    by['A']['T2']['uses'] = ['c2']
    det = exposure_detail(rows, {'si': 2, 'task_id': 'T9', 'family': 'X', 'phase': 'cold'}, by, ['c2'])
    assert fine_class('exposed_unsolved', det['c2']) == 'unsolved: failed a task using the concept alone'
    no = {k: False for k in A.LEVELS}
    yes = dict(no, present=True)
    assert classify(no, exp['c1']) == 'exposed_solved' and classify(no, exp['c2']) == 'exposed_unsolved'
    assert classify(no, exp['c3']) == 'never_exposed' and classify(yes, exp['c1']) == 'held_exposed_solved'
    assert classify(yes, exp['c3']) == 'held_other' and classify(None, exp['c3']) == 'not_applied'
    # concept_levels on a real captured state with a fake concept: the per-concept levels sum to coverage()
    import analyst_check as K
    D._init('native2')
    with gzip.open(cap_file, 'rb') as fh:
        cap = pickle.load(fh)
    capx = K.capture_for(cap, 'A')
    env = K.env_of('A')
    code = 'def f(xs):\n    return c1(xs)'
    lv = A.concept_levels(capx, env, code, ['c1'], set(), set(), 'FAKE-A')
    cov = A.coverage(capx, env, code, ['c1'], set(), set(), 'FAKE-A')
    assert cov == {k: int(bool(lv['c1'] and lv['c1'][k])) for k in A.LEVELS}, (lv, cov)
    import expressibility as X
    ca = concept_audit_summary([{'concept_audit': [{'id': 'a', 'class': 'held', 'constructs': X.constructs(K.FAM['A']['c1'], [])},
                                                   {'id': 'b', 'class': 'missing', 'constructs': X.constructs(K.FAM['B']['c1'], [])}]},
                                {'concept_audit': [{'id': 'b', 'class': 'missing', 'constructs': []}]}])
    assert ca['ever held']['distinct concepts'] == 1 and ca['never held']['distinct concepts'] == 1, ca
    assert ca['never held']['constructs (share)'].get('integer literal other than 0/1') == 1.0, ca
    print('acquirability check PASSED', json.dumps({'levels': lv, 'coverage': cov}))


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        check(sys.argv[2])
    else:
        main()
