"""Run the signed 870-minute showcase up to the buyer's hosted payment step."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request,urlopen

parser=argparse.ArgumentParser()
parser.add_argument("--env-file",default=".env.showcase")
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
settings=dict(s.split("=",1) for s in (root/args.env_file).read_text().splitlines() if "=" in s and not s.startswith("#"))
assert settings["STRIPE_SECRET_KEY"].startswith(("sk_test_","rk_test_"))
base="http://127.0.0.1:"+settings.get("ODO_API_PORT","8000")+"/api/"
def call(path,body=None):
    req=Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={"Content-Type":"application/json","Authorization":"Bearer "+settings["ODO_TOKEN"]})
    try:
        with urlopen(req,timeout=120) as resp:return json.load(resp)
    except HTTPError as e:
        raise RuntimeError(f"{path} failed ({e.code}): {e.read(512).decode()}") from e

d=call("dashboard")
folder=root/".secrets"/d["period_id"]
folder.mkdir(parents=True,exist_ok=True)
checkpoint=folder/"anchor.json"
if not checkpoint.exists():
    if d["state"]!="OPEN":raise SystemExit("Supply the retained opening checkpoint for this period")
    checkpoint.write_text(json.dumps(call("billing/current/anchor")))
call("service/enroll",{"contract_fingerprint":d["contract"]})
if d["state"]=="OPEN":
    for scenario in ("forged","replay"):
        r=call("simulator/scenario",{"scenario":scenario})
        print(scenario,r["reason"])
    call("simulator/scenario",{"scenario":"reference"})
proof=folder/"proof.json"
proof.write_text(json.dumps(call("billing/current/proof")))
result=json.loads(subprocess.check_output([sys.executable,str(root/"apps/api/proof.py"),str(proof),"--anchor",str(checkpoint)]))
assert result["total_cents"]==4350 and result["minutes"]==870
print("Independent proof verified:",result,flush=True)
d=call("dashboard")
if d["state"] in ("EVIDENCE_VERIFIED","SYNC_PENDING"):
    print("Stripe reconciliation:",call("billing/reconcile",{}),flush=True)
for i in range(80):
    d=call("dashboard")
    if d["state"]!="SYNC_PENDING":break
    time.sleep(3)
if d["state"]=="DRAFT":
    print("Draft validated:",d["stripe"]["invoice"],d["stripe"]["aggregated_minutes"],d["stripe"]["actual_cents"],flush=True)
    call("billing/finalize",{})
    d=call("dashboard")
print("Invoice state:",d["state"],flush=True)
if d["state"] not in ("FINALIZED","PAID"):raise SystemExit("Reconciliation pending or held. Preserve this run and check its outbox.")
assert d["stripe"]["aggregated_minutes"]==870 and d["stripe"]["actual_cents"]==4350
print("Open Buyer View for the hosted test invoice.")
