import copy
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import DBAPIError

import gateway
import ledger
from migrations.versions import __path__ as migration_path
from proof import InvalidEvidence, digest, invoice, verify
import importlib

@pytest.fixture
def core(monkeypatch,tmp_path):
    schema="test_"+uuid.uuid4().hex
    master=ledger.engine
    with master.begin() as c:
        c.exec_driver_sql("CREATE SCHEMA "+schema)
    engine=create_engine(master.url,connect_args={"options":"-c search_path="+schema})
    monkeypatch.setattr(ledger,"engine",engine)
    with engine.begin() as c:
        migration=importlib.import_module("migrations.versions.001_core")
        from alembic.migration import MigrationContext
        from alembic.operations import Operations
        with Operations.context(MigrationContext.configure(c)):
            migration.upgrade()
    monkeypatch.setattr(gateway,"root",tmp_path)
    client=TestClient(gateway.app)
    def call(action=None,**kwargs):
        r=client.post("/"+action,json=kwargs) if action else client.get("/state")
        r.raise_for_status()
        return r.json()
    monkeypatch.setattr(ledger,"gateway",call)
    ledger.initialize()
    yield call
    engine.dispose()
    with master.begin() as c:
        c.exec_driver_sql("DROP SCHEMA "+schema+" CASCADE")


@pytest.mark.parametrize("seconds,expected",[(0,3000),(36000,3000),(36060,3005),(52200,4350),(36059,3000)])
def test_price(seconds,expected):
    assert invoice(seconds,ledger.TERMS)["total_cents"] == expected


def test_recovery_and_validation(core):
    core("start")
    core("disconnect")
    core("advance",seconds=35)
    assert core()["last"]["counter_seconds"]==3600000
    core("reconnect")
    ledger.snapshot()
    core("advance",seconds=35)
    e=core("snapshot")
    with ThreadPoolExecutor(2) as pool:
        assert sorted(r["outcome"] for r in pool.map(ledger.accept,[e,e]))==["accepted","duplicate"]
    core("ack",ack=digest(e))
    for mode,reason in [("forged","SIGNATURE"),("conflict","CONFLICTING_SEQUENCE"),("rollback","ROLLBACK"),("impossible","IMPOSSIBLE_RUNTIME"),("replay","IDENTICAL_REPLAY")]:
        assert ledger.snapshot(mode)["reason"]==reason
    for field,reason in [("device_id","UNKNOWN_DEVICE"),("machine_id","WRONG_MACHINE")]:
        assert ledger.accept({**e,field:"OTHER"})["reason"]==reason
    with ledger.engine.begin() as c:
        assert len(ledger.records(c))==3
        assert invoice(e["counter_seconds"]-3600000,ledger.TERMS)["residual_seconds"]==10


def test_boundary_and_append_only(core):
    with pytest.raises(InvalidEvidence,match="BOUNDARIES"):
        ledger.close()
    with pytest.raises(DBAPIError), ledger.engine.begin() as c:
        c.exec_driver_sql("DELETE FROM evidence")
    core("advance",seconds=90000)
    assert ledger.snapshot()["reason"]=="EXCESSIVE_GAP"
    with pytest.raises(InvalidEvidence,match="BLOCKING_INCIDENT"):
        ledger.close()


def test_reference(core):
    with ledger.engine.begin() as c:
        trust=ledger.anchor(ledger.period(c),ledger.identity(c),ledger.records(c))
    assert ledger.reference_run()["total_cents"]==4350
    with ThreadPoolExecutor(2) as pool:
        assert all(x["minutes"]==870 for x in pool.map(lambda _:ledger.close(),range(2)))
    with ledger.engine.begin() as c:
        p=ledger.period(c)
        data=p["frozen"]
        assert verify(data,trust)["minutes"]==870
        for target in ["hashes","records","terms","calculation","identity"]:
            b=copy.deepcopy(data)
            if target=="records": b[target][1]["counter_seconds"]+=60
            elif target=="hashes": b[target][1]="0"*64
            elif target=="terms": b[target]["base_cents"]=0
            elif target=="identity": b[target]["public_key"]="other"
            else: b[target]["total_cents"]=0
            with pytest.raises(InvalidEvidence): verify(b,trust)
        assert core()["counter"]==3652200
        assert core()["running"] is False
