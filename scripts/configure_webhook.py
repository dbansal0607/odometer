"""Register the HTTPS demo endpoint in Stripe test mode and store its secret locally.
Run in the API image with the ignored environment file mounted at /config/odo.env.
"""
import hashlib
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

import stripe

def main():
    url=sys.argv[1]
    u=urlsplit(url)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.path!="/api/webhooks/stripe" or u.query or u.fragment:
        raise SystemExit("Supply the public HTTPS /api/webhooks/stripe endpoint.")
    path=Path("/config/odo.env")
    rows=path.read_text().splitlines()
    key=os.environ.get("STRIPE_SECRET_KEY","")
    if not key.startswith(("sk_test_","rk_test_")): raise SystemExit("Approved sandbox key required.")
    api=stripe.StripeClient(key,stripe_version="2025-12-15.clover").v1
    known=next((x for x in api.webhook_endpoints.list({"limit":100}).auto_paging_iter() if x.url==url),None)
    if known:
        print("Existing sandbox endpoint:",known.id,"·",known.status)
        return
    if any(s.startswith("STRIPE_WEBHOOK_SECRET=") and s.partition("=")[2].strip() for s in rows):
        raise SystemExit("Local signing secret already set. Use a separate demo environment for this endpoint.")
    options={"idempotency_key":"odo-webhook-"+hashlib.sha256(url.encode()).hexdigest()}
    endpoint=api.webhook_endpoints.create({"url":url,"api_version":"2025-12-15.clover",
                "enabled_events":["invoice.created","invoice.finalized","invoice.paid","invoice.payment_failed"],
                "description":"Odometer judge demonstration","metadata":{"application":"odometer"}},options)
    if endpoint.livemode or not endpoint.secret.startswith("whsec_"):raise SystemExit("Unexpected endpoint response")
    rows=[s for s in rows if not s.startswith("STRIPE_WEBHOOK_SECRET=")]
    path.write_text("\n".join(rows+["STRIPE_WEBHOOK_SECRET="+endpoint.secret])+"\n")
    print("Configured sandbox endpoint:",endpoint.id,"·",endpoint.status)
if __name__=="__main__":
    main()
