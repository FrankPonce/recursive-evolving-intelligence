"""Materialize a two-session family (brief-v3) into one I/O file per session, with the unchanged AB-1 materializer.
Run with `python -I` from a folder outside the repository (the author's code is executed here only).
    python -I materialize_sessions.py FAMILY.json OUTDIR      -> OUTDIR/<FAM>A-io.json, OUTDIR/<FAM>B-io.json"""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'AB-1-recursive-abstraction'))
import materialize as M  # noqa: E402

if __name__ == '__main__':
    src, out = sys.argv[1], Path(sys.argv[2]); fam = json.load(open(src, encoding='utf-8-sig'))
    for S in ('A', 'B'):
        one = {'family': fam['family'] + S, 'concepts': fam['concepts'], 'tasks': fam['sessions'][S]}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / f"{one['family']}.json"; p.write_text(json.dumps(one), encoding='utf-8')
            M.main(str(p), str(out / f"{one['family']}-io.json"))
