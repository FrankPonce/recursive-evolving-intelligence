"""Short-input timing under the active limits profile (REI_LIMITS): bench.probe (enumeration) and exec_probe
(reference interpreter), checksums and walls, one JSON line. Usage: REI_LIMITS=... python -I timing.py REPS"""
import json, os, sys
sys.path.insert(0, os.getcwd())
from rei import solver  # noqa: F401  (applies REI's defaults, REI_LIMITS included)
from rei import bench, limits
reps = int(sys.argv[1]); runs = []
for _ in range(reps):
    a = bench.probe(20000); b = bench.exec_probe(40000)
    runs.append({'enum_sum': a['checksum'], 'enum_wall': round(a['wall'], 3), 'exec_sum': b.get('checksum'), 'exec_wall': round(b['wall'], 3)})
print(json.dumps({'profile': limits.active(), 'runs': runs}))
