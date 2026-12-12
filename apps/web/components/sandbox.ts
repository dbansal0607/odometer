import type { Dashboard, RecordEntry } from "./Console";

export const SANDBOX_KEY = "odometer_judge_sandbox_v1";

function isoUtc(epoch: number): string {
  return new Date(epoch * 1000).toISOString().replace(/\.\d{3}Z$/, "Z");
}

function pseudoHex(seed: string, len: number): string {
  let h = 2166136261;
  let out = "";
  for (let n = 0; out.length < len; n++) {
    for (let i = 0; i < seed.length; i++) {
      h ^= seed.charCodeAt(i) + n;
      h = Math.imul(h, 16777619);
    }
    out += (h >>> 0).toString(16).padStart(8, "0");
  }
  return out.slice(0, len);
}

export function calcInvoice(seconds: number, terms: Dashboard["terms"]) {
  const safe = Math.max(0, Math.floor(seconds));
  const minutes = Math.floor(safe / 60);
  const residual_seconds = safe % 60;
  const overage_minutes = Math.max(0, minutes - terms.included_minutes);
  return {
    seconds: safe,
    minutes,
    residual_seconds,
    overage_minutes,
    total_cents: terms.base_cents + overage_minutes * terms.cents_per_minute,
  };
}

export function initSandbox(base: Dashboard): Dashboard {
  if (base.state === "OPEN" && base.clock < base.ends) {
    return structuredClone(base);
  }
  const opening = 3600000;
  const first: RecordEntry = {
    sequence: 1,
    observed_at: isoUtc(base.starts),
    counter_seconds: opening,
    previous_hash: "0".repeat(64),
    signature: "sandbox-ed25519-preview-" + pseudoHex("open:" + base.contract, 24),
  };
  return {
    ...structuredClone(base),
    enrolled: false,
    opening_counter: opening,
    state: "OPEN",
    calculation: calcInvoice(0, base.terms),
    clock: base.starts,
    physical: opening,
    verified: opening,
    running: false,
    connected: true,
    count: 1,
    recent: [first],
    incidents: [],
    stripe: {},
    webhook: [],
  };
}

function appendReading(d: Dashboard, clock: number, physical: number): Dashboard {
  const prev = d.recent[0];
  const seq = d.count + 1;
  const entry: RecordEntry = {
    sequence: seq,
    observed_at: isoUtc(clock),
    counter_seconds: physical,
    previous_hash: pseudoHex(`${prev?.sequence ?? 0}:${prev?.counter_seconds ?? 0}`, 64),
    signature: "sandbox-ed25519-preview-" + pseudoHex(`${seq}:${clock}:${physical}`, 24),
  };
  return {
    ...d,
    clock,
    physical,
    verified: physical,
    count: seq,
    recent: [entry, ...d.recent].slice(0, 8),
    calculation: calcInvoice(physical - d.opening_counter, d.terms),
  };
}

export function runSandboxAction(
  current: Dashboard,
  path: string,
  body: Record<string, unknown> = {},
): { next: Dashboard; result: string; details?: Record<string, unknown>; error?: string } {
  let d = structuredClone(current);
  if (path === "service/enroll") {
    d.enrolled = true;
    return { next: d, result: "CNC Care Pro active (sandbox)" };
  }
  if (path === "simulator/start" || path === "simulator/stop") {
    d.running = path === "simulator/start";
    return { next: d, result: d.running ? "Spindle running (sandbox)" : "Spindle stopped (sandbox)" };
  }
  if (path === "simulator/disconnect" || path === "simulator/reconnect") {
    d.connected = path === "simulator/reconnect";
    return { next: d, result: d.connected ? "Gateway reconnected (sandbox)" : "Gateway disconnected (sandbox)" };
  }
  if (path === "simulator/advance") {
    if (d.state !== "OPEN") return { next: d, result: "", error: "PERIOD_FROZEN" };
    const sec = Number(body.seconds || 0);
    if (d.clock + sec > d.ends) return { next: d, result: "", error: "Period boundary reached" };
    d.clock += sec;
    if (d.running) d.physical += sec;
    return { next: d, result: `Advanced ${sec.toLocaleString("en-US")} s (sandbox)` };
  }
  if (path === "simulator/snapshot") {
    if (!d.connected) return { next: d, result: "", error: "Gateway disconnected" };
    if (d.state !== "OPEN") return { next: d, result: "", error: "PERIOD_FROZEN" };
    if (d.recent[0]?.observed_at === isoUtc(d.clock)) {
      return { next: d, result: "IDENTICAL_REPLAY" };
    }
    d = appendReading(d, d.clock, d.physical);
    return { next: d, result: "VERIFIED" };
  }
  if (path === "billing/close-period") {
    if (d.state !== "OPEN") return { next: d, result: "EVIDENCE_VERIFIED" };
    if (d.recent[0]?.observed_at !== isoUtc(d.ends)) {
      return { next: d, result: "", error: "BOUNDARIES" };
    }
    d.state = "EVIDENCE_VERIFIED";
    return { next: d, result: "EVIDENCE_VERIFIED" };
  }
  if (path === "simulator/scenario") {
    const scenario = String(body.scenario || "");
    if (scenario === "reference") {
      if (d.state !== "OPEN") return { next: d, result: "EVIDENCE_VERIFIED" };
      const target = d.opening_counter + 52200;
      if (d.physical > target) return { next: d, result: "", error: "REFERENCE_ALREADY_EXCEEDED" };
      const needed = target - d.physical;
      if (d.clock + needed > d.ends) return { next: d, result: "", error: "INSUFFICIENT_PERIOD_REMAINING" };
      d.connected = true;
      d.running = false;
      d = appendReading(d, d.ends, target);
      d.state = "EVIDENCE_VERIFIED";
      return { next: d, result: "$43.50 verified (sandbox reference)" };
    }
    if (scenario === "recovery") {
      if (!d.connected || d.state !== "OPEN" || d.clock + 60 > d.ends) {
        return { next: d, result: "", error: "RECOVERY_REQUIRES_OPEN_CONNECTED_PERIOD" };
      }
      const before = { minutes: d.calculation.minutes, cents: d.calculation.total_cents };
      d = appendReading(d, d.clock + 60, d.physical + 60);
      const after = { minutes: d.calculation.minutes, cents: d.calculation.total_cents };
      return {
        next: d,
        result: "VERIFIED",
        details: { response: { outcome: "accepted", reason: "VERIFIED", sandbox: true }, before, after },
      };
    }
    const reasons: Record<string, string> = {
      forged: "SIGNATURE",
      replay: "IDENTICAL_REPLAY",
      conflict: "CONFLICTING_SEQUENCE",
      rollback: "ROLLBACK",
      impossible: "IMPOSSIBLE_RUNTIME",
      "invoice-mismatch": "AMOUNT_MISMATCH",
    };
    const reason = reasons[scenario];
    if (!reason) return { next: d, result: "", error: "UNKNOWN_SCENARIO" };
    if (reason !== "IDENTICAL_REPLAY") {
      d.incidents = [{ id: (d.incidents[0]?.id ?? 0) + 1, reason, blocking: false }, ...d.incidents].slice(0, 12);
    }
    const snap = { minutes: d.calculation.minutes, cents: d.calculation.total_cents };
    return {
      next: d,
      result: reason,
      details: { response: { outcome: reason === "IDENTICAL_REPLAY" ? "duplicate" : "rejected", reason, sandbox: true }, before: snap, after: snap },
    };
  }
  return { next: d, result: "", error: "OPERATOR_REQUIRED" };
}
