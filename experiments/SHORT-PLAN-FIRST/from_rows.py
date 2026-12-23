"""SHORT-PLAN-FIRST: what existing rows say about a short complete plan before the full one. Reads rows, runs no solver.

    python experiments/SHORT-PLAN-FIRST/from_rows.py compose SHORT LONG [--cap 60]
    python experiments/SHORT-PLAN-FIRST/from_rows.py firstfit DIR...

compose:  SHORT and LONG are result folders (rows-w*.jsonl) of the same tasks at a short and a long work limit. A task found in
          the short round keeps that answer; otherwise the long round follows. The total is cut at --cap reference seconds.
firstfit: folders of MH2V-CONFIRM, which hold the default and the arm without the search for alternatives."""
import argparse, collections, glob, json, statistics as st

SCALE = 10 ** 11


def rows(folder):
    out = []
    for f in sorted(glob.glob(folder + '/rows-w*.jsonl')):
        with open(f, encoding='utf-8') as h:
            out += [json.loads(line) for line in h if line.strip()]
    return out


def label(r):
    return 'none' if not r.get('found') else {True: 'right', False: 'wrong'}.get(r.get('hidden_kernel'), 'unjudged')


def sec(r):
    return r['units'] / SCALE


def line(v):
    v = sorted(v); q = lambda p: v[int(p * (len(v) - 1))]
    return f'n {len(v)} mean {st.mean(v):.2f} p25 {q(.25):.2f} median {st.median(v):.2f} p75 {q(.75):.2f} p90 {q(.9):.2f} max {v[-1]:.2f}'


def compose(short, long, cap):
    """[(label, reference seconds, label lost to the cap or None)] by task"""
    assert short.keys() == long.keys(), 'the two folders hold different tasks'
    out = {}
    for i, a in short.items():
        b = long[i]
        if label(a) != 'none':
            out[i] = (label(a), sec(a), None); continue
        t = sec(a) + sec(b)
        cut = t > cap and label(b) != 'none'
        out[i] = ('none' if cut else label(b), min(t, cap), label(b) if cut else None)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('compose'); c.add_argument('short'); c.add_argument('long'); c.add_argument('--cap', type=float, default=60)
    f = sub.add_parser('firstfit'); f.add_argument('dirs', nargs='+')
    a = ap.parse_args()
    if a.cmd == 'compose':
        S, L = ({r['id']: r for r in rows(d)} for d in (a.short, a.long)); C = compose(S, L, a.cap)
        for name, X in (('short alone', {i: (label(r), sec(r)) for i, r in S.items()}),
                        ('long alone', {i: (label(r), sec(r)) for i, r in L.items()}), ('short, then long', C)):
            print(name, dict(collections.Counter(v[0] for v in X.values())), f'total {sum(v[1] for v in X.values()):.0f}')
            for k in ('right', 'none'):
                print('   ', k, line([v[1] for v in X.values() if v[0] == k]))
        print('answers lost to the cap:', dict(collections.Counter(v[2] for v in C.values() if v[2])))
    else:
        R = collections.defaultdict(dict)
        for d in a.dirs:
            for r in rows(d):
                R[r['id']]['first' if r['arm'].endswith('preMH2V') else 'default'] = r
        F = [p for p in R.values() if label(p['first']) != 'none']
        print('first fit ', line([sec(p['first']) for p in F])); print('default   ', line([sec(p['default']) for p in F]))
        print(f"share of the work after the first fit {1 - sum(sec(p['first']) for p in F) / sum(sec(p['default']) for p in F):.3f}")
        print('label without -> with alternatives', {f'{x} -> {y}': n for (x, y), n in collections.Counter(
            (label(p['first']), label(p['default'])) for p in F).items()})


if __name__ == '__main__':
    main()
