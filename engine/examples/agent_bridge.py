"""Opt-in external proposer: trusted subprocess, JSON stdin -> JSON stdout.
The external process is NOT sandboxed. Do not use untrusted commands.
"""
import argparse, json, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from exnihilo.engine import Engine

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--db',required=True); p.add_argument('--command-json',required=True,help='JSON array of executable and arguments'); p.add_argument('--timeout',type=float,default=90); p.add_argument('--rounds',type=int,default=1); p.add_argument('--steps-between',type=int,default=20)
    a=p.parse_args(); command=json.loads(a.command_json)
    if not isinstance(command,list) or not command or not all(isinstance(s,str) and s for s in command): p.error('invalid command array')
    if min(a.rounds,a.steps_between,a.timeout)<=0: p.error('positive budgets required')
    e=Engine(a.db)
    try:
        for _ in range(a.rounds):
            if e.status()['sealed']: raise ValueError('run sealed')
            result=subprocess.run(command,input=json.dumps(e.context()),text=True,capture_output=True,timeout=a.timeout,check=True)
            proposal=json.loads(result.stdout); q=e.submit(proposal)
            for i in range(a.steps_between): e.step()
            print(json.dumps({'queued_id':q,'status':e.status()}),flush=True)
    finally: e.close()
if __name__=='__main__': main()
