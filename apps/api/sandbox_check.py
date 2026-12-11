"""Inspect assigned Stripe sandbox capabilities using an isolated test customer."""
import time
import uuid

import payments

def main():
    api=payments.client()
    run=uuid.uuid4().hex
    def make(resource,params,op):
        return payments.sandbox(resource.create(params,{"idempotency_key":"odo-check-"+run+"-"+op}))
    customer=make(api.customers,{"name":"Odometer capability check","metadata":{"run":run}},"customer")
    payments.sandbox(api.customers.retrieve(customer.id))
    product=make(api.products,{"name":"Odometer sandbox capability check"},"product")
    make(api.prices,{"product":product.id,"unit_amount":5,"currency":"usd"},"price")
    name="odo_check_"+run
    meter=make(api.billing.meters,{"display_name":"Odometer capability check","event_name":name,"default_aggregation":{"formula":"sum"}},"meter")
    stamp=int(time.time())//60*60-1
    make(api.billing.meter_events,{"event_name":name,"identifier":run,"timestamp":stamp,"payload":{"stripe_customer_id":customer.id,"value":"1"}},"event")
    draft=make(api.invoices,{"customer":customer.id,"auto_advance":False,"pending_invoice_items_behavior":"exclude","metadata":{"run":run}},"draft")
    print("Sandbox customer, product, price, meter, event and draft verified:",draft.id)
    import os
    print("Webhook secret configured:",bool(os.getenv("STRIPE_WEBHOOK_SECRET")))
    for delay in (0,2,4,8,16,32):
        time.sleep(delay)
        if payments.summary(api,{"stripe":{"customer":customer.id,"meter":meter.id}},stamp)==1:
            print("Real meter summary verified. Draft retained in the sandbox.")
            return
    raise SystemExit("SYNC_PENDING: summary has not converged. Inspect the existing sandbox run "+run)

if __name__=="__main__":
    main()
