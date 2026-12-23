"""Trusted isolated evaluator entry point. It never opens a discovery database."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from exnihilo.arena import judge_frozen
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('bundle and holdout required')
    bundle=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    holdout=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
    print(json.dumps(judge_frozen(bundle,holdout),allow_nan=False))
