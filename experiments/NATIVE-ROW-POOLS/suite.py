"""NATIVE-LOOKUP's suite runner with REI_ROW_POOLS set in every test process:      python suite.py MODE TREE OUT.json JOBS [LIMIT]"""
import importlib.util
import subprocess
import sys
from pathlib import Path

s = importlib.util.spec_from_file_location('lookup_suite', Path(__file__).resolve().parents[1] / 'NATIVE-LOOKUP' / 'suite.py')
S = importlib.util.module_from_spec(s); s.loader.exec_module(S)

if __name__ == '__main__':
    mode = sys.argv.pop(1); real = subprocess.run
    subprocess.run = lambda *a, env, **k: real(*a, env=dict(env, REI_ROW_POOLS=mode), **k)
    S.main()
