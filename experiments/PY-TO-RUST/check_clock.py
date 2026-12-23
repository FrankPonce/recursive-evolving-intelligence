"""Why the profile's clock check failed.      python check_clock.py RESULTS_FOLDER      (written after the run; report.py and its check are unchanged)

report.py adds up the sampler's time per Rust entry point. A Rust call inside another one (Rust, then Python called back, then Rust) is in that sum twice, while the wrappers'
clock counts every second once. Here the part certainly counted twice is taken off: time in Rust below another Rust call. Python below two Rust calls may still be double, so the
corrected figure is an upper bound."""
import collections
import glob
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", newline="\n")

for title, d in (('Single shot', 'prof_ss'), ('Lifelong', 'prof_life')):
    T = {k: collections.Counter() for k in ('rust_s', 'rust_n', 'inc', 'incrust')}; leaf = collections.Counter(); tot = 0.0
    for f in glob.glob(f'{sys.argv[1]}/{d}/p*.json'):
        o = json.load(open(f, encoding='utf-8'))
        for k in T: T[k].update(o[k])
        for _, stage, x, _, v in o['self']:
            if stage.startswith('outside'): continue
            tot += v
            if x.startswith('rust:'): leaf[x] += v
    R = T['rust_s']; clock = sum(R.values()); inc = sum(T['inc'][k] for k in R); below = sum(T['incrust'][k] for k in R); rust = sum(leaf.values()); twice = below - rust; back = inc - below
    print(f'## {title}\n\n- clock {clock:.1f} s; sampler as reported {inc:.1f} s ({100 * (inc / clock - 1):+.1f} %); counted twice {twice:.1f} s; corrected at most {inc - twice:.1f} s ({100 * ((inc - twice) / clock - 1):+.1f} %)')
    print(f'- Rust alone: sampler {rust:.1f} s = {100 * rust / tot:.1f} % of {tot:.0f} s; clock less the Python called back {clock - back:.1f} s = {100 * (clock - back) / tot:.1f} %\n')
    print('| entry point | calls | clock s | sampler s | of it in a nested Rust call | difference per call, µs |\n|---|---|---|---|---|---|')
    for k, v in R.most_common(8): print(f'| {k[5:]} | {T["rust_n"][k]} | {v:.1f} | {T["inc"][k]:.1f} | {T["incrust"][k] - leaf[k]:.1f} | {1e6 * (T["inc"][k] - v) / T["rust_n"][k]:.1f} |')
    print()
