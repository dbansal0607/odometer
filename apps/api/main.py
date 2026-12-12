import hmac
import json
import os
import asyncio
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

import ledger as db
import payments
from proof import InvalidEvidence, digest, invoice, require, verify


@asynccontextmanager
async def lifespan(app):
    db.initialize()
    async def poll():
        while True:
            await asyncio.sleep(5)
            try:
                with db.engine.connect() as c:
                    pending=db.period(c)["state"]=="SYNC_PENDING"
                if pending:
                    await asyncio.to_thread(payments.reconcile)
            except Exception as exc:
                import logging
                logging.getLogger("uvicorn.error").warning("Reconciliation pending (%s)",type(exc).__name__)
    task=asyncio.create_task(poll())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="Odometer",version="1.0",lifespan=lifespan)


@app.exception_handler(InvalidEvidence)
async def invalid(request, exc):
    return JSONResponse({"detail":str(exc)},status_code=409)


@app.exception_handler(httpx.HTTPError)
async def unavailable(request,exc):
    return JSONResponse({"detail":"Gateway unavailable. Check the gateway service."},status_code=503)


def operator(authorization: str = Header(default="")):
    token=os.environ.get("ODO_TOKEN","")
    if not token or not hmac.compare_digest(authorization, "Bearer "+token):
        raise HTTPException(401,"Operator authorization required")


class Action(BaseModel):
    seconds: int = Field(default=0, strict=True, ge=0, le=2592000)
    scenario: str = ""


@app.get("/health")
def health():
    return {"status":"ok"}


@app.get("/ready")
def ready():
    with db.engine.connect() as c:
        db.period(c)
    db.gateway()
    return {"status":"ready"}


@app.get("/api/dashboard")
def dashboard():
    gateway=db.gateway()
    with db.engine.begin() as c:
        p=db.period(c)
        first=db.query(c,"SELECT envelope FROM evidence WHERE device='GW-001' ORDER BY seq LIMIT 1").scalar_one()
        recent=list(db.query(c,"SELECT envelope FROM evidence WHERE device='GW-001' ORDER BY seq DESC LIMIT 8").scalars())
        latest=recent[0]
        calc=invoice(latest["counter_seconds"]-first["counter_seconds"],p["terms"])
        return dict(period_id=p["id"],state=p["state"],terms=p["terms"],contract=p["contract"],
                    starts=p["starts"],ends=p["ends"],identity=db.identity(c),calculation=calc,
                    physical=gateway["counter"],clock=gateway["clock"],running=gateway["running"],
                    connected=gateway["connected"],verified=latest["counter_seconds"],count=latest["sequence"],
                    opening_counter=first["counter_seconds"],enrolled=bool(db.query(c,"SELECT 1 FROM enrollment WHERE period=:p",p=p["id"]).scalar()),
                    recent=recent,stripe=p["stripe"],
                    stripe_configured=os.getenv("STRIPE_SECRET_KEY","").startswith(("sk_test_","rk_test_")),
                    incidents=list(db.query(c,"SELECT * FROM incident ORDER BY id DESC LIMIT 12").mappings()),
                    webhook=list(db.query(c,"SELECT * FROM webhook ORDER BY id DESC LIMIT 12").mappings()))


@app.get("/api/machines")
def machines():
    with db.engine.connect() as c:
        return list(db.query(c,"SELECT * FROM machine").mappings())


@app.get("/api/machines/CNC-001")
def machine():
    return dashboard()


@app.get("/api/machines/CNC-001/ledger")
def ledger(after:int=Query(default=0,ge=0),limit:int=Query(default=100,ge=1,le=500)):
    with db.engine.connect() as c:
        return list(db.query(c,"SELECT envelope FROM evidence WHERE device='GW-001' AND seq>:cursor ORDER BY seq LIMIT :n",cursor=after,n=limit).scalars())


class Enrollment(BaseModel):
    contract_fingerprint: str = Field(pattern="^[a-f0-9]{64}$")


@app.post("/api/service/enroll",dependencies=[Depends(operator)])
def enroll(body: Enrollment):
    with db.engine.begin() as c:
        p=db.period(c,True)
        require(body.contract_fingerprint==p["contract"],"CONTRACT_CHANGED")
        db.query(c,"INSERT INTO enrollment(period,buyer,contract) VALUES(:p,:buyer,:contract) ON CONFLICT DO NOTHING",
                 p=p["id"],buyer=p["terms"]["buyer"],contract=p["contract"])
        return {"state":"CNC Care Pro active","contract":p["contract"],"period":p["id"]}


@app.get("/api/contracts")
def contracts():
    with db.engine.connect() as c:
        return list(db.query(c,"SELECT * FROM contract ORDER BY fingerprint").mappings())


class Contract(BaseModel):
    version: int = Field(gt=1,strict=True)
    base_cents: int = Field(ge=0,le=99999999,strict=True)
    included_minutes: int = Field(ge=0,le=1000000,strict=True)
    cents_per_minute: int = Field(ge=0,le=100000,strict=True)


@app.post("/api/contracts",dependencies=[Depends(operator)])
def contract(body:Contract):
    terms={**db.TERMS,**body.model_dump()}
    with db.engine.begin() as c:
        db.period(c,True)
        if db.query(c,"SELECT 1 FROM contract WHERE (terms->>'version')= :v",v=str(body.version)).scalar():
            raise HTTPException(409,"Version already registered")
        db.query(c,"INSERT INTO contract VALUES (:f,CAST(:t AS jsonb))",f=digest(terms),t=json.dumps(terms))
    return {"fingerprint":digest(terms),"terms":terms}


@app.post("/api/telemetry/ingest",dependencies=[Depends(operator)])
async def ingest(request:Request):
    def unique(pairs):
        result=dict(pairs)
        require(len(result)==len(pairs),"DUPLICATE_FIELDS")
        return result
    return db.accept(json.loads(await request.body(),object_pairs_hook=unique))


@app.post("/api/simulator/{action}",dependencies=[Depends(operator)])
def simulate(action:str,body:Action):
    if os.getenv("ODO_DEMO_MODE")!="true":
        raise HTTPException(403,"Demo controls disabled")
    with db.engine.begin() as lock:
        db.query(lock,"SELECT pg_advisory_xact_lock(75432)")
        if action=="scenario":
            if body.scenario=="reference":
                return db.reference_run()
            if body.scenario=="recovery":
                g=db.gateway()
                require(g["connected"] and g["clock"]+60<=db.END,"RECOVERY_REQUIRES_OPEN_CONNECTED_PERIOD")
                require(db.period(lock)["state"]=="OPEN","PERIOD_FROZEN")
                start=db.snapshot()
                require(start["outcome"]!="rejected",start["reason"])
                db.gateway("start")
                try:
                    db.gateway("disconnect")
                    offline=db.gateway("advance",seconds=60)
                finally:
                    db.gateway("reconnect")
                    if not g["running"]: db.gateway("stop")
                recovered=db.snapshot()
                return {**recovered,"offline_counter":offline["counter"],"previous_accepted":start["input"]["counter_seconds"]}
            if body.scenario=="invoice-mismatch":
                from payments import validate_totals
                p=db.period(lock)
                amount=dashboard()["calculation"]["total_cents"]
                try:
                    validate_totals({"currency":"usd","total":amount+1,"amount_due":amount},amount)
                except InvalidEvidence as exc:
                    audit=db.query(lock,"INSERT INTO incident(reason,blocking,period) VALUES (:r,false,:p) RETURNING id",r=str(exc),p=p["id"]).scalar()
                    return {"outcome":"rejected","reason":str(exc),"audit_id":audit,"input":{"expected_cents":amount,"received_cents":amount+1}}
            require(body.scenario in {"forged","replay","conflict","rollback","impossible"},"UNKNOWN_SCENARIO")
            return db.snapshot(body.scenario)
        if action=="snapshot": return db.snapshot()
        require(action in {"start","stop","advance","disconnect","reconnect"},"UNKNOWN_ACTION")
        return db.gateway(action,seconds=body.seconds)


@app.post("/api/billing/close-period",dependencies=[Depends(operator)])
def close():
    return db.close()


def evidence(which):
    with db.engine.begin() as c:
        p=db.period(c)
        if which=="anchor":
            return db.anchor(p,db.identity(c),db.records(c))
        require(p["frozen"] is not None,"Close the period to download its proof")
        return {**p["frozen"],"stripe_observation":p["stripe"],"billing_state":p["state"]}


@app.get("/api/billing/current/anchor")
def anchor():
    return evidence("anchor")


@app.get("/api/billing/current/proof")
def proof():
    return evidence("proof")


@app.get("/api/billing/current")
def billing():
    return dashboard()


@app.post("/api/billing/verify",dependencies=[Depends(operator)])
def verify_proof(body:dict):
    try:
        return verify(body["bundle"],body["anchor"])
    except (KeyError,TypeError,IndexError) as exc:
        raise HTTPException(422,"Malformed proof or checkpoint") from exc


@app.post("/api/billing/reconcile",dependencies=[Depends(operator)])
def reconcile():
    return payments.reconcile()


@app.post("/api/billing/finalize",dependencies=[Depends(operator)])
def finalize():
    return payments.finalize()


@app.post("/api/webhooks/stripe")
async def webhook(request:Request):
    return await asyncio.to_thread(payments.event_received,await request.body(),request.headers.get("Stripe-Signature",""))


@app.exception_handler(payments.stripe.StripeError)
async def stripe_error(request, exc):
    return JSONResponse({"detail":"Stripe request failed. Inspect the sandbox request log and retry reconciliation.",
                         "request_id":getattr(exc,"request_id",None)}, status_code=502)
