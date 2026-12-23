"""ASK-SPEC scoring (PLAN.md, frozen before the run). Run by the main session after the custodian's check.

    python3 -I experiments/ASK-SPEC/score.py SUMMARY.jsonl ORACLE_IDS.json MATCHES.jsonl --json OUT.json

SUMMARY.jsonl: derive_run.py output (id, counts). ORACLE_IDS.json: {'solved_with_own_concepts': [...], 'not_solved':
[...]}, keys 'src|id'. MATCHES.jsonl (custodian): one line per failed task {'id', 'own_match': bool, 'placebo_match':
bool}: whether one of the task's own concepts (resp. the placebo concepts) satisfies at least one of its counted specs.
Counts only.
"""
import json
import sys
from pathlib import Path

M1_MIN = 0.30          # own-concept match on opened failures
M2_RATIO = 0.5         # spec rate on not-opened failures at most this fraction of the rate on opened ones
M3_RATIO = 1 / 3       # placebo match on opened failures at most this fraction of the own-concept match


def score(summary, labels, matches):
    pos = {k.split('|', 1)[1] for k in labels['solved_with_own_concepts']}
    neg = {k.split('|', 1)[1] for k in labels['not_solved']}
    has = {r['id']: bool(r['counts'] and r['counts']['counted'] > 0) for r in summary}
    opened = [i for i in has if i in pos]; closed = [i for i in has if i in neg]
    own = sum(bool(matches.get(i, {}).get('own_match')) for i in opened)
    plc = sum(bool(matches.get(i, {}).get('placebo_match')) for i in opened)
    r_open = sum(has[i] for i in opened) / len(opened) if opened else None
    r_closed = sum(has[i] for i in closed) / len(closed) if closed else None
    m1 = own / len(opened) if opened else None
    m3 = plc / len(opened) if opened else None
    out = {'opened_scored': len(opened), 'not_opened_scored': len(closed), 'not_in_oracle_lists': len(has) - len(opened) - len(closed),
           'matches_rows': len(matches),
           'M1_own_match_share_of_opened': m1, 'spec_rate_opened': r_open, 'spec_rate_not_opened': r_closed,
           'M3_placebo_match_share_of_opened': m3,
           'own_match_not_opened': sum(bool(matches.get(i, {}).get('own_match')) for i in closed)}
    c1 = m1 is not None and m1 >= M1_MIN
    c2 = r_open is not None and r_closed is not None and r_closed <= M2_RATIO * r_open
    c3 = m1 is not None and m3 is not None and m3 <= M3_RATIO * m1
    out.update(condition_1=c1, condition_2=c2, condition_3=c3,
               verdict='GO: derived specs describe the missing piece' if (c1 and c2 and c3) else 'NO-GO')
    return out


def main(argv):
    summary = [json.loads(l) for l in Path(argv[0]).read_text(encoding='utf-8').splitlines() if l.strip()]
    labels = json.loads(Path(argv[1]).read_text(encoding='utf-8'))
    matches = {}
    for l in Path(argv[2]).read_text(encoding='utf-8').splitlines():
        if l.strip():
            m = json.loads(l); matches[m['id']] = m
    out = score(summary, labels, matches)
    print(json.dumps(out, indent=1))
    if '--json' in argv:
        Path(argv[argv.index('--json') + 1]).write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[1:])
