import base64
import hashlib
import json
import os
import uuid

import httpx
from sqlalchemy import create_engine, text

from proof import InvalidEvidence, authenticate, continuity, digest, invoice, require, timestamp, verify

engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
START = 1793491200
END = START + 30 * 86400
TERMS = dict(version=1, machine_id="CNC-001", buyer="buyer", currency="usd", base_cents=3000,
             included_minutes=600, cents_per_minute=5, max_gap_seconds=86400, rounding="floor_period_waive_remainder")


def query(c, sql, **params):
    return c.execute(text(sql), params)


def one(c, sql, **params):
    return dict(query(c, sql, **params).mappings().one())


def gateway(action=None, **body):
    url = os.getenv("GATEWAY_URL","http://gateway:8001") + "/" + (action or "state")
    response = httpx.post(url,json=body,timeout=8) if action else httpx.get(url,timeout=8)
    if response.is_error:
        raise InvalidEvidence(response.json().get("detail","GATEWAY_ERROR"))
    return response.json()


def initialize():
    g = gateway()
    with engine.begin() as c:
        query(c,"INSERT INTO device VALUES ('GW-001','CNC-001',:p) ON CONFLICT DO NOTHING",p=g["public_key"])
        require(identity(c)["public_key"] == g["public_key"],"ENROLLMENT_CHANGED")
        query(c,"INSERT INTO contract VALUES (:h,CAST(:t AS jsonb)) ON CONFLICT DO NOTHING",h=digest(TERMS),t=json.dumps(TERMS))
        query(c,"INSERT INTO period (id,machine,contract,starts,ends) VALUES(:id,'CNC-001',:h,:s,:e) ON CONFLICT DO NOTHING",
              id=str(uuid.uuid4()),h=digest(TERMS),s=START,e=END)
    if g["last"] is None or g["pending"]:
        snapshot()


def identity(c):
    d = one(c,"SELECT id AS device_id,machine AS machine_id,public_key FROM device WHERE id='GW-001'")
    d["public_key_fingerprint"] = hashlib.sha256(base64.b64decode(d["public_key"])).hexdigest()
    return d


def period(c, lock=False):
    sql = "SELECT p.*,v.terms FROM period p JOIN contract v ON v.fingerprint=p.contract WHERE p.machine='CNC-001'"
    return one(c,sql + (" FOR UPDATE OF p" if lock else ""))


def records(c):
    return list(query(c,"SELECT envelope FROM evidence ORDER BY seq").scalars())


def accept(e):
    with engine.begin() as c:
        p = period(c,True)
        try:
            authenticate(e,identity(c))
            known = query(c,"SELECT hash FROM evidence WHERE device=:d AND seq=:s",d=e["device_id"],s=e["sequence"]).scalar()
            if known:
                require(known == digest(e),"CONFLICTING_SEQUENCE")
                return dict(outcome="duplicate",reason="IDENTICAL_REPLAY",hash=known)
            require(p["state"] == "OPEN","PERIOD_FROZEN")
            prev = query(c,"SELECT envelope FROM evidence ORDER BY seq DESC LIMIT 1").scalar()
            observed = timestamp(e["observed_at"])
            require(p["starts"] <= observed <= p["ends"],"OUTSIDE_PERIOD")
            require(prev or observed == p["starts"],"MISSING_OPENING")
            continuity(e,prev,p["terms"])
            require(not query(c,"SELECT 1 FROM evidence WHERE device=:d AND nonce=:n",d=e["device_id"],n=e["nonce"]).scalar(),"NONCE")
            query(c,"INSERT INTO evidence VALUES (:m,:d,:s,:n,:h,CAST(:e AS jsonb))",m=e["machine_id"],d=e["device_id"],
                  s=e["sequence"],n=e["nonce"],h=digest(e),e=json.dumps(e))
            return dict(outcome="accepted",reason="VERIFIED",hash=digest(e))
        except InvalidEvidence as exc:
            reason=str(exc)
            blocking=reason in {"EXCESSIVE_GAP","MISSING_OPENING","OUTSIDE_PERIOD","PERIOD_FROZEN"}
            audit=query(c,"INSERT INTO incident(reason,blocking,period) VALUES (:r,:b,:p) RETURNING id",r=reason,b=blocking,p=p["id"]).scalar()
            return dict(outcome="rejected",reason=reason,audit_id=audit)


def snapshot(action="snapshot"):
    e = gateway(action)
    result = accept(e)
    if action=="snapshot" and result["outcome"] in ("duplicate","accepted"):
        gateway("ack",ack=digest(e))
    return {**result,"input":e}


def anchor(p, who, items):
    require(bool(items),"MISSING_OPENING")
    return dict(identity=who, contract=p["contract"], period_id=p["id"], starts=p["starts"],ends=p["ends"],opening_hash=digest(items[0]))


def bundle(c,p):
    rows = records(c)
    who = identity(c)
    trust = anchor(p,who,rows)
    data = dict(identity=who, period_id=p["id"], contract=p["contract"],terms=p["terms"],starts=p["starts"],ends=p["ends"],
                records=rows,hashes=[digest(e) for e in rows],calculation=invoice(rows[-1]["counter_seconds"]-rows[0]["counter_seconds"],p["terms"]))
    verify(data,trust)
    return data


def clear_to_bill(c,p):
    require(not query(c,"SELECT 1 FROM incident WHERE period=:p AND blocking LIMIT 1",p=p["id"]).scalar(),"BLOCKING_INCIDENT")


def close():
    with engine.begin() as c:
        p = period(c,True)
        if p["frozen"]:
            return p["frozen"]["calculation"]
        clear_to_bill(c,p)
        b=bundle(c,p)
        query(c,"UPDATE period SET frozen=CAST(:b AS jsonb),state='EVIDENCE_VERIFIED' WHERE id=:p",b=json.dumps(b),p=p["id"])
        return b["calculation"]


def reference_run():
    # Serialize scripted runs and operator commands using the same session lock at the HTTP boundary.
    g=gateway()
    require(g["counter"] <= 3652200,"REFERENCE_ALREADY_EXCEEDED")
    gateway("reconnect")
    snapshot()
    needed=3652200-g["counter"]
    require(g["clock"]+needed <= END,"INSUFFICIENT_PERIOD_REMAINING")
    for active, seconds in [(True,needed),(False,END-g["clock"]-needed)]:
        gateway("start" if active else "stop")
        while seconds:
            step=min(seconds,86400)
            gateway("advance",seconds=step)
            result=snapshot()
            require(result["outcome"] != "rejected",result["reason"])
            seconds-=step
    return close()
