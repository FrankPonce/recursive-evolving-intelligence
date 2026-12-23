"""Structured synthesizer against the bounded exhaustive reference (docs/INVENTION_ENGINE.md 73.1; Astra: measure against
the reference on small terms). Random target programs of size 3..6 drawn from the reference grammar (list of numbers in,
number or list out), 8 visible + 16 hidden random inputs; both synthesizers get the same wall budget per task.
  python examples/sigma2_synth_vs_ref.py [--n 40] [--seconds 6] [--seed 7301]
"""
import argparse, json, random, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exnihilo import sigma2 as S, sigma2_ref as R, sigma2_synth as Y  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--n', type=int, default=40); ap.add_argument('--seconds', type=float, default=6)
    ap.add_argument('--seed', type=int, default=7301); a = ap.parse_args(); rng = random.Random(a.seed)
    g = R.Grammar(); pool = []
    for size in (3, 4, 5, 6):
        for t in (R.N, R.LN):
            terms = list(g.it(t, (R.LN,), size)); rng.shuffle(terms); pool += [(size, q) for q in terms[:600]]
    rng.shuffle(pool); rows = []
    for size, target in pool:
        if len(rows) >= a.n: break
        xs = [[rng.randint(-9, 9) for _ in range(rng.randint(0, 7))] for _ in range(24)]
        try: cases = [{'input': x, 'output': S.run(target, x)} for x in xs]
        except (S.Invalid, S.Undefined, S.Exhausted): continue
        if len({json.dumps(c['output']) for c in cases[:8]}) < 3: continue
        vis, hid = cases[:8], cases[8:]
        row = {'target': target, 'size': size}
        for name, fn in (('reference', lambda: R.synthesize(vis, max_size=7, seconds=a.seconds)), ('structured', lambda: Y.synthesize(vis, seconds=a.seconds))):
            t0 = time.perf_counter(); q, st = fn(); dt = time.perf_counter() - t0
            ok = q is not None and all(Y._safe_run(q, c['input']) == c['output'] for c in hid)
            row[name] = {'found': q is not None, 'hidden_ok': ok, 'size': S.nodes(q) if q else None, 'seconds': round(dt, 2)}
        rows.append(row)
    out = {}
    for name in ('reference', 'structured'):
        out[name] = {'found': sum(r[name]['found'] for r in rows), 'hidden_ok': sum(r[name]['hidden_ok'] for r in rows),
                     'false_fits': sum(r[name]['found'] and not r[name]['hidden_ok'] for r in rows),
                     'mean_seconds': round(sum(r[name]['seconds'] for r in rows) / len(rows), 2)}
    out['only_reference'] = sum(r['reference']['hidden_ok'] and not r['structured']['hidden_ok'] for r in rows)
    out['only_structured'] = sum(r['structured']['hidden_ok'] and not r['reference']['hidden_ok'] for r in rows)
    out['structured_larger_than_reference'] = sum(1 for r in rows if r['reference']['hidden_ok'] and r['structured']['hidden_ok'] and r['structured']['size'] > r['reference']['size'])
    print(json.dumps(out, indent=1))
    Path(str(Path(__file__).resolve().parents[1] / 'results' / 'sigma2-synth-vs-ref-2026-12-07.json')).write_text(json.dumps({'summary': out, 'rows': rows}, indent=1))


if __name__ == '__main__':
    main()
