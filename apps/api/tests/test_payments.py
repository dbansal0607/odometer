import hashlib
import hmac
import json
import time
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from stripe import StripeObject

import ledger as db
import payments as pay
from proof import InvalidEvidence, digest
from test_core import core


def obj(**data):
    return StripeObject.construct_from(data, None)


@pytest.mark.parametrize("total,currency,reason",[(4351,"usd","AMOUNT_MISMATCH"),(4350,"eur","CURRENCY_MISMATCH")])
def test_invoice_gate(total,currency,reason):
    with pytest.raises(InvalidEvidence,match=reason):
        pay.validate_totals(dict(total=total,currency=currency,amount_due=4350),4350)


def test_keyless_and_live_guard(monkeypatch):
    for value in ("","sk_live_example"):
        monkeypatch.setenv("STRIPE_SECRET_KEY",value)
        with pytest.raises(HTTPException): pay.client()
    with pytest.raises(InvalidEvidence):pay.sandbox({"livemode":True})


def test_stripe_lifecycle_mocked(core,monkeypatch):
    db.reference_run()
    with db.engine.connect() as c: p=db.period(c)
    api=MagicMock()
    api.accounts.retrieve_current.return_value=obj(id="acct_demo")
    api.customers.retrieve.return_value=obj(id="cus_demo",livemode=False,metadata={"odometer_period":p["id"]})
    monkeypatch.setattr(pay,"client",lambda:api)
    for resource,name in [(api.customers,"cus_demo"),(api.products,"prod_demo"),(api.billing.meters,"mtr_demo"),(api.invoices,"in_demo"),(api.invoice_items,"ii_demo")]:
        resource.create.return_value=obj(id=name,livemode=False)
    api.prices.create.side_effect=[obj(id="p_base",livemode=False),obj(id="p_overage",livemode=False)]
    api.billing.meter_events.create.return_value=obj(livemode=False)
    def aggregated(n):
        api.billing.meters.event_summaries.list.return_value.auto_paging_iter.side_effect=lambda:iter([{"aggregated_value":n,"livemode":False}])
    aggregated(0)
    assert pay.reconcile()["state"]=="SYNC_PENDING"
    with pytest.raises(InvalidEvidence): pay.finalize()
    aggregated(870)
    inv=dict(id="in_demo",livemode=False,customer="cus_demo",currency="usd",amount_due=4350,total=4350,
             metadata={"odometer_period":p["id"],"manifest":digest(p["frozen"])},status="draft",auto_advance=False)
    api.invoices.retrieve.return_value=obj(**inv)
    api.invoices.line_items.list.return_value.auto_paging_iter.side_effect=lambda:iter([
        dict(pricing={"price_details":{"price":price}},period={"start":p["starts"],"end":p["ends"]},currency="usd",quantity=q,amount=a)
        for price,q,a in [("p_base",1,3000),("p_overage",270,1350)]])
    with db.engine.begin() as c: db.query(c,"UPDATE outbox SET retry_after=0")
    assert pay.reconcile()["state"]=="DRAFT"
    api.billing.meter_events.create.assert_called_once()
    api.invoices.finalize_invoice.return_value=obj(**{**inv,"status":"open","hosted_invoice_url":"https://invoice.stripe.com/example"})
    assert pay.finalize()["state"]=="FINALIZED"
    secret="local-fixture-signing-secret"
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET",secret)
    tick=int(time.time())
    def event(eid,kind,invoice):
        raw=json.dumps(dict(id=eid,object="event",type=kind,livemode=False,data={"object":invoice})).encode()
        signature=hmac.new(secret.encode(),str(tick).encode()+b"."+raw,hashlib.sha256).hexdigest()
        return pay.event_received(raw,f"t={tick},v1={signature}")
    with pytest.raises(HTTPException): pay.event_received(b"{}","invalid")
    assert event("evt_1","invoice.created",{**inv,"id":"other","metadata":{}})["result"]=="unrelated"
    assert event("evt_1","invoice.created",{**inv,"id":"other","metadata":{}})["result"]=="duplicate"
    paid={**inv,"status":"paid","amount_paid":4350,"amount_remaining":0}
    api.invoices.retrieve.return_value=obj(**paid)
    api.invoice_payments.list.return_value.auto_paging_iter.return_value=[obj(payment={"type":"payment_intent","payment_intent":"pi_demo"},amount_paid=4350)]
    api.payment_intents.retrieve.return_value=obj(livemode=False,status="succeeded",currency="usd",customer="cus_demo",latest_charge={"payment_method_details":{"type":"card"}})
    assert event("evt_2","invoice.paid",paid)["result"]=="paid"
    assert event("evt_3","invoice.payment_failed",inv)["result"]=="observed"
    with db.engine.connect() as c: assert db.period(c)["state"]=="PAID"


def test_expired_send_held(core):
    db.reference_run()
    assert pay.reserve()["attempts"]==0
    with db.engine.begin() as c: db.query(c,"UPDATE outbox SET first_attempt=1,retry_after=0")
    assert pay.reserve() is None
    with db.engine.connect() as c: assert db.period(c)["state"]=="HELD"


def test_account_switch_cannot_submit(core,monkeypatch):
    api=MagicMock()
    api.accounts.retrieve_current.return_value=obj(id="acct_first")
    pay.bind_account(api)
    api.accounts.retrieve_current.return_value=obj(id="acct_second")
    monkeypatch.setattr(pay,"client",lambda:api)
    with pytest.raises(InvalidEvidence,match="SANDBOX_ACCOUNT_CHANGED"):
        pay.reconcile()
    api.billing.meter_events.create.assert_not_called()
