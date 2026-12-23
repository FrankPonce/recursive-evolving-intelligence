"""LIFE-2 lifelong arms: a fresh continuation of REI in a temporary lineage studies the curricula in order (PLAN.md).
    python run.py LINEAGE_DIR OUT.json [--relevance] IO.json [IO.json ...]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rei.life import start, study  # noqa: E402

if __name__ == '__main__':
    lin, out = Path(sys.argv[1]), sys.argv[2]
    files = [a for a in sys.argv[3:] if a.endswith('.json')]
    start(lin)
    Path(out).write_text(json.dumps(study(files, 10.0, path=lin, relevance='--relevance' in sys.argv), indent=1))
