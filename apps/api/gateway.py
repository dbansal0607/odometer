"""Internal simulated gateway. Only this container mounts the key and counter volume."""
import base64
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from proof import ZERO, canonical, digest

START = 1793491200  # November 1, 2026 UTC
END = START + 30 * 86400
root = Path(os.getenv("GATEWAY_DIR", "/gateway"))
app = FastAPI(docs_url=None)
root.mkdir(parents=True, exist_ok=True)


@contextmanager
def state():
    db = sqlite3.connect(root / "controller.db", timeout=15)
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS controller (id INTEGER PRIMARY KEY, body TEXT)")
        row = db.execute("SELECT body FROM controller WHERE id=1").fetchone()
        current = json.loads(row[0]) if row else dict(clock=START,counter=3600000,running=False,connected=True,last=None,pending=None)
        if not (root / "signing.key").exists():
            if row:
                raise RuntimeError("Existing controller lost its signing key")
            with os.fdopen(os.open(root / "signing.key", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
                f.write(Ed25519PrivateKey.generate().private_bytes_raw())
        yield current
        db.execute("INSERT OR REPLACE INTO controller VALUES(1,?)", (json.dumps(current),))
        db.commit()
    finally:
        db.close()


def signer():
    return Ed25519PrivateKey.from_private_bytes((root / "signing.key").read_bytes())


class Command(BaseModel):
    seconds: int = Field(default=0, ge=0, le=2592000, strict=True)
    ack: str = ""


@app.get("/state")
def read():
    with state() as s:
        return {**s, "public_key": base64.b64encode(signer().public_key().public_bytes_raw()).decode()}


@app.post("/{action}")
def command(action: str, cmd: Command):
    with state() as s:
        last = s["last"]
        if action in ("start","stop"):
            s["running"] = action == "start"
        elif action in ("disconnect","reconnect"):
            s["connected"] = action == "reconnect"
        elif action == "advance":
            if s["clock"] + cmd.seconds > END:
                raise HTTPException(409, "Period boundary reached")
            s["clock"] += cmd.seconds
            if s["running"]:
                s["counter"] += cmd.seconds
        elif action == "ack":
            if s["pending"] and digest(s["pending"]) == cmd.ack:
                s["last"], s["pending"] = s["pending"], None
        elif action in ("snapshot","rollback","impossible","forged","conflict","replay"):
            if not s["connected"]:
                raise HTTPException(409,"Gateway disconnected")
            if action == "replay":
                if not last:
                    raise HTTPException(409,"Emit an opening reading first")
                return last
            if action == "snapshot" and s["pending"]:
                return s["pending"]
            observed = datetime.fromtimestamp(s["clock"],timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if action == "snapshot" and last and last["observed_at"] == observed:
                return last
            e = dict(v=1,machine_id="CNC-001",device_id="GW-001",sequence=last["sequence"]+1 if last else 1,
                     counter_seconds=s["counter"],observed_at=observed,nonce=uuid.uuid4().hex,
                     previous_hash=digest(last) if last else ZERO)
            if action in ("rollback","impossible"):
                if not last:
                    raise HTTPException(409,"Emit an opening reading first")
                from proof import timestamp
                t = max(s["clock"],timestamp(last["observed_at"])+1)
                e["observed_at"] = datetime.fromtimestamp(t,timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                e["counter_seconds"] = last["counter_seconds"]-1 if action=="rollback" else last["counter_seconds"] + t-timestamp(last["observed_at"])+1
            if action == "conflict" and last:
                e["sequence"] = last["sequence"]
            key = Ed25519PrivateKey.generate() if action=="forged" else signer()
            e["signature"] = base64.b64encode(key.sign(canonical(e))).decode()
            if action == "snapshot":
                s["pending"] = e
            return e
        else:
            raise HTTPException(404)
        return {"clock":s["clock"],"counter":s["counter"],"connected":s["connected"],"running":s["running"]}
