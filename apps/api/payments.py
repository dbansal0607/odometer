"""Controlled billing close for an isolated Stripe sandbox customer."""
import json
import os
import time

import stripe
from fastapi import HTTPException

import ledger as db
from proof import InvalidEvidence, digest, require, verify

VERSION="2025-12-15.clover"


def client():
    key=os.getenv("STRIPE_SECRET_KEY","")
    if not key.startswith(("sk_test_","rk_test_")):
        raise HTTPException(503,"Configure an approved Stripe sandbox test key")
    return stripe.StripeClient(key,stripe_version=VERSION,max_network_retries=0).v1


def sandbox(obj):
    require(obj.get("livemode") is False,"UNEXPECTED_MODE")
    return obj


def bind_account(api):
    """Fail closed when a configured key cannot see this run's sandbox resources."""
    account=api.accounts.retrieve_current().id
    with db.engine.begin() as c:
        p=db.period(c,True)
        s=p["stripe"]
        if "account" in s:
            require(s["account"]==account,"SANDBOX_ACCOUNT_CHANGED")
        if "customer" in s:
            customer=sandbox(api.customers.retrieve(s["customer"]))
            require(customer.metadata.get("odometer_period")==p["id"],"CUSTOMER_SCOPE")
        if "account" not in s:
            persist(c,p,p["state"],{**s,"account":account})


def expected_lines(p):
    calc=p["frozen"]["calculation"]
    lines=[("base",1,p["terms"]["base_cents"])]
    if calc["overage_minutes"]:
        lines.append(("overage",calc["overage_minutes"],p["terms"]["cents_per_minute"]))
    return lines


def persist(c,p,state,s):
    db.query(c,"UPDATE period SET stripe=CAST(:s AS jsonb),state=:state WHERE id=:p",s=json.dumps(s),state=state,p=p["id"])


def validate_totals(inv,expected):
    require(inv["currency"]=="usd","CURRENCY_MISMATCH")
    require(inv["total"]==expected and inv["amount_due"]==expected,"AMOUNT_MISMATCH")


def owned(inv,p):
    sandbox(inv)
    s=p["stripe"]
    require(inv["id"]==s["invoice"] and inv["customer"]==s["customer"],"INVOICE_OWNER")
    require(inv["metadata"].get("odometer_period")==p["id"] and
            inv["metadata"].get("manifest")==digest(p["frozen"]),"INVOICE_METADATA")
    validate_totals(inv,p["frozen"]["calculation"]["total_cents"])


def summary(api,p,stamp):
    s=p["stripe"]
    start=stamp//60*60
    items=api.billing.meters.event_summaries.list(s["meter"],{"customer":s["customer"],"start_time":start,"end_time":start+60})
    return sum(sandbox(row)["aggregated_value"] for row in items.auto_paging_iter())


def gate(api,c,p,stamp):
    db.clear_to_bill(c,p)
    bundle=p["frozen"]
    verify(bundle,db.anchor(p,db.identity(c),db.records(c)))
    s=p["stripe"]
    require(summary(api,p,stamp)==bundle["calculation"]["minutes"],"METER_MISMATCH")
    inv=api.invoices.retrieve(s["invoice"])
    owned(inv,p)
    require(inv["status"]=="draft" and inv["auto_advance"] is False,"DRAFT_REQUIRED")
    want={s[k+"_price"]:(qty,qty*unit) for k,qty,unit in expected_lines(p)}
    for line in api.invoices.line_items.list(inv.id).auto_paging_iter():
        price=line["pricing"]["price_details"]["price"]
        require(price in want and (line["quantity"],line["amount"])==want.pop(price),"LINE_MISMATCH")
        require(line["currency"]=="usd" and line["period"]["start"]==p["starts"] and line["period"]["end"]==p["ends"],"LINE_PERIOD")
    require(not want,"MISSING_LINE")
    return inv


def reserve():
    now=int(time.time())
    with db.engine.begin() as c:
        p=db.period(c,True)
        require(p["frozen"] is not None,"CLOSE_PERIOD_FIRST")
        db.clear_to_bill(c,p)
        if p["state"] in ("DRAFT","FINALIZED","PAID","PAYMENT_FAILED","HELD"):
            return None
        db.query(c,"INSERT INTO outbox(period,op_id,stamp) VALUES (:p,:k,:t) ON CONFLICT DO NOTHING",
                 p=p["id"],k="odo-"+p["id"],t=now//60*60-1)
        row=db.one(c,"SELECT * FROM outbox WHERE period=:p",p=p["id"])
        if row["retry_after"]>now:
            return None
        if row["attempts"]>=12 or (row["first_attempt"] and now-row["first_attempt"]>=23*3600):
            persist(c,p,"HELD",{**p["stripe"],"reason":"RECONCILE_AMBIGUOUS_OPERATION"})
            return None
        db.query(c,"UPDATE outbox SET attempts=attempts+1, first_attempt=COALESCE(first_attempt,:n),retry_after=:retry WHERE period=:p",
                 n=now,retry=now+min(120,2**(row["attempts"]+2)),p=p["id"])
        persist(c,p,"SYNC_PENDING",p["stripe"])
        return row


def reconcile():
    api=client()
    bind_account(api)
    row=reserve()
    if row is None:
        with db.engine.connect() as c: return {"state":db.period(c)["state"]}
    with db.engine.begin() as c:
        p=db.period(c,True)
        if p["state"]!="SYNC_PENDING": return {"state":p["state"]}
        s=p["stripe"]
        suffix=p["id"]
        opts=lambda op:{"idempotency_key":"odo-"+suffix+"-"+op}
        meta={"odometer_period":suffix,"manifest":digest(p["frozen"])}
        def ensure(key,resource,params):
            if key not in s:
                s[key]=sandbox(resource.create(params,opts(key))).id
            return s[key]
        ensure("customer",api.customers,dict(name="Dubai Precision Works",address={"country":"AE","city":"Dubai","line1":"1 Demo Industrial Road"},metadata=meta))
        ensure("product",api.products,dict(name="CNC monitoring and maintenance",metadata=meta))
        event_name="odo_minutes_"+suffix.replace("-","")
        ensure("meter",api.billing.meters,dict(display_name="Verified spindle minutes",event_name=event_name,default_aggregation={"formula":"sum"}))
        calc=p["frozen"]["calculation"]
        if not row["sent"] and calc["minutes"]:
            sandbox(api.billing.meter_events.create(dict(event_name=event_name,identifier=row["op_id"],timestamp=row["stamp"],
                    payload={"stripe_customer_id":s["customer"],"value":str(calc["minutes"])}),opts("usage")))
            db.query(c,"UPDATE outbox SET sent=true WHERE period=:p",p=suffix)
        usage=summary(api,p,row["stamp"])
        s.update(aggregated_minutes=usage,meter_timestamp=row["stamp"],route="controlled close")
        if usage!=calc["minutes"]:
            state="SYNC_PENDING" if usage<calc["minutes"] else "HELD"
            persist(c,p,state,s)
            return {"state":state,"aggregated_minutes":usage}
        ensure("invoice",api.invoices,dict(customer=s["customer"],collection_method="send_invoice",days_until_due=7,
               pending_invoice_items_behavior="exclude",auto_advance=False,currency="usd",metadata=meta,
               description="Monthly CNC monitoring and maintenance · "+suffix))
        for kind,qty,unit in expected_lines(p):
            price=ensure(kind+"_price",api.prices,dict(product=s["product"],currency="usd",unit_amount=unit))
            ensure(kind+"_item",api.invoice_items,dict(customer=s["customer"],invoice=s["invoice"],pricing={"price":price},
                   quantity=qty,description="Monthly service" if kind=="base" else "Additional active spindle minutes",
                   period={"start":p["starts"],"end":p["ends"]},discountable=False))
        try:
            draft=gate(api,c,p,row["stamp"])
        except InvalidEvidence as exc:
            persist(c,p,"HELD",{**s,"reason":str(exc)})
            return {"state":"HELD","reason":str(exc)}
        s["actual_cents"]=draft["total"]
        persist(c,p,"DRAFT",s)
        return {"state":"DRAFT","invoice":s["invoice"]}


def finalize():
    api=client()
    bind_account(api)
    with db.engine.begin() as c:
        p=db.period(c,True)
        s=p["stripe"]
        if p["state"] in ("PAID","FINALIZED"): return {"state":p["state"]}
        require(p["state"]=="DRAFT","DRAFT_REQUIRED")
        # Recover an explicit finalize whose response was lost.
        existing=api.invoices.retrieve(s["invoice"])
        if existing["status"]=="open" and s.get("finalize_requested"):
            inv=existing
        else:
            gate(api,c,p,s["meter_timestamp"])
            if not s.get("finalize_requested"):
                s["finalize_requested"]=True
                persist(c,p,"DRAFT",s)
                c.commit()
                return finalize()
            inv=api.invoices.finalize_invoice(s["invoice"],{"auto_advance":False},{"idempotency_key":"odo-final-"+p["id"]})
        owned(inv,p)
        require(inv["status"]=="open" and inv.get("hosted_invoice_url"),"HOSTED_INVOICE_UNAVAILABLE")
        s["hosted_url"]=inv["hosted_invoice_url"]
        persist(c,p,"FINALIZED",s)
        return {"state":"FINALIZED","hosted_url":s["hosted_url"]}


def event_received(raw,signature):
    secret=os.getenv("STRIPE_WEBHOOK_SECRET","")
    if not secret: raise HTTPException(503,"Configure the sandbox webhook signing secret")
    try:
        event=stripe.Webhook.construct_event(raw,signature,secret)
    except (ValueError,stripe.SignatureVerificationError) as exc:
        raise HTTPException(400,"Invalid webhook signature or payload") from exc
    sandbox(event)
    kind=event.type
    if kind not in ("invoice.created","invoice.finalized","invoice.paid","invoice.payment_failed"):
        return {"result":"ignored"}
    obj=event.data.object
    with db.engine.begin() as c:
        p=db.period(c,True)
        if db.query(c,"SELECT 1 FROM webhook WHERE id=:id",id=event.id).scalar(): return {"result":"duplicate"}
        s=p["stripe"]
        result="unrelated"
        if obj.get("metadata",{}).get("odometer_period")==p["id"] and not s.get("invoice"):
            raise HTTPException(503,"Invoice mapping pending")
        if obj.id==s.get("invoice"):
            api=client()
            inv=api.invoices.retrieve(obj.id)
            owned(inv,p)
            # Creation snapshots precede line insertion. Match payment snapshots in full.
            result="observed"
            if kind=="invoice.paid" and inv.status=="paid":
                owned(obj,p)
                require(inv.amount_remaining==0 and inv.amount_paid==p["frozen"]["calculation"]["total_cents"],"PAYMENT_AMOUNT")
                paid=0
                for item in api.invoice_payments.list({"invoice":obj.id,"status":"paid"}).auto_paging_iter():
                    if item.payment.type!="payment_intent": continue
                    pi=sandbox(api.payment_intents.retrieve(item.payment.payment_intent,{"expand":["latest_charge"]}))
                    if pi.status=="succeeded" and pi.currency=="usd" and pi.customer==s["customer"] and pi.latest_charge.payment_method_details.type=="card":
                        paid+=item.amount_paid
                require(paid==inv.amount_paid and s.get("finalize_requested"),"CARD_PAYMENT_UNCONFIRMED")
                persist(c,p,"PAID",s)
                result="paid"
            elif kind=="invoice.payment_failed" and inv.status=="open" and p["state"] in ("FINALIZED","PAYMENT_FAILED"):
                persist(c,p,"PAYMENT_FAILED",s)
                result="payment_failed"
        db.query(c,"INSERT INTO webhook VALUES(:id,:kind,:inv,:r)",id=event.id,kind=kind,inv=obj.id,r=result)
        return {"result":result}
