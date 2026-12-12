"""Fresh local Compose rehearsal. Requires Playwright, a browser, and cryptography."""
import argparse
import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path
from urllib.request import urlopen

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--browser",default="msedge")
parser.add_argument("--screenshot",type=Path)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
project="odo-accept-"+uuid.uuid4().hex[:12]
env={**os.environ,"ODO_WEB_PORT":"13123","ODO_API_PORT":"18123","STRIPE_SECRET_KEY":"","STRIPE_WEBHOOK_SECRET":""}
def compose(*args):
    subprocess.run(["docker","compose","-p",project,*args],check=True,env=env,cwd=root)
def dashboard():
    with urlopen("http://127.0.0.1:13123/api/dashboard",timeout=5) as r: return json.load(r)
try:
    compose("up","--no-build","-d","--wait")
    for attempt in range(15):
        try:
            dashboard()
            break
        except OSError:
            if attempt==14: raise
            time.sleep(1)
    command=[sys.executable,str(root/"scripts/ui_smoke.py"),"--port","13123","--browser",args.browser]
    if args.screenshot: command.extend(["--screenshot",str(args.screenshot)])
    subprocess.run(command,check=True,env=env)
    compose("restart","gateway","api")
    compose("up","-d","--wait")
    state=dashboard()
    assert state["state"]=="EVIDENCE_VERIFIED" and state["physical"]==3652200 and state["calculation"]["total_cents"]==4350
    print("PASS: independent offline verification, physical counter and frozen proof after restart")
finally:
    compose("down","--volumes")
