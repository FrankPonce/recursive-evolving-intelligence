"""LIFE-1 lifelong arm: a fresh continuation of REI in a temporary lineage studies the curricula in order (PLAN.md).
    python run.py LINEAGE_DIR OUT.json IO.json [IO.json ...]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rei.life import start, study  # noqa: E402

if __name__ == '__main__':
    lin, out, files = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
    start(lin)
    Path(out).write_text(json.dumps(study(files, 10.0, path=lin), indent=1))
