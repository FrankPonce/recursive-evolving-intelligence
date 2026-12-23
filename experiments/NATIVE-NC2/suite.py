"""NATIVE-LOOKUP's suite runner with an arm's switches set in every test process:      python suite.py ARM TREE OUT.json JOBS [LIMIT]"""
import importlib.util
import subprocess
import sys
from pathlib import Path

s = importlib.util.spec_from_file_location('lookup_suite', Path(__file__).resolve().parents[1] / 'NATIVE-LOOKUP' / 'suite.py')
S = importlib.util.module_from_spec(s); s.loader.exec_module(S)
ARMS = {'P': ('python', 'python'), 'A': ('native', 'python'), 'B': ('native', 'native')}

if __name__ == '__main__':
    pools, nc2 = ARMS[sys.argv.pop(1)]; real = subprocess.run
    subprocess.run = lambda *a, env, **k: real(*a, env=dict(env, REI_STAGE_POOLS=pools, REI_NC2=nc2), **k)
    S.main()
