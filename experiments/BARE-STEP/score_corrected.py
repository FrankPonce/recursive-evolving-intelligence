"""BARE-STEP: corrected scoring of the SAME rows, after the first scoring ended INVALID (NOTES-after-freeze.md, second entry).

Only the way a program is re-run differs from score.py: with the operators of the stage that found it. The measures, the
definition of a piece, the summary, the thresholds and the 2 % check are score.py's own functions, imported unchanged.
usage: score_corrected.py RUN_DIR TASKS OUT.json [--smoke]      (refuses to overwrite OUT.json)
"""
import contextlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import ERR, pieces, summary, unfold  # noqa: E402

OWN = ('deduce', 'bidir', 'argcompose', 'taught', 'const1', 'mh-const', 'compose1', 'neuro_c2', 'abstract1', 'transfer0', 'recall')


def stage_ctx(rei, via):
    """the operators the stage `via` checks its own programs with (each stage's `ok`; rei/multihyp.py:_runner for a chosen alternative)"""
    from rei.solver import ab_ctx
    from exnihilo import reasoning
    st = contextlib.ExitStack(); via = via or 'deduce'; alt = via.startswith('multihyp:'); name = via[len('multihyp:'):] if alt else via
    if name not in OWN:
        st.enter_context(reasoning._context(name, rei.g)); return st       # REI-best's stages: folds, numeric, typed rows, strict mode
    st.enter_context(ab_ctx())
    if name == 'compose1' and not alt:
        from rei import compose1
        st.enter_context(compose1.typed_ctx())
    return st


def judge(jobs):
    """jobs: [(program, hidden cases, alone, via)] -> [{'whole', 'alone', 'size', 'part_size', 'unknown', 'unknown_pieces'}]"""
    from rei import const1, teach
    from rei.solver import Rei, language
    from exnihilo import cosmos
    from exnihilo.cosmos import dump, execute
    rei = Rei(); have = {dump(b) for b in rei.library}
    rei.library = list(rei.library) + [e['body'] for e in teach.default_store()['entries'] if dump(e['body']) not in have]
    nodes = lambda q: 1 + sum(nodes(c) for c in q[1:]); res = []; unknown = [False]

    def gives(q, xs, want):
        unknown[0] = False
        try:
            return all(dump(execute(q, list(x), {})) == w for x, w in zip(xs, want))
        except ERR as e:
            unknown[0] = 'unknown operator' in str(e); return False
    with language(), rei._named():
        bodies = rei.names()
        for p, hidden, alone, via in jobs:
            xs = [c['input'] for c in hidden]; want = [dump(y) for y in alone]
            with stage_ctx(rei, via), const1.literals_installed(const1.literals_in(p)):
                H = set(cosmos.HIGHER); ok, lost = [], 0                    # read inside the stage's context: it adds higher-order operators
                whole = gives(p, xs, [dump(c['output']) for c in hidden]); bad = unknown[0]
                for q in pieces(p, H) + pieces(unfold(p, bodies, H), H):
                    if gives(q, xs, want):
                        ok.append(nodes(q))
                    lost += unknown[0]
                res.append({'whole': whole, 'alone': bool(ok), 'size': nodes(p), 'part_size': min(ok, default=None), 'unknown': bad, 'unknown_pieces': lost})
    return res


def main():
    run, tasks_f, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]); smoke = '--smoke' in sys.argv
    if out.exists():
        sys.exit(f'{out} exists: a scoring is never overwritten')
    tasks = [json.loads(l) for l in open(tasks_f, encoding='utf-8')]                                        # as score.main, with the row's stage
    rows = {r['id']: r for f in sorted(run.glob('rows-w*.jsonl')) for r in map(json.loads, open(f, encoding='utf-8'))}
    if smoke:
        tasks = [t for t in tasks if t['id'] in rows]
    todo = [t for t in tasks if (rows.get(t['id']) or {}).get('program')]
    judged = dict(zip([t['id'] for t in todo], judge([(json.loads(rows[t['id']]['program']), t['hidden'], t['alone'], rows[t['id']].get('via')) for t in todo])))
    s = summary(tasks, rows, judged, smoke)
    s['integrity'].update(programs_with_an_unknown_operator=sum(j['unknown'] for j in judged.values()),
                          programs_with_a_piece_with_an_unknown_operator=sum(bool(j['unknown_pieces']) for j in judged.values()))
    out.write_bytes((json.dumps(s, indent=1) + '\n').encode()); print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
