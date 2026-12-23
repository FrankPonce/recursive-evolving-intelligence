"""PARALLEL-ADAPTIVE verdict under the frozen default-on rule (fixed before any results, 2026-12-21).

    python -I experiments/PARALLEL-C/adaptive_verdict.py OUT ARM [--rerun-candidate]

Adaptive becomes the default ONLY if all hold:
 (a) batch_equiv 0 mismatches (every eq-*.txt) and work-10 s per-task rows identical to batching off on dev592 and dev83,
     both profiles (identity.txt: four 'ROWS IDENTICAL' lines);
 (b) short-input candidates/s with adaptive >= 0.97x of off (speed-short.txt, 4 threads);
 (c) long-input candidates/s with adaptive >= 1.5x of off at 4 threads (speed-long.txt);
 (d) wall-10 s dev83 hidden-valid with adaptive >= off on both profiles, wrong fits not higher by more than 1. If (d) fails
     by exactly 1 task on one profile (and the other passes), that profile is rerun once and the rerun decides
     (wall_rerun_{off,auto}_PROFILE).
Otherwise adaptive is merged as an opt-in mode with batching default OFF.
--rerun-candidate: print only the profile to rerun (or nothing).
"""
import glob, json, os, re, sys

PROFILES = ('legacy-256', 'seq-8192')


def wall(out, arm, p):
    pre = 'wall_rerun' if os.path.exists(f'{out}/wall_rerun_auto_{p}/summary.json') else 'wall'
    s = {k: json.load(open(f'{out}/{pre}_{k}_{p}/summary.json'))['arms'][arm] for k in ('off', 'auto')}
    hv = (s['off']['hidden_valid'], s['auto']['hidden_valid']); wf = (s['off']['wrong_fit'], s['auto']['wrong_fit'])
    deficit = max(hv[0] - hv[1], 0) + max(wf[1] - wf[0] - 1, 0)
    return pre, hv, wf, deficit


def speed(path, t=4):
    m = re.search(rf'SPEED-AUTO threads {t}: .*\(x([0-9.]+)\)', open(path).read())
    return float(m.group(1)) if m else None


def main():
    out, arm = sys.argv[1], sys.argv[2]
    d = {p: wall(out, arm, p) for p in PROFILES}
    if '--rerun-candidate' in sys.argv:
        bad = [p for p in PROFILES if d[p][3] > 0]
        if len(bad) == 1 and d[bad[0]][3] == 1 and d[bad[0]][0] == 'wall':
            print(bad[0])
        return
    eq = [open(f).read() for f in sorted(glob.glob(f'{out}/eq-*.txt'))]
    eq_ok = bool(eq) and all(re.search(r'TOTAL batched runs \d+, mismatching 0\b', t) for t in eq) and \
        all('native vs Python mismatching' not in t or 'native vs Python mismatching 0' in t for t in eq)
    ident = [l for l in open(f'{out}/identity.txt').read().splitlines() if l.startswith(('dev592', 'dev83'))]
    rows_ok = len(ident) == 4 and all('ROWS IDENTICAL' in l for l in ident)
    a = eq_ok and rows_ok
    sb, sc = speed(f'{out}/speed-short.txt'), speed(f'{out}/speed-long.txt')
    b = sb is not None and sb >= 0.97
    c = sc is not None and sc >= 1.5
    print(f'(a) equivalence 0 mismatches: {eq_ok}; work-10 s rows identical (4 pairs): {rows_ok} -> {"pass" if a else "FAIL"}')
    print(f'(b) short inputs, adaptive / off at 4 threads: x{sb} (>= 0.97) -> {"pass" if b else "FAIL"}')
    print(f'(c) long inputs, adaptive / off at 4 threads: x{sc} (>= 1.5) -> {"pass" if c else "FAIL"}')
    dd = True
    for p in PROFILES:
        pre, hv, wf, deficit = d[p]
        ok = deficit == 0
        dd = dd and ok
        print(f'(d) wall {p}{" (rerun)" if pre == "wall_rerun" else ""}: hidden-valid off {hv[0]} adaptive {hv[1]}; wrong fits off {wf[0]} adaptive {wf[1]} -> {"pass" if ok else "FAIL"}')
    ok = a and b and c and dd
    print('VERDICT:', 'MAKE ADAPTIVE THE DEFAULT (rule met)' if ok else 'MERGE ADAPTIVE AS OPT-IN, BATCHING DEFAULT OFF (rule not met)')


if __name__ == '__main__':
    main()
