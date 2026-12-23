"""FAILURE-PROFILER: for every failed task, why REI failed, from her own traces (rei/observe.py at DETAILED).

    python3 -I experiments/FAILURE-PROFILER/profiler.py RUN_DIR (--io-dir DIR --io-glob GLOB | --tasks FILE) [--arm ARM] \
        --json OUT.json [--labels OUT.jsonl]

RUN_DIR holds rows-*.jsonl and trace-*.jsonl: a bench_mode output (single shot: rows-w<k>.jsonl, trace-w<k>.jsonl) or a
lifelong runner's (e.g. ONE-REI: rows-<family>-<arm>.jsonl, several solves per task, traces tagged with the task id).
Every episode tagged with a task id belongs to that task (a lifelong task may solve more than once). The library is
rebuilt per solve from the recorded digest, names and bodies (rei/observe.py records each body once per recording).
Two strictly separate outputs (PLAN.md):
  developer report  may use hidden outputs of development tasks: rows' hidden_kernel and mh_oracle, and the task files'
                    hidden cases (cause 4). ORACLE-2 is NOT read here: agreement.py compares the frozen labels with its
                    task-id lists after the freeze.
  REI view          only what REI could legitimately know: her own trace events and the visible row fields
                    (VISIBLE_ROW_KEYS), and the visible cases. rei_view() receives a VisibleRecord built by visible();
                    tests/test_failure_profiler.py shows that changing any hidden field cannot change it.
Labels are frozen in PLAN.md (thresholds below). Every cause has three outcomes: present, absent, unknown (counted).
Every label that applies is kept; one primary label per task by PRIMARY_ORDER. Recoverable solves are never summed over
causes: each cause alone, and where it is the only label.
Prints and writes COUNTS ONLY (no task content, no programs); --labels writes task ids with their labels.
"""
from __future__ import annotations

import collections
import glob
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SCALE = 1e11

# ---- frozen thresholds (PLAN.md) --------------------------------------------------------------------------------------
DUP_MIN_GENERATED = 200        # cause 1: the stage must have generated at least this many candidates
DUP_REL = 0.6                  # cause 1: its new-behaviour share is at most this fraction of the run's median for the same
                               # stage. Relative, because about 80 % of generated candidates repeat a behaviour on every
                               # task (local planted runs, before any dev592 trace: bidir 0.17-0.24 new on arbitrary,
                               # all-zero and constant inputs; the most degenerate variant 0.114 = 0.58 of the median)
UNUSED_SHARE = 0.10            # cause 8: the solve left at least this share of its allowance unspent
OVERRUN = 1.5                  # cause 8: a stage spent more than this multiple of its allotment (ASK-1 pre-test lead:
                               # the memory peers turn seconds into a candidate count and overrun)
CLUSTER_MIN = 3                # cause 7: failed tasks sharing one visible signature
CAUSES = ('C1 duplicate candidates', 'C2 search ran out (work-bound)', 'C3 useful partial solution',
          'C4 relevant knowledge not activated', 'C5 correct candidate discarded', 'C6 missing operator or abstraction',
          'C7 repeated structure', 'C8 cost misprediction')
# primary label: the first cause present in this order (frozen with the labels; most specific and actionable first; C2 is
# the generic 'ran out', C7 a grouping rather than a mechanism). C1 counts only with C2 (duplicates cost when work ran out).
PRIMARY_ORDER = (CAUSES[4], CAUSES[3], CAUSES[2], CAUSES[5], CAUSES[0], CAUSES[7], CAUSES[1], CAUSES[6])
NO_CAUSE = 'no cause present (unknown)'
COVERAGE_NOTE = {
    CAUSES[0]: 'stages that report new behaviours (enumerating stages; not deduce, const1, conceptgraph)',
    CAUSES[1]: 'every stage with search statistics plus the row; specialists, portfolio and MH2 have no stop reason',
    CAUSES[2]: 'stages whose enumerators keep behaviour keys: Python enumerators and native REI-best wrappers; NOT native '
               'bidir (no keys), deduce, const1',
    CAUSES[3]: 'tasks whose solve recorded the offer and the library; single entries alone (not entries inside programs)',
    CAUSES[4]: 'acceptance guard (all traced tasks), fitting behaviours (where C3 is measured), MH2 (developer: hidden)',
    CAUSES[5]: 'as C2: stop reasons of stages with search statistics',
    CAUSES[6]: 'tasks with a visible signature',
    CAUSES[7]: 'stages with scheduler caps (deduce, bidir and the REI-best plan) and skipped stages'}
VISIBLE_ROW_KEYS = ('arm', 'id', 'found', 'fit', 'via', 'units', 'exhausted', 'error')
HIDDEN_ROW_KEYS = ('hidden_kernel', 'hidden_compiled', 'mh_oracle', 'oracle2')


# ---- loading -----------------------------------------------------------------------------------------------------------
def load_rows(run_dir, arm=None):
    rows = {}
    for f in sorted(glob.glob(str(Path(run_dir) / 'rows-*.jsonl'))):
        for l in Path(f).read_text(encoding='utf-8').splitlines():
            if l.strip():
                r = json.loads(l)
                if arm is None or r.get('arm') == arm:
                    rows[r['id']] = r                       # a resumed run's later row wins
    return rows


def load_episodes(run_dir):
    """{task id: [events of every episode tagged with it, in order]} and {library digest: {name: body}}."""
    eps = collections.defaultdict(list)
    names_of, bodies = {}, {}
    for f in sorted(glob.glob(str(Path(run_dir) / 'trace-*.jsonl'))):
        tag_of, inst, n = {}, {}, 0
        for l in Path(f).read_text(encoding='utf-8').splitlines():
            if not l.strip():
                continue
            e = json.loads(l)
            # Episode ids (and event ids) restart in every recording and repeat across worker processes: an episode is
            # (worker file, occurrence of its TASK_RECEIVED). One process writes a file in order, so the events of an
            # episode id belong to its latest TASK_RECEIVED in that file.
            if e['kind'] == 'TASK_RECEIVED':
                n += 1; inst[e['episode']] = f'{Path(f).name}#{n}'
            e['_ep'] = inst.get(e['episode'], f"{Path(f).name}#{e['episode']}")
            o = e.get('outputs') or {}
            if e.get('source') == 'library-offer':
                if isinstance(o.get('library_new'), dict):
                    bodies.update(o['library_new'])
                if isinstance(o.get('library_names'), list):
                    names_of[o['library_digest']] = (o['library_names'], bool(o.get('library_names_truncated')))
            if e['kind'] == 'TASK_RECEIVED':
                tag_of[e['episode']] = (e.get('provenance') or {}).get('tag')
            tag = tag_of.get(e['episode'])
            if tag is not None:
                eps[tag].append(e)
    libs = {d: {n: bodies[n] for n in ns} for d, (ns, trunc) in names_of.items()
            if not trunc and all(n in bodies for n in ns)}         # an incomplete library is unknown, not partial
    return dict(eps), libs


def load_tasks(io_dir=None, io_glob=None, tasks_file=None):
    sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))
    import argparse
    import bench_mode
    return {t['id']: t for t in bench_mode.load_tasks(argparse.Namespace(tasks=tasks_file, io_dir=io_dir, io_glob=io_glob,
                                                                         sessions=''))}


# ---- the visible record (all REI may see) ------------------------------------------------------------------------------
class VisibleRecord:
    """Exactly what the REI view may read: her trace events, the visible row fields, the visible cases and the library
    she held. Built only by visible(); has no attribute or key for hidden material."""
    __slots__ = ('events', 'row', 'cases', 'library', 'reference')

    def __init__(self, events, row, cases, library, reference):
        self.events, self.row, self.cases, self.library = events, row, cases, library
        self.reference = reference          # per-stage medians from REI's own traces of the run's tasks (visible)


def visible(events, row, task, libs, reference=None):
    vrow = {k: row.get(k) for k in VISIBLE_ROW_KEYS}
    lib = None
    offs = _offers(events)
    if offs and all(o.get('library_digest') in libs for o in offs):   # every solve's library (lifelong: it grows)
        lib = {}
        for o in offs:
            lib.update(libs[o['library_digest']])
    cases = [{'input': c['input'], 'output': c['output']} for c in task['cases']] if task else None
    return VisibleRecord(events, vrow, cases, lib, reference or {})


# ---- features from the trace (shared by both views; visible material only) ---------------------------------------------
def _offers(events):
    return [(e.get('outputs') or {}) for e in events if e.get('source') == 'library-offer']


def stages(events):
    """Search stages with statistics: [{src, spent, cap, stop, generated, new, partial_best, partial_cases, ...}]."""
    starts = {(e.get('_ep'), e['event']): e for e in events if e['kind'] == 'STRATEGY_STARTED'}
    out = []
    for e in events:
        o = e.get('outputs') or {}
        if e['kind'] != 'STRATEGY_FINISHED':
            continue
        if o.get('skipped'):
            out.append({'src': e.get('source'), 'skipped': True, 'stop': 'skipped', 'spent': 0}); continue
        s = starts.get((e.get('_ep'), (e.get('deps') or [None])[0]))
        if s is None or 'stop' not in o:
            continue
        si = s.get('inputs') or {}
        out.append({'src': e.get('source'), 'skipped': False, 'stop': o.get('stop'), 'found': bool(o.get('found')),
                    'spent': (e.get('work_units') or 0) - (s.get('work_units') or 0),
                    'seconds': si.get('seconds'), 'cap': si.get('cap_given_s'),
                    'generated': o.get('generated'), 'new': o.get('new_behaviours'), 'level_done': o.get('level_done'),
                    'max_size': o.get('max_size'), 'partial_best': o.get('partial_best'),
                    'partial_cases': o.get('partial_cases'), 'partial_full': o.get('partial_full'),
                    'stats_error': bool(o.get('stats_error'))})
    return out


def task_root(events):
    return next((e for e in events if e['kind'] == 'TASK_RECEIVED'), None)


def _entry_fits(body, cases):
    from exnihilo.cosmos import execute, dump
    try:
        return all(dump(execute(body, c['input'], {})) == dump(c['output']) for c in cases)
    except Exception:  # noqa: BLE001  (an entry undefined on an input does not fit)
        return False


# ---- labels -----------------------------------------------------------------------------------------------------------
def _dup_candidates(st):
    return [s for s in st if not s['skipped'] and s.get('new') is not None and (s.get('generated') or 0) >= DUP_MIN_GENERATED]


def reference(eps):
    """Median new-behaviour share per stage over every traced task of the run (solved and failed)."""
    by = collections.defaultdict(list)
    for ev in eps.values():
        for s in _dup_candidates(stages(ev)):
            by[s['src']].append(s['new'] / s['generated'])
    return {k: sorted(v)[len(v) // 2] for k, v in by.items()}


def _c1(st, ref):
    cand = _dup_candidates(st)
    if not cand:
        return 'unknown', None
    main = max(cand, key=lambda s: s['spent'])
    ratio = main['new'] / main['generated']
    med = ref.get(main['src'])
    if not med:
        return 'unknown', round(ratio, 4)
    return ('present' if ratio <= DUP_REL * med else 'absent'), round(ratio, 4)


def _c2(st, vrow):
    if vrow.get('exhausted') or any(s['stop'] in ('allowance', 'exhausted') for s in st):
        return 'present'
    ran = [s for s in st if not s['skipped']]
    if ran and all(s['stop'] == 'space' for s in ran):
        return 'absent'
    return 'unknown'


def _c3(st):
    ps = [s for s in st if s.get('partial_cases') and s['partial_cases'] >= 2]
    if not ps:
        return 'unknown', None
    best = max(s['partial_best'] / s['partial_cases'] for s in ps)
    n_ok = any(math.ceil(s['partial_cases'] / 2) <= s['partial_best'] < s['partial_cases'] for s in ps)
    return ('present' if n_ok else 'absent'), round(best, 4)


def _c4(rec_events, library, cases):
    """(label, entries fitting `cases` never offered in any of the task's solves, entries fitting that were offered)."""
    offs = _offers(rec_events)
    if not offs or library is None or cases is None or any(o.get('offered_names') is None or o.get('offered_names_truncated')
                                                           for o in offs):
        return 'unknown', None, None
    offered = set().union(*(o['offered_names'] for o in offs))
    fit = [n for n, b in library.items() if _entry_fits(b, cases)]
    miss = [n for n in fit if n not in offered]
    return ('present' if miss else 'absent'), len(miss), len(fit) - len(miss)


def _c5_visible(events, st, vrow):
    """REI-side evidence that a candidate was dropped: a visible fit past the allowance (acceptance guard), a behaviour
    matching every visible case that no stage returned, or MH2 alternatives that disagreed."""
    kinds = []
    if refused_fit(events, vrow):
        kinds.append('fit past the allowance')
    if not vrow.get('found') and any((s.get('partial_full') or 0) > 0 for s in st):
        kinds.append('fitting behaviour not returned')
    if any(e['kind'] == 'HYPOTHESES_DISAGREE' for e in events):
        kinds.append('alternatives disagreed')
    return kinds


def refused_fit(events, vrow):
    """The acceptance guard (rei/work.py) runs outside the recorder's solve wrapper: REI's own selection returned a
    visible fit (the episode's CANDIDATE_SELECTED), but the row has no program and the solve crossed its allowance."""
    sel = [e for e in events if e['kind'] == 'CANDIDATE_SELECTED' and e.get('mechanism') == 'rei.solver']
    return bool(sel and (sel[-1].get('outputs') or {}).get('found') and not vrow.get('found') and vrow.get('exhausted'))


def _c6_visible(c2):
    return {'present': 'search ran out', 'absent': 'space ended', 'unknown': 'unknown'}[c2]


def _c8(st, vrow, allowance):
    if overran(st):
        return 'present'                                              # a stage spent > OVERRUN x its allotment
    caps = [s for s in st if not s['skipped'] and s.get('cap') is not None]
    if not caps or allowance is None or vrow.get('units') is None:
        return 'unknown'
    capped = any(s['stop'] == 'allowance' and s['spent'] >= s['cap'] * SCALE for s in caps)
    unused = vrow['units'] < (1 - UNUSED_SHARE) * allowance * SCALE
    skipped = any(s['skipped'] for s in st)
    return 'present' if (capped and unused) or skipped else 'absent'


def overran(st):
    """Stages that spent more than OVERRUN x their allotment ('overran its share')."""
    return [s['src'] for s in st if not s['skipped'] and s.get('seconds') and s['spent'] > OVERRUN * s['seconds'] * SCALE]


def rei_view(rec):
    """Labels from visible material only (a VisibleRecord). Returns {cause: label, ...details}."""
    if not isinstance(rec, VisibleRecord):
        raise TypeError('rei_view takes a VisibleRecord (visible material only)')
    ev, vrow = rec.events, rec.row
    if not ev:
        return {c: 'unknown' for c in CAUSES} | {'traced': False}
    st = stages(ev)
    roots = [e for e in ev if e['kind'] == 'TASK_RECEIVED']
    root = roots[0] if roots else {}
    al = [(r.get('inputs') or {}).get('allowance_s') for r in roots]
    allowance = sum(al) if al and None not in al else None            # a lifelong task may solve more than once
    c1, ratio = _c1(st, rec.reference)
    c2 = _c2(st, vrow)
    c3, part = _c3(st)
    c4, miss, hit = _c4(ev, rec.library, rec.cases)
    c5 = _c5_visible(ev, st, vrow)
    return {'traced': True, CAUSES[0]: c1, 'novel_ratio': ratio, CAUSES[1]: c2, CAUSES[2]: c3, 'partial_share': part,
            CAUSES[3]: c4, 'entries_fit_visible_not_offered': miss, 'entries_fit_visible_offered': hit,
            CAUSES[4]: 'present' if [k for k in c5 if k != 'alternatives disagreed'] else 'absent', 'c5_kinds': c5,
            CAUSES[5]: _c6_visible(c2), CAUSES[6]: 'pending',   # cause 7 needs every task: cluster() fills it
            CAUSES[7]: _c8(st, vrow, allowance), 'overran': overran(st),
            'unspent_share': (round(1 - vrow['units'] / (allowance * SCALE), 4)
                              if allowance and vrow.get('units') is not None else None),
            'signature': (root.get('inputs') or {}).get('signature'), 'stages': st}


def dev_view(events, row, task, libs, ref=None):
    """Developer labels: the REI view's measurements plus hidden material (rows' hidden fields, hidden cases)."""
    rec = visible(events, row, task, libs, ref)
    v = rei_view(rec)
    if not v['traced']:
        return v
    d = dict(v)
    if task and task.get('hidden'):                                   # cause 4 with the hidden cases too
        c4, miss, hit = _c4(events, rec.library, list(task['cases']) + list(task['hidden']))
        d[CAUSES[3]] = c4; d['entries_fit_all_not_offered'] = miss; d['entries_fit_all_offered'] = hit
    kinds = [k for k in v['c5_kinds'] if k != 'alternatives disagreed']
    mo = row.get('mh_oracle') or {}
    if mo.get('any'):
        kinds.append('MH2 held a hidden-valid group')
    d[CAUSES[4]] = 'present' if kinds else 'absent'; d['c5_kinds'] = kinds
    return d


def cluster(labels, sig_of):
    """Cause 7: failed tasks sharing a visible signature, CLUSTER_MIN or more of them."""
    by = collections.Counter(sig_of[t] for t in labels if sig_of.get(t))
    for t, lab in labels.items():
        s = sig_of.get(t)
        lab[CAUSES[6]] = 'unknown' if s is None else ('present' if by[s] >= CLUSTER_MIN else 'absent')
    return by


# ---- aggregation ------------------------------------------------------------------------------------------------------
def present(cause, lab):
    """Does `cause` apply to this task (and could a perfect fix of it recover the solve, at most)? PLAN.md."""
    v = lab.get(cause)
    if cause == CAUSES[0]:
        return v == 'present' and lab.get(CAUSES[1]) == 'present'     # duplicates cost only when the work ran out
    if cause == CAUSES[5]:
        return v == 'space ended'                                     # 'missing operator or abstraction'
    return v == 'present'


recoverable = present


def assign_primary(labels):
    for lab in labels.values():
        cs = [c for c in CAUSES if present(c, lab)]
        lab['present'] = cs
        lab['primary'] = next((c for c in PRIMARY_ORDER if c in cs), NO_CAUSE)


def table(labels):
    """One row per cause: tasks where it applies (= the most a perfect fix of it alone could recover), tasks where it is
    the only label, tasks where it is the primary label, unknowns. Rows are never summed (causes overlap)."""
    rows = []
    for c in CAUSES:
        vals = collections.Counter(l.get(c) for l in labels.values())
        rows.append({'cause': c, 'tasks': sum(present(c, l) for l in labels.values()),
                     'only_label': sum(l['present'] == [c] for l in labels.values()),
                     'primary': sum(l['primary'] == c for l in labels.values()),
                     'unknown': vals.get('unknown', 0), 'values': dict(vals)})
    rows.sort(key=lambda r: (-r['tasks'], r['cause']))
    rows.append({'cause': NO_CAUSE, 'tasks': sum(not l['present'] for l in labels.values()), 'only_label': None,
                 'primary': sum(l['primary'] == NO_CAUSE for l in labels.values()), 'unknown': None, 'values': None})
    return rows


def coverage(eps, rows, failed, labels):
    """How much of the search each cause could see: the share of the failed tasks' charged work spent in stages that
    report the measurement, or the share of failed tasks with the needed record."""
    total = sum(rows[i].get('units') or 0 for i in failed) or None
    w = collections.Counter()
    for i in failed:
        for s in stages(eps.get(i) or []):
            if s['skipped']:
                continue
            w['stats'] += s['spent']
            if s.get('new') is not None:
                w['new'] += s['spent']
            if s.get('partial_cases'):
                w['partial'] += s['spent']
            if s.get('cap') is not None:
                w['cap'] += s['spent']
    share = (lambda k: round(w[k] / total, 4) if total else None)
    n = len(failed) or None
    task = (lambda f: round(sum(1 for i in failed if f(labels[i])) / n, 4) if n else None)
    cov = {CAUSES[0]: {'work_share': share('new')}, CAUSES[1]: {'work_share': share('stats')},
           CAUSES[2]: {'work_share': share('partial')}, CAUSES[3]: {'task_share': task(lambda l: l.get(CAUSES[3]) != 'unknown')},
           CAUSES[4]: {'task_share': task(lambda l: l.get('traced'))}, CAUSES[5]: {'work_share': share('stats')},
           CAUSES[6]: {'task_share': task(lambda l: l.get(CAUSES[6]) != 'unknown')}, CAUSES[7]: {'work_share': share('cap')}}
    for c in CAUSES:
        cov[c]['sees'] = COVERAGE_NOTE[c]
    return cov


def stage_profile(labels):
    """Cause 2 detail: per stage, over the failed tasks: runs, work units, stop reasons."""
    prof = collections.defaultdict(lambda: {'runs': 0, 'units': 0, 'stops': collections.Counter()})
    for l in labels.values():
        for s in l.get('stages') or []:
            p = prof[s['src']]; p['runs'] += 1; p['units'] += s['spent']; p['stops'][s['stop']] += 1
    return {k: {'runs': v['runs'], 'work_s': round(v['units'] / SCALE, 3), 'stops': dict(v['stops'])}
            for k, v in sorted(prof.items())}


def profile(rows, eps, tasks, libs):
    failed = [i for i, r in rows.items() if not (r.get('found') and r.get('hidden_kernel'))]
    integ = {'rows': len(rows), 'hidden_valid': sum(bool(r.get('found') and r.get('hidden_kernel')) for r in rows.values()),
             'wrong_fit': sum(bool(r.get('fit') and r.get('hidden_kernel') is False) for r in rows.values()),
             'failed': len(failed), 'failed_no_program': sum(not rows[i].get('found') for i in failed),
             'failed_traced': sum(i in eps for i in failed), 'libraries': len(libs),
             'truncated_episodes': sum(any(e['kind'] == 'EPISODE_TRUNCATED' for e in eps[i]) for i in failed if i in eps),
             'stats_errors': sum(any((e.get('outputs') or {}).get('stats_error') for e in eps[i]) for i in failed if i in eps),
             'episodes_per_failed_task_max': max((sum(e['kind'] == 'TASK_RECEIVED' for e in eps[i]) for i in failed if i in eps),
                                                 default=0)}
    dev, rv, sig = {}, {}, {}
    ref = reference(eps)
    from rei.solver import language, ab_ctx
    with language(), ab_ctx(), _entries(libs):
        for i in failed:
            ev = eps.get(i) or []
            t = tasks.get(i)
            dev[i] = dev_view(ev, rows[i], t, libs, ref)
            rv[i] = rei_view(visible(ev, rows[i], t, libs, ref))
            sig[i] = rv[i].get('signature')
    cl = cluster(dev, sig); cluster(rv, sig)
    for d in (dev, rv):                                   # per-task stage lists stay out of the report
        assign_primary(d)
        for l in d.values():
            l['n_stages'] = len(l.pop('stages', None) or [])
    out = {'integrity': integ, 'stage_profile_failed': stage_profile_from(eps, failed),
           'stage_report_all': stage_report(eps, list(rows)), 'stage_report_failed': stage_report(eps, failed),
           'overran_failed_tasks': dict(collections.Counter(x for l in dev.values() for x in set(l.get('overran') or []))),
           'developer': {'table': table(dev), 'coverage': coverage(eps, rows, failed, dev)},
           'rei_view': {'table': table(rv), 'coverage': coverage(eps, rows, failed, rv)},
           'primary_order': list(PRIMARY_ORDER),
           'novel_share_median_by_stage': {k: round(v, 4) for k, v in sorted(ref.items())},
           'repeated_share': {'failed': _repeated(eps, failed), 'all': _repeated(eps, list(rows))},
           'clusters': {'signatures': len(cl), f'with_{CLUSTER_MIN}_or_more': sum(n >= CLUSTER_MIN for n in cl.values()),
                        'largest': sorted(cl.values(), reverse=True)[:10]},
           'c5_kinds_dev': dict(collections.Counter(k for l in dev.values() for k in l.get('c5_kinds') or [])),
           'c5_kinds_rei': dict(collections.Counter(k for l in rv.values() for k in l.get('c5_kinds') or [])),
           'novel_ratio_quantiles': _quant([l['novel_ratio'] for l in dev.values() if l.get('novel_ratio') is not None]),
           'unspent_share_quantiles': _quant([l['unspent_share'] for l in dev.values() if l.get('unspent_share') is not None]),
           'partial_share_quantiles': _quant([l['partial_share'] for l in dev.values() if l.get('partial_share') is not None]),
           'c4_offered_and_fitting_all': sum(bool(l.get('entries_fit_all_offered')) for l in dev.values()),
           'views_agree': {c: sum(dev[i].get(c) == rv[i].get(c) for i in failed) for c in CAUSES}}
    return out, dev, rv


def _repeated(eps, ids):
    """Share of the candidates generated by enumerating stages that repeated a behaviour already seen (1 - new /
    generated), pooled over `ids`."""
    g = n = 0
    for i in ids:
        for s in stages(eps.get(i) or []):
            if not s['skipped'] and s.get('new') is not None and s.get('generated'):
                g += s['generated']; n += s['new']
    return round(1 - n / g, 4) if g else None


def _quant(xs):
    xs = sorted(xs)
    if not xs:
        return None
    return {'n': len(xs), **{f'q{int(q * 100)}': xs[min(len(xs) - 1, int(q * len(xs)))] for q in (0.1, 0.25, 0.5, 0.75, 0.9)}}


def stage_report(eps, ids):
    """Per stage over `ids` (every task, solved included): runs, reference seconds spent and allotted, finds, finds per
    reference second spent, runs that overran (> OVERRUN x allotment), stop reasons."""
    rep = collections.defaultdict(lambda: {'runs': 0, 'spent': 0, 'allotted': 0.0, 'finds': 0, 'overran': 0,
                                           'stops': collections.Counter()})
    for i in ids:
        for s in stages(eps.get(i) or []):
            if s['skipped']:
                continue
            r = rep[s['src']]; r['runs'] += 1; r['spent'] += s['spent']; r['allotted'] += s.get('seconds') or 0.0
            r['finds'] += s['found']; r['stops'][s['stop']] += 1
            r['overran'] += bool(s.get('seconds') and s['spent'] > OVERRUN * s['seconds'] * SCALE)
    out = {}
    for k, r in sorted(rep.items()):
        sp = r['spent'] / SCALE
        out[k] = {'runs': r['runs'], 'spent_s': round(sp, 3), 'allotted_s': round(r['allotted'], 3),
                  'spent_over_allotted': round(sp / r['allotted'], 3) if r['allotted'] else None, 'finds': r['finds'],
                  'finds_per_ref_s': round(r['finds'] / sp, 5) if sp else None, 'overran_runs': r['overran'],
                  'stops': dict(r['stops'])}
    return out


def stage_profile_from(eps, ids):
    return stage_profile({i: {'stages': stages(eps.get(i) or [])} for i in ids})


class _entries:
    """Install every recorded library entry as a list -> list operator by name (as Rei._named does), so bodies that call
    other entries resolve. Removed on exit."""
    def __init__(self, libs):
        self.libs = libs; self.added = []

    def __enter__(self):
        from exnihilo import cosmos
        from exnihilo.cosmos import execute
        for lib in self.libs.values():
            for n, e in lib.items():
                if n not in cosmos.OPS:
                    cosmos.OPS[n] = (('list',), 'list', lambda x, e=e: execute(e, x, {})); self.added.append(n)
        return self

    def __exit__(self, *a):
        from exnihilo import cosmos
        for n in self.added:
            cosmos.OPS.pop(n, None)


def label_lines(dev, rv):
    """Task ids with their labels (no task content): input to agreement.py."""
    keep = ('present', 'primary') + CAUSES
    return [json.dumps({'id': i, 'dev': {k: dev[i].get(k) for k in keep}, 'rei': {k: rv[i].get(k) for k in keep}},
                       sort_keys=True) for i in sorted(dev)]


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('run_dir'); ap.add_argument('--io-dir'); ap.add_argument('--io-glob'); ap.add_argument('--tasks')
    ap.add_argument('--arm'); ap.add_argument('--json'); ap.add_argument('--labels')
    a = ap.parse_args(argv)
    rows = load_rows(a.run_dir, a.arm); eps, libs = load_episodes(a.run_dir)
    tasks = load_tasks(a.io_dir, a.io_glob, a.tasks)
    out, dev, rv = profile(rows, eps, tasks, libs)
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1, sort_keys=True), encoding='utf-8')
    if a.labels:
        Path(a.labels).write_text('\n'.join(label_lines(dev, rv)) + '\n', encoding='utf-8')
    print(json.dumps(out['integrity']))
    for view in ('developer', 'rei_view'):
        print(f"\n{view}: {'cause':40s} {'tasks':>6s} {'only':>5s} {'primary':>7s} {'unknown':>7s}  coverage")
        for r in out[view]['table']:
            cv = out[view]['coverage'].get(r['cause'], {})
            cvs = ', '.join(f'{k} {v}' for k, v in cv.items() if k != 'sees')
            fmt = (lambda x: '' if x is None else str(x))
            print(f"{'':{len(view) + 2}s}{r['cause']:40s} {r['tasks']:6d} {fmt(r['only_label']):>5s} {r['primary']:7d} "
                  f"{fmt(r['unknown']):>7s}  {cvs}")


if __name__ == '__main__':
    main(sys.argv[1:])
