"""Use distinct Python standard-library source files, first 4096 bytes each.
No network; actual software artifacts, not customer data. Files not packaged separately.
"""
import sysconfig, json,sys
from pathlib import Path
from exnihilo.frontier import Frontier,init,sha
from exnihilo.runtime import build
from exnihilo.market import explore
root=Path(sysconfig.get_path('stdlib'));out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
names=['argparse.py','ast.py','base64.py','bisect.py','calendar.py','csv.py','dataclasses.py','decimal.py','difflib.py','enum.py','fnmatch.py','fractions.py','functools.py','glob.py','hashlib.py','heapq.py','inspect.py','ipaddress.py','json/decoder.py','json/encoder.py','logging/__init__.py','pathlib.py','random.py','re/_parser.py','statistics.py','textwrap.py','tokenize.py','typing.py']
rows=[(n,(root/n).read_bytes()[:4096]) for n in names if (root/n).is_file()];rows=[(n,b) for n,b in rows if b];train=rows[::2];hold=rows[1::2]
(out/'corpus_manifest.json').write_text(json.dumps({'origin':'local Python standard library','python':sys.version,'train':[{'file':n,'sha256':sha(b),'bytes':len(b)} for n,b in train],'holdout':[{'file':n,'sha256':sha(b),'bytes':len(b)} for n,b in hold]},indent=2)+'\n')
db=out/'real.sqlite';init(db,2026,[b for _,b in train],[b for _,b in hold]);e=Frontier(db)
for _ in range(100):e.step()
# Local excerpt snapshots obtained in this conversation's web search; no automatic retrieval claim.
explore(e,Path(__file__).with_name('market.json'))
report=build(e,out/'product');(out/'real_summary.json').write_text(json.dumps({'status':e.status(),'business':report},indent=2)+'\n');print(e.status(),flush=True);e.close()
