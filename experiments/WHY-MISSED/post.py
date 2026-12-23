"""WHY-MISSED, written AFTER the run: counts for RESULT.md from the saved flag rows (no solve, no task or family file).

    py -3.12 -I experiments/WHY-MISSED/post.py RUN_DIR OUT.json

Rows with programs are only compared for equality (the learning run's identity, which the frozen script compared over 0
rows: identity.py reads rows-w*.jsonl, and run.py writes rows-<family>-<arm>.jsonl). Prints counts only.
"""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'tools'))
import why_report as WR  # noqa: E402

C = collections.Counter
FIELDS = ('found', 'via', 'program', 'units', 'units_outside_solves', 'exhausted', 'fit', 'hidden_kernel', 'onerei', 'error')


def read(d, pat): return [json.loads(l) for f in sorted(Path(d).glob(pat)) for l in f.read_text(encoding='utf-8').splitlines() if l.strip()]
def show(c): return {str(k): v for k, v in sorted(c.items(), key=lambda kv: (-kv[1], str(kv[0])))}


def bypassed(r):
    """steps not produced, other than the first missed one (a bypass would need the step graph: this is an upper count)"""
    return [i for i, s in enumerate(r['steps']) if not s['produced'] and i != r['first']]


def main(d, out):
    d = Path(d); rep = {}
    a, b = ({r['id']: r for r in read(d / n, 'rows-*.jsonl')} for n in ('learn_off', 'learn'))
    rep['identity_learning_run'] = {'off': len(a), 'on': len(b), 'compared': len(set(a) & set(b)),
                                    'differing': sum(any(a[i].get(f) != b[i].get(f) for f in FIELDS) for i in set(a) & set(b))}
    ss = {r['id']: r for r in WR.load(d / 'ss').values()}; ln = {r['id']: r for r in WR.load(d / 'learn').values()}
    al = {r['id']: r for r in read(d / 'pred', 'pred-all.jsonl')}; pr = read(d / 'pred', 'pred.jsonl')
    opens = lambda i: bool(al.get(i, {}).get('opens'))  # noqa: E731

    # 1. claim against random
    kinds = lambda r: 'empty' if not r['claimed'] else 'complete' if r['claimed'] == r['concepts'] else 'partial'  # noqa: E731
    q = {k: show(C(f"claim {int(r['claim_opens'])} random {int(r['random_opens'])}" for r in pr if kinds(r) == k)) for k in ('empty', 'complete', 'partial')}
    q['partial, random set differs from the claim'] = show(C(f"claim {int(r['claim_opens'])} random {int(r['random_opens'])}" for r in pr if kinds(r) == 'partial' and not r['random_same_as_claim']))
    q['partial, random set equals the claim'] = sum(kinds(r) == 'partial' and r['random_same_as_claim'] for r in pr)
    q['partial by (claimed, concepts)'] = {str(k): {'n': len(v), 'claim': sum(r['claim_opens'] for r in v), 'random': sum(r['random_opens'] for r in v)}
                                           for k in sorted({(r['claimed'], r['concepts']) for r in pr if kinds(r) == 'partial'})
                                           for v in [[r for r in pr if kinds(r) == 'partial' and (r['claimed'], r['concepts']) == k]]}
    q['tasks whose claim did not open, with a wrong own entry'] = [sum(not r['claim_opens'] for r in pr), sum(not r['claim_opens'] and r['self_solved_right'] < r['self_solved'] for r in pr)]
    rep['1_claim_vs_random'] = q

    # 2. steps built when asked through the solver
    for name, R in (('single_shot', ss), ('learning', ln)):
        x = [r for r in R.values() if not r['solved'] and r['cause'] == 'b' and 'whole budget' in r['reason']]
        only = [r for r in x if not bypassed(r)]
        rep.setdefault('2_built_when_asked', {})[name] = {
            'tasks': len(x), 'stages': show(C(r['steps'][r['first']]['buildable'] for r in x)), 'by_level': show(C(r['level'] for r in x)),
            'first_missed_is_a': show(C(r['steps'][r['first']]['kind'] for r in x)), 'number_of_steps': show(C(r['n_steps'] for r in x)),
            'one_step_tasks': sum(r['n_steps'] == 1 for r in x), 'other_steps_not_produced': show(C(len(bypassed(r)) for r in x)),
            'only_missing_step': len(only), 'only_missing_and_last': sum(r['first'] == r['n_steps'] - 1 for r in only),
            'only_missing_stages': show(C(r['steps'][r['first']]['buildable'] for r in only)),
            'open_with_all_concepts': sum(opens(r['id']) for r in x), 'only_missing_open_with_all_concepts': sum(opens(r['id']) for r in only),
            'levels_done_in_solve': show(C(r['steps'][r['first']].get('asked_levels') for r in x))}

    # 3. the learning run: demotion, keeping, and what arms B and C could reach
    fail = [r for r in ln.values() if not r['solved'] and r.get('level') in (2, 3)]
    con = lambda r: [s for s in r.get('steps') or [] if s['kind'] == 'concept' and 'right_before' in s]  # noqa: E731
    fail = [r for r in fail if con(r)]
    worst = {r['id']: min(WR.broke(s) for s in con(r)) for r in fail}
    full = [r for r in fail if all(s['right_before'] for s in con(r))]
    t4 = [r for r in fail if worst[r['id']] == 3]
    hid = lambda r: [s for s in con(r) if s['owned'] and s['offered'] is False]  # noqa: E731
    dem = [r for r in fail if any(s.get('not_offered') == 'demoted' for s in hid(r))]
    status = collections.defaultdict(set)
    for r in ln.values():
        if r['solved'] and r.get('single_concept'):
            for s in con(r): status[s['cid']].add(r['stored'])
    nk = {}
    for r in fail:
        for s in con(r):
            if WR.broke(s) == 2: nk[r['id'], s['cid']] = '+'.join(sorted(status[s['cid']]))
    lost = [i for i in ss if ss[i]['solved'] and not ln[i]['solved']]; won = [i for i in ss if not ss[i]['solved'] and ln[i]['solved']]
    rep['3_learning_run'] = {
        'failed_L2_L3': len(fail), 'every_needed_concept_right_before': len(full),
        'gate_tasks_by_earliest_break': show(C(WR.CHAIN[worst[r['id']]] for r in full)), 'gate_tasks_open_with_exact_concepts': sum(opens(r['id']) for r in full),
        'gate_tasks_solved_single_shot': sum(ss[r['id']]['solved'] for r in full),
        'earliest_break_not_offered': {'tasks': len(t4), 'because': show(C('+'.join(sorted({s['not_offered'] for s in hid(r)})) for r in t4)),
                                       'open_with_exact_concepts': sum(opens(r['id']) for r in t4), 'solved_single_shot': sum(ss[r['id']]['solved'] for r in t4),
                                       'every_hidden_entry_step_produced_anyway': sum(all(s['produced'] for s in hid(r)) for r in t4)},
        'tasks_with_a_needed_entry_not_offered': {'tasks': sum(bool(hid(r)) for r in fail), 'open_with_exact_concepts': sum(bool(hid(r)) and opens(r['id']) for r in fail),
                                                  'also_a_concept_never_solved_alone': sum(bool(hid(r)) and worst[r['id']] == 0 for r in fail)},
        'tasks_with_a_needed_entry_demoted': {'tasks': len(dem), 'also_a_concept_never_solved_alone': sum(worst[r['id']] == 0 for r in dem),
                                              'all_demoted_steps_produced_anyway': sum(all(s['produced'] for s in hid(r)) for r in dem), 'solved_single_shot': sum(ss[r['id']]['solved'] for r in dem)},
        'right_not_an_entry_concepts_by_what_happened_to_the_earlier_answer': show(C(nk.values())),
        'concepts_solved_alone': len(status), 'needed_concepts_distinct': len({s['cid'] for r in ln.values() for s in con(r)}),
        'solved_ss_lost_learning': {'tasks': len(lost), 'levels': show(C(ln[i]['level'] for i in lost)), 'needed_entry_demoted': sum(any(s.get('not_offered') == 'demoted' for s in con(ln[i])) for i in lost)},
        'gained': {'tasks': len(won), 'levels': show(C(ln[i]['level'] for i in won))}}
    # follow-ups: is the only missing step known; is an earlier right answer the concept itself; what B and C could reach
    alone = {s['cid'] for r in ln.values() if r['solved'] and r.get('single_concept') for s in con(r)}
    x = [r for r in ss.values() if not r['solved'] and r['cause'] == 'b' and 'whole budget' in r['reason']]
    later = lambda r: [r['steps'][i] for i in bypassed(r)]  # noqa: E731
    drawn = {r['id']: r for r in pr}
    rep['2_followup'] = {
        'other unproduced steps are all concepts solved alone somewhere in the learning run': sum(bool(later(r)) and all(s['kind'] == 'concept' and s['cid'] in alone for s in later(r)) for r in x),
        'of those, open with all concepts': sum(bool(later(r)) and all(s['kind'] == 'concept' and s['cid'] in alone for s in later(r)) and opens(r['id']) for r in x),
        'other unproduced steps include a concept never solved alone': sum(any(s['kind'] == 'concept' and s['cid'] not in alone for s in later(r)) for r in x),
        'drawn for the kill test': sum(r['id'] in drawn for r in x),
        'drawn: concepts claimed (she could not build them from step values)': show(C(drawn[r['id']]['claimed'] for r in x if r['id'] in drawn)),
        'all 100 drawn, claimed nothing': sum(r['claimed'] == 0 for r in pr)}
    one = [r for r in ln.values() if r.get('single_concept')]
    strict = {s['cid'] for r in one if r['solved'] and r['n_steps'] == 1 for s in con(r)}      # the answer is the concept itself
    have = lambda s: s['cid'] in strict or s['owned']  # noqa: E731
    rep['3_followup'] = {
        'single_concept_tasks_by_level_and_steps': show(C((r['level'], r.get('n_steps')) for r in one)), 'of those right': show(C((r['level'], r.get('n_steps')) for r in one if r['solved'])),
        'step kinds of the two-step single-concept tasks': show(C('+'.join(s['kind'] for s in r['steps']) + (' same concept' if len({s['cid'] for s in r['steps']}) == 1 else '') for r in one if r.get('n_steps') == 2)),
        'gate, strict: every needed concept itself the whole answer of an earlier right task': sum(all(s['cid'] in strict for s in con(r)) for r in fail),
        'gate, strict or already an equal entry': sum(all(have(s) for s in con(r)) for r in fail),
        'gate, strict or already an equal entry, open with exact concepts': sum(all(have(s) for s in con(r)) and opens(r['id']) for r in fail),
        'the 28 gate tasks: concepts per task': show(C(len({s['cid'] for s in con(r)}) for r in full)), 'the 28: families': show(C(WR.family(r['id']) for r in full)),
        'the 28: distinct concepts': len({s['cid'] for r in full for s in con(r)}),
        'concepts right alone in a one-step task': len({s['cid'] for r in one if r['solved'] and r['n_steps'] == 1 for s in con(r)}),
        'right answers by step count and record': show(C((r['n_steps'], r['stored']) for r in one if r['solved'])),
        'every needed concept an entry': sum(all(s['owned'] for s in con(r)) for r in fail), 'every needed concept an entry, open with exact concepts': sum(all(s['owned'] for s in con(r)) and opens(r['id']) for r in fail),
        'needed entry not offered, no concept never solved alone': sum(bool(hid(r)) and worst[r['id']] > 0 for r in fail),
        'of those open with exact concepts': sum(bool(hid(r)) and worst[r['id']] > 0 and opens(r['id']) for r in fail),
        'right_before true but the entry flag comes from elsewhere': sum(s['owned'] and not s['right_before'] for r in fail for s in con(r))}
    # controls and unusable tasks
    for name, R in (('single_shot', ss), ('learning', ln)):
        f = [r for r in R.values() if not r['solved']]
        rep.setdefault('coverage', {})[name] = {'failures_by_level': show(C(r['level'] for r in f)), 'causes_by_level': {str(l): show(C(r['cause'] for r in f if r['level'] == l)) for l in sorted({r['level'] for r in f}, key=str)},
            'control_reasons': show(C(r['reason'] for r in f if r['level'] == 'control')), 'tool_errors': show(C(r.get('error') for r in R.values() if r.get('error'))),
            'no_steps': show(C(r['reason'] for r in f if r['reason'].startswith('no steps')))}
    Path(out).write_text(json.dumps(rep, indent=1) + '\n', encoding='utf-8'); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
