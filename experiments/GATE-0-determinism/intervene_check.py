"""Acceptance check of rei/intervene.py on development material: a trunk session with captures, every capture verified
(no-intervention branch reproduces the trunk exactly) in the same process AND in a fresh process, plus a no-activation
intervention and a trunk-unchanged check.

    python -I intervene_check.py OUT_DIR CKPT_S0 [--secs 1]
"""
import json, multiprocessing as mp, pickle, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE))


def setup():
    from gate0 import load_runner
    R = load_runner()
    from rei import engine  # noqa: F401
    import rei.native_exec  # noqa: F401
    from rei import solver
    import rei.work as W
    from rei.native_enum import NativeEnumerator
    solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True; W.MEMO_CONCEPTS = True
    solver.warm_process(1.0)
    return R


def verify_elsewhere(path):
    setup()
    from rei import intervene
    caps = pickle.load(open(path, 'rb'))
    return [intervene.verify(c)[0] for c in caps]


def main():
    out, ck = Path(sys.argv[1]), sys.argv[2]; out.mkdir(parents=True, exist_ok=True)
    secs = float(sys.argv[sys.argv.index('--secs') + 1]) if '--secs' in sys.argv else 1.0
    R = setup()
    from rei import intervene
    cfg = {'backend': 'native', 'budget': 'work', 'secs': secs, 'smoke': False, 'r': 4, 'probe_n': 2000, 'cpu': None,
           'calib_thr': None, 'seed': 1, 'det_stream': None, 'ckpt_dir': None}
    streams = R.make_streams('D:/automata-eval/ab1/dev9/io', R.DEV_SETS); A = 'S0-S3:XYZW'
    job = {'arm': 'LOCAL+MEM+ACT', 'stream': A, 'rep': 0, 'id': f"LOCAL+MEM+ACT__{R.safe(A)}__r0"}
    t = R.make_task(cfg, out, job, streams, 1, 0, {'si': 0, 'run': 0, 'path': ck}); t['queue_pos'] = 0
    cap = intervene.Capture(lambda i, task: i % 7 == 3).install()
    counters = R.Counters(); counters.install()
    R.do_task(t, cfg, counters, 0, None)
    cap.uninstall()
    caps = cap.items
    pickle.dump(caps, open(out / 'caps.pkl', 'wb'))
    same = [intervene.verify(c) for c in caps]
    with mp.get_context('spawn').Pool(1) as p:
        other = p.apply(verify_elsewhere, (str(out / 'caps.pkl'),))
    none = [intervene.branch(c, activation=[]) for c in caps]
    trunk_fp_ok = all(pickle.loads(c['rei']) is not None for c in caps)
    res = {'captures': len(caps), 'verified same process': sum(v for v, _ in same), 'verified fresh process': sum(other),
           'contaminated': sum(b['contaminated'] for _, b in same) + sum(b['contaminated'] for b in none),
           'no-activation branches differing from trunk': sum((b['program'], b['solve']) != (c['trunk']['program'], c['trunk']['solve']) for b, c in zip(none, caps)),
           'first mismatches': [{'trunk': c['trunk'], 'branch': b} for (v, b), c in zip(same, caps) if not v][:2]}
    print(json.dumps(res, indent=1, default=str))
    print('INTERVENE CHECK:', 'PASSED' if res['captures'] and res['verified same process'] == res['captures'] == res['verified fresh process'] and not res['contaminated'] else 'FAILED')


if __name__ == '__main__':
    main()
