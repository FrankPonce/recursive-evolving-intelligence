import json,time,sys,tempfile
from pathlib import Path
from exnihilo.frontier import Frontier,init
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);results=[]
for seed in (11,42,73):
    for mode in ('adaptive','fixed','random'):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'state.sqlite';init(db,seed);e=Frontier(db);start=time.monotonic()
            for _ in range(60):e.step(mode)
            elapsed=time.monotonic()-start;stats=e.status();cert=e.freeze();e.close()
            results.append({'seed':seed,'mode':mode,'elapsed_seconds':elapsed,**stats,'verified_effects':cert['passed'],'codec_gates':cert['product_gates']});print(results[-1],flush=True)
(out/'benchmark.json').write_text(json.dumps(results,indent=2)+'\n')
