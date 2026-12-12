"""Provision the approved test catalog for the current run. Execute inside the API container."""
import sys
sys.path.insert(0,"/srv")
import time
import ledger as db
from payments import bind_account, client, persist, sandbox
from proof import require


def main():
    api=client()
    bind_account(api)
    with db.engine.begin() as c:
        p=db.period(c,True)
        s=p["stripe"]
        if "catalog_started" not in s:
            s["catalog_started"]=int(time.time())
            persist(c,p,p["state"],s)
    meta={"application":"odometer","odometer_period":p["id"]}
    name="odo_minutes_"+p["id"].replace("-","")
    # Persist each confirmed mapping before the next external operation.
    def ensure(key,resource,params):
        with db.engine.begin() as c:
            current=db.period(c,True)
            mapped=current["stripe"]
            if key in mapped:
                remote=sandbox(resource.retrieve(mapped[key]))
                return remote.id
            require(time.time()-mapped["catalog_started"] < 23*3600, "CATALOG_RECONCILIATION_REQUIRED")
            obj=sandbox(resource.create(params,{"idempotency_key":"odo-"+p["id"]+"-catalog-"+key}))
            mapped[key]=obj.id
            persist(c,current,current["state"],mapped)
            return obj.id
    customer=ensure("customer",api.customers,{"name":"Dubai Precision Works","email":"billing@dubai-precision.example",
                    "address":{"line1":"1 Demo Industrial Road","city":"Dubai","country":"AE"},"metadata":meta})
    product=ensure("product",api.products,{"name":"CNC Care Pro — Monitoring & Maintenance",
                   "description":"Monthly industrial monitoring and maintenance for CNC-001.","metadata":meta})
    meter=ensure("meter",api.billing.meters,{"display_name":"Verified Spindle Minutes","event_name":name,"default_aggregation":{"formula":"sum"}})
    terms=p["terms"]
    standard={"product":product,"currency":"usd","metadata":meta}
    ensure("base_price",api.prices,{**standard,"unit_amount":terms["base_cents"]})
    ensure("overage_price",api.prices,{**standard,"unit_amount":terms["cents_per_minute"]})
    ensure("monthly_base_price",api.prices,{**standard,"unit_amount":terms["base_cents"],"recurring":{"interval":"month"}})
    ensure("metered_price",api.prices,{**standard,"billing_scheme":"tiered","tiers_mode":"graduated",
               "recurring":{"interval":"month","usage_type":"metered","meter":meter},
               "tiers":[{"up_to":terms["included_minutes"],"unit_amount":0},{"up_to":"inf","unit_amount":terms["cents_per_minute"]}]})
    print("Verified sandbox catalog for run",p["id"],"customer",customer,"product",product,"meter",meter)


if __name__=="__main__":
    main()
