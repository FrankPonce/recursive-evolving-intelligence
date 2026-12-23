"""ASK-1 pre-test, descriptive trace analysis (owner request; NOT part of the frozen rule). CUSTODIAN-SIDE: reads the raw
traces (they contain task cases), the staged witness programs and the run's rows; prints COUNTS ONLY, per concept under a
neutral number (H01..H12, E01..E12, in groups.json order).

    python3 -I experiments/ASK1-PRETEST/analyze_traces.py OUT --groups GROUPS.json --witnesses FILE [--json OUT.json]

Per concept, over every traced solve (rei/observe.py, DETAILED):
  strategies      runs, work units spent (finish - start), allotted (the STRATEGY_STARTED 'seconds'), found;
                  stop inferred: 'work-bound' (spent >= 90 % of its allotment, not found), 'ended early' (not found, spent
                  < 90 %: its space or its own limits ended first), 'skipped' (no time left)
  hypotheses      created / rejected (MH2), by source and by rejection rule
  wrong fits      visible-fit, hidden-wrong programs (from the rows)
Per H12 concept with a custodian witness: every operator the witness uses offered in the solve's language (yes/no),
witness size / depth, its generic forms, and a failure label with confidence:
  never had the pieces             some operator of the witness is not offered                         (high)
  built a program but chose another a visible-fit program that fails the hidden cases was returned      (medium: the
                                                                                                      witness itself
                                                                                                      need not have
                                                                                                      been built)
  had the pieces, no strategy      every strategy that ran ended early at every budget (its space ended
    builds that form               without the program)                                                (medium)
  right form but too deep          strategies were work-bound at the largest budget                    (low: the
                                                                                                      recorder does not
                                                                                                      say how far each
                                                                                                      search got)
Recorder note: episode / event ids are unique per recording (per worker process), not across workers: key traces by
(worker file, episode).
Missing event (named, not added): deduce / bidir / compose1 STRATEGY_FINISHED lack the stop reason and the size reached
(enumeration level completed, largest program size generated, candidates generated); only the memory-based peers report
'generated'. Smallest addition: outputs {'stop': 'found' | 'allowance' | 'space', 'level_done', 'max_size', 'generated'}
on those three STRATEGY_FINISHED events.
"""
import collections
import glob
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
SCALE = 1e11


def opt(argv, k, d=None):
    return argv[argv.index(k) + 1] if k in argv else d


def depth(t):
    return 1 + max([depth(c) for c in t[1:] if isinstance(c, list)] or [0])


def main(argv):
    out = Path(argv[0])
    groups = json.loads(Path(opt(argv, '--groups')).read_text(encoding='utf-8'))
    wit = json.loads(Path(opt(argv, '--witnesses')).read_text(encoding='utf-8'))['witnesses'] if opt(argv, '--witnesses') else {}
    num = {k: f'H{i + 1:02d}' for i, k in enumerate(groups['H12'])}
    num.update({k: f'E{i + 1:02d}' for i, k in enumerate(groups['E12'])})
    rows = [json.loads(l) for l in open(out / 'search' / 'rows.jsonl', encoding='utf-8') if l.strip()]
    events = collections.defaultdict(list)
    for f in sorted(glob.glob(str(out / 'traces' / 'trace-w*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                # episode and event ids are unique only within one worker's recording (a per-process counter plus a hash of
                # the first 400 characters of the cases), so traces are keyed by (worker file, episode). Fixed after the
                # run: merging by episode id alone folded 523 episodes into 379 and paired starts with wrong finishes.
                e = json.loads(l); events[(Path(f).name, e['episode'])].append(e)
    per = {k: {'episodes': 0, 'strategies': collections.defaultdict(lambda: collections.Counter()),
               'hyp_created': collections.Counter(), 'hyp_rejected': collections.Counter(), 'truncated': 0,
               'work_bound_at_max_budget': 0, 'strategy_runs_at_max_budget': 0} for k in num}
    max_b = max(r['budget'] for r in rows) if rows else None
    for ep, evs in events.items():
        root = next((e for e in evs if e['kind'] == 'TASK_RECEIVED'), None)
        tag = ((root or {}).get('provenance') or {}).get('tag') or ''
        key = tag.split('|')[0]
        if key not in per:
            continue
        b = float(tag.split('|')[3]) if tag.count('|') == 3 else None
        P = per[key]; P['episodes'] += 1
        starts = {e['event']: e for e in evs if e['kind'] == 'STRATEGY_STARTED'}
        for e in evs:
            if e['kind'] == 'STRATEGY_FINISHED':
                src = e.get('source') or e.get('mechanism')
                C = P['strategies'][src]
                if (e.get('outputs') or {}).get('skipped'):
                    C['skipped'] += 1; continue
                s = starts.get((e.get('deps') or [None])[0])
                if s is None:
                    continue
                spent = (e.get('work_units') or 0) - (s.get('work_units') or 0)
                allot = (s.get('inputs') or {}).get('seconds')
                found = bool((e.get('outputs') or {}).get('found'))
                C['runs'] += 1; C['work_units'] += spent; C['found'] += found
                C['generated'] += (e.get('outputs') or {}).get('generated') or 0
                if allot:
                    C['allotted_units'] += round(allot * SCALE)
                    if not found:
                        wb = spent >= 0.9 * allot * SCALE
                        C['work_bound' if wb else 'ended_early'] += 1
                        if b == max_b:
                            P['strategy_runs_at_max_budget'] += 1; P['work_bound_at_max_budget'] += wb
            elif e['kind'] == 'HYPOTHESIS_CREATED':
                P['hyp_created'][e.get('source') or '?'] += 1
            elif e['kind'] == 'HYPOTHESIS_REJECTED':
                P['hyp_rejected'][f"{e.get('source') or '?'}: {(e.get('rule') or '?')[:60]}"] += 1
            elif e['kind'] == 'EPISODE_TRUNCATED':
                P['truncated'] += 1
    solved = collections.defaultdict(set); wrong = collections.Counter()
    for r in rows:
        if r.get('hidden_ok'):
            solved[r['key']].add((r['set'], r['n']))
        elif r.get('fit'):
            wrong[r['key']] += 1
    offered = set()
    try:
        from rei.solver import Rei, language, ab_ctx, calls
        from exnihilo import cosmos
        Rei(memory=False)
        with language(), ab_ctx():
            offered = set(cosmos.OPS) | set(cosmos.HIGHER) | {'input'}
    except Exception as e:  # noqa: BLE001
        print('offered-operator check unavailable:', type(e).__name__)
    rep = {}
    for k, n in sorted(num.items(), key=lambda t: t[1]):
        P = per[k]
        strat = {s: dict(c) for s, c in sorted(P['strategies'].items())}
        rec = {'group': n[0] + '12', 'episodes': P['episodes'], 'solved_cells_sets': len(solved[k]),
               'wrong_fit_programs': wrong[k], 'strategies': strat, 'hypotheses_created': dict(P['hyp_created']),
               'hypotheses_rejected': dict(P['hyp_rejected']), 'episodes_truncated': P['truncated']}
        if k in groups['H12'] and k in wit:
            from rei.solver import calls as _calls
            p = wit[k]
            ops = _calls(p) | {'input'}
            missing = sorted(o for o in ops if offered and o not in offered)
            rec['witness'] = {'size_nodes': json.dumps(p).count('['), 'depth': depth(p), 'all_operators_offered': not missing,
                              'operators_not_offered': len(missing)}
            if solved[k]:
                label, conf = 'acquired at some cell (no failure label)', '-'
            elif missing:
                label, conf = 'never had the pieces', 'high'
            elif wrong[k]:
                label, conf = 'built a program but chose another (a visible fit that is hidden-wrong)', 'medium'
            elif P['strategy_runs_at_max_budget'] and P['work_bound_at_max_budget'] == 0:
                label, conf = 'had the pieces, but no strategy builds that form (every strategy ended early)', 'medium'
            elif P['strategy_runs_at_max_budget']:
                label, conf = 'right form but too deep (strategies work-bound at the largest budget)', 'low'
            else:
                label, conf = 'undetermined (no traced strategy runs at the largest budget)', '-'
            rec['label'], rec['label_confidence'] = label, conf
        rep[n] = rec
    summ = collections.Counter(r.get('label') for r in rep.values() if 'label' in r)
    final = {'per_concept': rep, 'H12_labels': dict(summ),
             'missing_event': "deduce / bidir / compose1 STRATEGY_FINISHED: add outputs {'stop': 'found' | 'allowance' | 'space', "
                              "'level_done', 'max_size', 'generated'} (stop reason and size reached are not recorded)"}
    print(json.dumps({'H12_labels': dict(summ)}, indent=1))
    if opt(argv, '--json'):
        Path(opt(argv, '--json')).write_bytes((json.dumps(final, indent=1, default=str) + '\n').encode())
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
