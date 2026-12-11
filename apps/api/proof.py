"""Offline verifier. Requires Python and cryptography. No network or database."""
import argparse
import base64
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ZERO = "0" * 64
FIELDS = {"v", "machine_id", "device_id", "sequence", "counter_seconds", "observed_at",
          "nonce", "previous_hash", "signature"}


class InvalidEvidence(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise InvalidEvidence(reason)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def timestamp(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value), "TIMESTAMP")
    try:
        return int(datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())
    except ValueError as exc:
        raise InvalidEvidence("TIMESTAMP") from exc


def invoice(seconds, terms):
    require(type(seconds) is int and seconds >= 0, "NEGATIVE_USAGE")
    minutes, residual = divmod(seconds, 60)
    extra = max(0, minutes - terms["included_minutes"])
    return dict(seconds=seconds, minutes=minutes, residual_seconds=residual, overage_minutes=extra,
                total_cents=terms["base_cents"] + extra * terms["cents_per_minute"])


def authenticate(e, identity):
    require(isinstance(e, dict) and set(e) == FIELDS and type(e["v"]) is int and e["v"] == 1, "SCHEMA")
    require(e["device_id"] == identity["device_id"], "UNKNOWN_DEVICE")
    require(e["machine_id"] == identity["machine_id"], "WRONG_MACHINE")
    for key in ("sequence", "counter_seconds"):
        require(type(e[key]) is int and 0 <= e[key] < 2**63, "INTEGER")
    for key, length in (("nonce", 32), ("previous_hash", 64)):
        require(isinstance(e[key], str) and re.fullmatch("[0-9a-f]{%d}" % length, e[key]), "ENCODING")
    timestamp(e["observed_at"])
    try:
        sig = base64.b64decode(e["signature"], validate=True)
        require(base64.b64encode(sig).decode() == e["signature"], "ENCODING")
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(identity["public_key"], validate=True))
        pub.verify(sig, canonical({k: v for k, v in e.items() if k != "signature"}))
    except (TypeError, ValueError, InvalidSignature) as exc:
        raise InvalidEvidence("SIGNATURE") from exc


def continuity(e, prev, terms):
    require(e["previous_hash"] == (digest(prev) if prev else ZERO), "CHAIN")
    require(e["sequence"] == (prev["sequence"] + 1 if prev else 1), "SEQUENCE")
    if prev:
        elapsed = timestamp(e["observed_at"]) - timestamp(prev["observed_at"])
        growth = e["counter_seconds"] - prev["counter_seconds"]
        require(elapsed > 0, "CLOCK")
        require(growth >= 0, "ROLLBACK")
        require(growth <= elapsed, "IMPOSSIBLE_RUNTIME")
        require(elapsed <= terms["max_gap_seconds"], "EXCESSIVE_GAP")


def verify(bundle, anchor):
    records, terms = bundle["records"], bundle["terms"]
    require(bundle["identity"] == anchor["identity"], "ENROLLMENT")
    require(digest(terms) == anchor["contract"] == bundle["contract"], "CONTRACT")
    require(bundle["period_id"] == anchor["period_id"], "PERIOD")
    require([bundle["starts"], bundle["ends"]] == [anchor["starts"], anchor["ends"]], "BOUNDARIES")
    require(bool(records) and digest(records[0]) == anchor["opening_hash"], "CHECKPOINT")
    require(timestamp(records[0]["observed_at"]) == bundle["starts"]
            and timestamp(records[-1]["observed_at"]) == bundle["ends"], "BOUNDARIES")
    seen, prev = set(), None
    for entry in records:
        authenticate(entry, anchor["identity"])
        continuity(entry, prev, terms)
        require(entry["nonce"] not in seen, "NONCE")
        seen.add(entry["nonce"])
        prev = entry
    require(bundle["hashes"] == [digest(e) for e in records], "CHAIN")
    calc = invoice(prev["counter_seconds"] - records[0]["counter_seconds"], terms)
    require(calc == bundle["calculation"], "PRICE")
    return calc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--anchor", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(json.loads(args.bundle.read_bytes()), json.loads(args.anchor.read_bytes()))))
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        parser.exit(1, f"Proof rejected: {exc}\n")
