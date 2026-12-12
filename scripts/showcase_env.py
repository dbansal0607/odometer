"""Create an isolated public demo with fresh local credentials."""
import secrets
import argparse
import re
from pathlib import Path

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--run",default="showcase")
parser.add_argument("--web-port",type=int,default=13000)
parser.add_argument("--api-port",type=int,default=18080)
args=parser.parse_args()
if not re.fullmatch("[a-z0-9][a-z0-9-]{0,35}",args.run):parser.error("Use a short lowercase run name.")
config=root/(".env."+args.run)
if config.name in (".env.example",".env.local"):parser.error("Use a dedicated showcase run name.")
source=dict(row.split("=",1) for row in (root/".env").read_text().splitlines() if "=" in row and not row.startswith("#"))
key=source.get("STRIPE_SECRET_KEY","").strip().strip('"').strip("'")
if not key.startswith(("sk_test_","rk_test_")):raise SystemExit("A Stripe sandbox key is required")
if config.exists():
    current=dict(line.split("=",1) for line in config.read_text().splitlines() if "=" in line)
    if current.get("STRIPE_SECRET_KEY")!=key:raise SystemExit("Showcase uses another key. Preserve it and create a new isolated demo.")
else:
    values={key:secrets.token_hex(24) for key in ("POSTGRES_PASSWORD","ODO_DB_PASSWORD","ODO_TOKEN","ODO_OPERATOR_PASSWORD")}
    values.update(STRIPE_SECRET_KEY=key,STRIPE_WEBHOOK_SECRET="",ODO_API_PORT=str(args.api_port),
                  ODO_WEB_PORT=str(args.web_port),ODO_DEMO_MODE="true")
    with config.open("x") as f:
        for k,v in values.items():f.write(k+"="+v+"\n")
settings=dict(row.split("=",1) for row in config.read_text().splitlines() if "=" in row)
private=root/".secrets"
private.mkdir(exist_ok=True)
(private/(args.run+"-operator.txt")).write_text("Username: operator\nPassword: "+settings["ODO_OPERATOR_PASSWORD"]+"\n")
print("Showcase configuration ready.")
