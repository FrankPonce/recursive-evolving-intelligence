"""R0: CPU-only reproduction of procedure-search pilot 1's headline (engine/docs section 49.1, quiet re-judge 49.2).

Claim reproduced: on material without headroom, the optimisers' best procedures match REI's FIXED procedure in
validation and held-out coverage while searching 7-24x fewer candidates, i.e. pilot 1's "improvement" was spending less.
Reference numbers: engine/results/procedure-search1-rejudge-quiet-2026-12-06/summary.json (seed 1 rows).

    python experiments/R0-repro-pilot1/run.py            # all three procedures (~3-4 min CPU, single process)
    python experiments/R0-repro-pilot1/run.py --quick    # EVOLUTION and EXPERIENCE bests only (~30 s)

Deterministic quantities (coverage, held-out count, candidate count) must match exactly; CPU seconds are reported only.
The per-procedure CPU budget is raised from 150 to 1,200 s so it can never bind (49.2: binding makes results load-dependent).
"""
import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(REPO))
from rei import engine  # noqa: E402
import procedure_search as PS  # noqa: E402  (engine/examples, verbatim)

REF = engine.ENGINE / 'results' / 'procedure-search1-rejudge-quiet-2026-12-06' / 'summary.json'
ARMS = {'EXPERIENCE': None, 'EVOLUTION': None, 'FIXED': None}


def reference():
    s = json.loads(REF.read_text())
    out = {}
    for arm in ARMS:
        a = s['arms'][arm]; r1 = next(r for r in a['reruns'] if r['seed'] == 1)
        out[arm] = {'proc': a['proc'], 'coverage': r1['coverage'], 'held_out': r1['held_out'], 'candidates': r1['candidates'], 'cpu': r1['cpu']}
    return out


def run(arms, per=1200.0):
    PS._G['g'] = engine.load_checkpoint(engine.PILOT1_CHECKPOINT)       # pin the checkpoint the pilot ran on
    ref = reference(); _, acq, val, held = PS.material(); vprobes = PS.TA.probe_lists(433, 16)
    from exnihilo import programs
    from exnihilo.genesis import _ctx
    rows = {}
    for arm in arms:
        h = PS.evaluate(ref[arm]['proc'], 1, per, acq, val, vprobes); cands = h.pop('cands'); g = PS.genesis()
        with _ctx(g.state['substrate']), programs.installed():
            h['held_out'] = sum(PS.simplify(cands, l, vprobes)[0] is not None for l, _ in held)
        got = {'coverage': h['coverage'], 'held_out': h['held_out'], 'candidates': h['candidates'], 'cpu': h['cpu']}
        same = all(got[k] == ref[arm][k] for k in ('coverage', 'held_out', 'candidates'))
        rows[arm] = {'procedure': ref[arm]['proc'], 'reproduced': got, 'reference': ref[arm], 'match': same}
        print(arm, 'MATCH' if same else 'MISMATCH', json.dumps(got), flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--quick', action='store_true'); ap.add_argument('--out')
    a = ap.parse_args()
    rows = run(['EXPERIENCE', 'EVOLUTION'] if a.quick else list(ARMS))
    ok = all(r['match'] for r in rows.values())
    if not a.quick:
        f = rows['FIXED']['reproduced']; best = rows['EXPERIENCE']['reproduced']
        print(f"FIXED held-out {f['held_out']} vs EXPERIENCE {best['held_out']}; CPU {f['cpu']} vs {best['cpu']} s")
    if a.out: Path(a.out).write_text(json.dumps({'rows': rows, 'all_match': ok}, indent=1))
    print('ALL MATCH' if ok else 'REPRODUCTION FAILED'); sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
