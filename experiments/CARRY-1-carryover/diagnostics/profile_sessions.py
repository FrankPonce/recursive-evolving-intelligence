"""Profile a real REI workload (observation only): LOCAL lifelong REI, sessions S0A + S1A, as in CARRY-1."""
import sys, cProfile, pstats, time, collections as C
sys.path.insert(0, 'D:/Repos/REI'); sys.path.insert(0, 'D:/Repos/REI/experiments/CARRY-1-carryover')
import run as R
from rei.solver import warm_process
E = 'D:/automata-eval/ab1/dev9/io'; secs = float(sys.argv[1])
stream = [{'name': 'S0A', 'identity': 'S0', 'path': f'{E}/S0A-io.json'}, {'name': 'S1A', 'identity': 'S1', 'path': f'{E}/S1A-io.json'}]
warm_process(1.0); rei = R.new_rei()
pr = cProfile.Profile(); t0 = time.time(); c0 = time.process_time()
pr.enable()
for si, s in enumerate(stream):
    R.run_session(rei, s, si, stream, {'secs': secs, 'smoke': False}, {'arm': 'prof', 'rep': 0})
pr.disable()
print('wall', round(time.time() - t0, 1), 'cpu', round(time.process_time() - c0, 1))
pr.dump_stats(f'prof-{int(secs)}.pstats')
st = pstats.Stats(pr); tot = sum(v[2] for v in st.stats.values())
bymod = C.Counter()
for (f, ln, fn), v in st.stats.items():
    key = f.replace('\\', '/').split('/REI/')[-1] if '/REI/' in f.replace('\\', '/') else ('<builtin>' if f == '~' else f.replace('\\', '/').split('/')[-1])
    bymod[key] += v[2]
print('total tottime', round(tot, 1))
print('\n== self time by file ==')
for k, v in bymod.most_common(22): print(f'{100*v/tot:5.1f}%  {k}')
print('\n== top functions by self time ==')
rows = sorted(st.stats.items(), key=lambda kv: -kv[1][2])[:40]
for (f, ln, fn), v in rows:
    short = f.replace('\\', '/').split('/REI/')[-1]
    print(f'{100*v[2]/tot:5.1f}%  calls {v[1]:>10}  {short}:{ln} {fn}')
