"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  ArrowDownToLine,
  ArrowRight,
  Box,
  CheckCircle2,
  ChevronRight,
  CircleGauge,
  CircuitBoard,
  ClipboardList,
  Clock3,
  ExternalLink,
  FileCheck2,
  FileText,
  Layers3,
  LayoutDashboard,
  Menu,
  Play,
  RefreshCw,
  ShieldCheck,
  Square,
  Unplug,
  Wallet,
  Waypoints,
  X,
} from "lucide-react";
import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import Machine from "./Machine";
import { initSandbox, runSandboxAction, SANDBOX_KEY } from "./sandbox";
const nav = [
  { id: "overview", name: "Overview", icon: LayoutDashboard },
  { id: "machine", name: "Machine Studio", icon: Box },
  { id: "plans", name: "Service Plans", icon: Wallet },
  { id: "contract", name: "Contract Studio", icon: ClipboardList },
  { id: "trust", name: "Trust Playground", icon: ShieldCheck },
  { id: "billing", name: "Billing & Evidence", icon: Layers3 },
  { id: "buyer", name: "Buyer View", icon: FileCheck2 },
];
const title: Record<string, string> = {
  overview: "Command centre",
  machine: "Machine studio",
  plans: "Service plans",
  contract: "Service contract",
  trust: "Trust playground",
  billing: "Billing & evidence",
  buyer: "Buyer invoice",
};
export type RecordEntry = {
  sequence: number;
  observed_at: string;
  counter_seconds: number;
  signature: string;
  previous_hash: string;
};
export type Dashboard = {
  enrolled: boolean;
  opening_counter: number;
  state: string;
  period_id: string;
  contract: string;
  terms: {
    base_cents: number;
    included_minutes: number;
    cents_per_minute: number;
    version: number;
    max_gap_seconds: number;
  };
  identity: { public_key_fingerprint: string };
  calculation: {
    minutes: number;
    total_cents: number;
    overage_minutes: number;
    residual_seconds: number;
  };
  starts: number;
  ends: number;
  clock: number;
  physical: number;
  verified: number;
  running: boolean;
  connected: boolean;
  count: number;
  recent: RecordEntry[];
  incidents: { id: number; reason: string; blocking: boolean }[];
  stripe_configured: boolean;
  stripe: {
    invoice?: string;
    aggregated_minutes?: number;
    actual_cents?: number;
    hosted_url?: string;
    reason?: string;
  };
  webhook: { id: string; kind: string; result: string }[];
};
const money = (n: number) =>
  new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(
    n / 100,
  );
const date = (t: number) =>
  new Date(t * 1000).toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
function Line({ name, value }: { name: string; value: React.ReactNode }) {
  return (
    <div className="detail">
      <span>{name}</span>
      <strong>{value}</strong>
    </div>
  );
}
function Badge({
  children,
  active = true,
}: {
  children: React.ReactNode;
  active?: boolean;
}) {
  return (
    <span className={"badge " + (active ? "" : "neutral")}>
      <i />
      {children}
    </span>
  );
}
function Stat({
  label,
  value,
  foot,
  icon: Icon,
}: {
  label: string;
  value: string;
  foot: string;
  icon: typeof Clock3;
}) {
  return (
    <div className="stat">
      <div>
        <span>{label}</span>
        <Icon size={16} />
      </div>
      <strong>{value}</strong>
      <small>{foot}</small>
    </div>
  );
}
async function fetchTimed(
  url: string,
  init: RequestInit = {},
  timeoutMs = 8000,
): Promise<Response> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: ctrl.signal });
  } finally {
    clearTimeout(timer);
  }
}
export default function Console({
  section,
  initial,
}: {
  section: string;
  initial?: Dashboard;
}) {
  const [d, setD] = useState<Dashboard | undefined>(initial),
    [err, setErr] = useState(""),
    [busy, setBusy] = useState(false),
    [result, setResult] = useState(""),
    [mobile, setMobile] = useState(false),
    [seconds, setSeconds] = useState(3600);
  const [anchor, setAnchor] = useState<File | null>(null),
    [proof, setProof] = useState<File | null>(null),
    [operatorAuth, setOperatorAuth] = useState(""),
    [authPrompt, setAuthPrompt] = useState(false),
    [operatorPass, setOperatorPass] = useState(""),
    [isLocal, setIsLocal] = useState(true),
    [sandbox, setSandbox] = useState<Dashboard | null>(null);
  const loadingRef = useRef(false);
  const hasDataRef = useRef(Boolean(initial));
  const failCountRef = useRef(0);
  useEffect(() => {
    hasDataRef.current = Boolean(d);
  }, [d]);
  useEffect(() => {
    const local = ["localhost", "127.0.0.1"].includes(window.location.hostname);
    setIsLocal(local);
    if (!local) {
      try {
        const saved = sessionStorage.getItem(SANDBOX_KEY);
        if (saved) setSandbox(JSON.parse(saved) as Dashboard);
      } catch {
        // Ignore storage parse errors
      }
    }
  }, []);
  function saveSandbox(next: Dashboard | null) {
    setSandbox(next);
    try {
      if (next) sessionStorage.setItem(SANDBOX_KEY, JSON.stringify(next));
      else sessionStorage.removeItem(SANDBOX_KEY);
    } catch {
      // Ignore storage quota errors
    }
  }
  const load = useCallback(async (withRetries = false) => {
    if (loadingRef.current) return;
    loadingRef.current = true;
    const attempts = withRetries ? 3 : 1;
    try {
      for (let i = 0; i < attempts; i++) {
        try {
          const r = await fetchTimed("/api/dashboard", { cache: "no-store" }, 8000);
          if (!r.ok)
            throw Error("The API returned HTTP " + r.status + ". Click Retry or check local Docker services.");
          setD(await r.json());
          setErr("");
          failCountRef.current = 0;
          return;
        } catch (e) {
          const isAbort = e instanceof Error && e.name === "AbortError";
          const msg = isAbort
            ? "Request timed out while loading machine state. Check connectivity and click Retry."
            : e instanceof Error
              ? e.message
              : String(e);
          if (i < attempts - 1) {
            await new Promise((res) => setTimeout(res, 800 * (i + 1)));
            continue;
          }
          failCountRef.current += 1;
          if (!hasDataRef.current || failCountRef.current >= 3) setErr(msg);
        }
      }
    } finally {
      loadingRef.current = false;
    }
  }, []);
  useEffect(() => {
    void load(!initial);
    const id = setInterval(() => void load(false), 5000);
    return () => clearInterval(id);
  }, [load, initial]);
  async function act(
    path: string,
    body: object = {},
    details = false,
    authOverride?: string,
  ) {
    const auth = authOverride ?? operatorAuth;
    const sandboxPath =
      path === "service/enroll" ||
      path.startsWith("simulator/") ||
      path === "billing/close-period";
    if (!isLocal && !auth && sandboxPath && d) {
      const seed = sandbox ?? initSandbox(d);
      const out = runSandboxAction(seed, path, body as Record<string, unknown>);
      saveSandbox(out.next);
      if (out.error) {
        setResult("Error: " + out.error);
      } else if (details && out.details) {
        setResult(JSON.stringify(out.details, null, 2));
      } else {
        setResult(out.result);
      }
      return;
    }
    setBusy(true);
    setResult("");
    try {
      const hdrs: Record<string, string> = {
        "Content-Type": "application/json",
      };
      if (auth) hdrs.Authorization = auth;
      const r = await fetchTimed(
        "/api/" + path,
        {
          method: "POST",
          headers: hdrs,
          body: JSON.stringify(body),
        },
        30000,
      );
      const data = await r.json();
      if (r.status === 401) {
        setAuthPrompt(true);
        throw Error(data.detail || "Operator sign-in required");
      }
      if (!r.ok) throw Error(data.detail || "Request failed");
      setAuthPrompt(false);
      if (details) {
        const afterRes = await fetchTimed("/api/dashboard", { cache: "no-store" }, 8000);
        const after: Dashboard = await afterRes.json();
        setResult(
          JSON.stringify(
            {
              response: data,
              before: {
                minutes: d?.calculation.minutes,
                cents: d?.calculation.total_cents,
              },
              after: {
                minutes: after.calculation.minutes,
                cents: after.calculation.total_cents,
              },
            },
            null,
            2,
          ),
        );
      } else
        setResult(
          data.reason ||
            data.state ||
            (typeof data.total_cents === "number"
              ? money(data.total_cents) + " verified"
              : "Saved"),
        );
    } catch (e) {
      setResult(
        e instanceof Error && e.name === "AbortError"
          ? "Request timed out. Check tunnel or network connectivity and try again."
          : String(e),
      );
    } finally {
      await load(false);
      setBusy(false);
    }
  }
  const btn = (
    label: string,
    fn: () => void,
    disabled = false,
    accent = false,
  ) => (
    <button
      className={accent ? "primary" : ""}
      disabled={busy || disabled}
      onClick={fn}
    >
      {label}
    </button>
  );
  const view = sandbox && section !== "buyer" ? sandbox : d;
  const month = view
    ? new Date(view.starts * 1000).toLocaleDateString("en-US", {
        month: "long",
        year: "numeric",
        timeZone: "UTC",
      })
    : "…";
  const art = view && (
    <section className="twin">
      <div className="panelhead">
        <div className="eyebrow">DIGITAL TWIN</div>
        <Badge active={view.running}>{view.running ? "Running" : "Standby"}</Badge>
      </div>
      <h2>
        CNC-001 <span>/ Vertical mill</span>
      </h2>
      <Machine running={view.running} />
      <div className="twinbar">
        <span>
          <CircuitBoard size={15} /> GW-001 ·{" "}
          {view.connected ? "Connected" : "Disconnected"}
        </span>
        {section !== "machine" && (
          <Link href="/machine">
            Open studio <ArrowRight size={14} />
          </Link>
        )}
      </div>
    </section>
  );
  const evidence = view && (
    <section className="panel">
      <div className="panelhead">
        <h2>Evidence stream</h2>
        <span className="mono">{view.count} accepted</span>
      </div>
      <table>
        <thead>
          <tr>
            <th>Sequence</th>
            <th>Observed · UTC</th>
            <th>Counter</th>
            <th>Integrity</th>
          </tr>
        </thead>
        <tbody>
          {view.recent.map((r) => (
            <tr key={r.sequence}>
              <td className="mono">#{String(r.sequence).padStart(4, "0")}</td>
              <td>{r.observed_at.replace("T", " ").slice(5, 16)}</td>
              <td>{r.counter_seconds.toLocaleString("en-US")} s</td>
              <td className="ok">Signed</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
  const billing = view && (
    <section className="panel">
      <div className="panelhead">
        <h2>Invoice calculation</h2>
        <Badge>{view.state.replaceAll("_", " ")}</Badge>
      </div>
      <Line name="Monthly service" value={money(view.terms.base_cents)} />
      <Line name="Signed opening counter" value={view.opening_counter.toLocaleString("en-US")+" s"}/>
      <Line name={view.state==="OPEN"?"Latest signed counter":"Signed closing counter"} value={view.verified.toLocaleString("en-US")+" s"}/>
      <Line name="Included usage" value={view.terms.included_minutes + " min"} />
      <Line
        name="Additional verified usage"
        value={
          view.calculation.overage_minutes +
          " min × " +
          money(view.terms.cents_per_minute)
        }
      />
      <Line name="Expected total" value={money(view.calculation.total_cents)} />
      <Line
        name="Stripe meter"
        value={
          view.stripe.aggregated_minutes === undefined
            ? "Awaiting reconciliation"
            : view.stripe.aggregated_minutes + " min"
        }
      />
      <Line
        name="Stripe invoice"
        value={view.stripe.invoice || "Awaiting draft"}
      />
      <Line
        name="Stripe total"
        value={
          view.stripe.actual_cents === undefined
            ? "—"
            : money(view.stripe.actual_cents)
        }
      />
      <Line
        name="Collection status"
        value={
          view.state === "PAID"
            ? "Paid · Verified by webhook"
            : view.state === "FINALIZED"
              ? "Awaiting buyer payment"
              : view.state === "DRAFT"
                ? "Draft reconciled · Ready to finalize"
                : view.state === "EVIDENCE_VERIFIED"
                  ? "Evidence frozen · Ready for Stripe"
                  : view.state.replaceAll("_", " ")
        }
      />
      {view.stripe.reason && <p role="alert">{view.stripe.reason}</p>}
      {view.stripe.hosted_url && (
        <a
          className="button primary"
          href={view.stripe.hosted_url}
          target="_blank"
          rel="noreferrer"
        >
          Open Stripe invoice <ExternalLink size={14} />
        </a>
      )}
    </section>
  );
  return (
    <div className="shell">
      <aside className={mobile ? "visible" : ""}>
        <div className="brand">
          <CircleGauge size={30} /> Odometer
          <button
            className="mobileonly"
            onClick={() => setMobile(false)}
            aria-label="Close menu"
          >
            <X />
          </button>
        </div>
        <div className="org">
          <div className="orgicon">
            <CircuitBoard size={20} />
          </div>
          <div>
            Precision CNC India<small>Manufacturer workspace</small>
          </div>
        </div>
        <div className="navlabel">WORKSPACE</div>
        <nav>
          {nav.map(({ id, name, icon: I }) => (
            <Link
              key={id}
              className={section === id ? "selected" : ""}
              aria-current={section === id ? "page" : undefined}
              href={id === "overview" ? "/" : "/" + id}
              prefetch={false}
              onClick={() => setMobile(false)}
            >
              <I size={17} />
              {name}
            </Link>
          ))}
        </nav>
        <div className="sidefoot">
          <span className="lightdot" /> Every hour accounted for.
          <small>Simulated machine · USD billing</small>
        </div>
      </aside>
      <main>
        <header>
          <button
            className="mobileonly"
            onClick={() => setMobile(true)}
            aria-label="Open menu"
          >
            <Menu />
          </button>
          <span>Workspace</span>
          <ChevronRight size={14} />
          <b>{nav.find((n) => n.id === section)?.name}</b>
          <div className="headright">
            <span className="lightdot" /> Demo workspace
          </div>
        </header>
        <article>
          <div className="eyebrow">
            PRECISION CNC INDIA <span>/</span> OPERATIONS
          </div>
          <div className="headline">
            <h1>{title[section]}</h1>
            <span className="period">
              <Clock3 size={14} />
              {month}
            </span>
          </div>
          <p className="intro">
            {
              {
                overview:
                  "An invoice you can verify at the machine. Signed spindle time determines the CNC Care Pro service bill for Dubai Precision Works.",
                machine:
                  "Operate the simulated spindle and publish authenticated counter readings.",
                plans: "Monitoring and maintenance from Precision CNC India, billed against signed machine hours.",
                contract:
                  "Illustrative monthly service terms for Dubai Precision Works.",
                trust:
                  "Exercise the validation rules and inspect their effect on the invoice.",
                billing:
                  "Close the period, reconcile Stripe usage and inspect the invoice proof.",
                buyer:
                  "Dubai Precision Works · Monitoring and maintenance statement.",
              }[section]
            }
          </p>
          {err && (
            <div role="alert" className="notice">
              {err} {btn("Retry", () => void load(true))}
            </div>
          )}
          {!view && !err && <p aria-live="polite">Loading machine state…</p>}
          {view && sandbox && section !== "buyer" && (
            <div className="sandboxbar">
              <span>
                <b>Interactive judge sandbox</b> — Isolated in this browser
                session; the verified Stripe ledger remains untouched.
              </span>
              <div className="actions">
                <button
                  onClick={() => d && saveSandbox(initSandbox(d))}
                >
                  Reset sandbox
                </button>
                <button
                  onClick={() => {
                    saveSandbox(null);
                    setResult("");
                  }}
                >
                  Exit sandbox
                </button>
              </div>
            </div>
          )}
          {view && (
            <>
              {section === "plans" && (
                <div className="grid">
                  <section className="panel">
                    <div className="panelhead">
                      <h2>CNC Care Pro</h2>
                      <Badge active={view.enrolled}>
                        {view.enrolled ? "Active service" : "Available"}
                      </Badge>
                    </div>
                    <p>
                      Remote spindle monitoring and maintenance from Precision
                      CNC India for Dubai Precision Works. Verify each invoice
                      against readings signed by your machine.
                    </p>
                    <Line
                      name="Monthly service"
                      value={money(view.terms.base_cents)}
                    />
                    <Line
                      name="Included operating minutes"
                      value={view.terms.included_minutes}
                    />
                    <Line
                      name="Each additional minute"
                      value={money(view.terms.cents_per_minute)}
                    />
                    <div className="actions">
                      {view.enrolled ? (
                        <Link className="button primary" href="/machine">
                          Open Machine Studio
                        </Link>
                      ) : (
                        btn(
                          "Activate CNC Care Pro",
                          () =>
                            act("service/enroll", {
                              contract_fingerprint: view.contract,
                            }),
                          false,
                          true,
                        )
                      )}
                      <Link className="button" href="/contract">
                        View contract
                      </Link>
                    </div>
                  </section>
                  <section className="twin">
                    <div className="panelhead">
                      <div className="eyebrow">COVERED EQUIPMENT</div>
                      <Badge active={view.running}>
                        {view.running ? "Running" : "Standby"}
                      </Badge>
                    </div>
                    <h2>
                      CNC-001 <span>/ Vertical mill</span>
                    </h2>
                    <Machine running={view.running} />
                    <div className="twinbar">
                      <span>
                        <CircuitBoard size={15} /> GW-001 ·{" "}
                        {view.connected ? "Connected" : "Disconnected"}
                      </span>
                      <Link href="/contract">
                        Contract terms <ArrowRight size={14} />
                      </Link>
                    </div>
                  </section>
                </div>
              )}
              {section === "overview" && (
                <>
                  <div className="flow">
                    <div>
                      <span>1 · Machine</span>
                      <strong>Ed25519 signed counter</strong>
                    </div>
                    <ArrowRight size={14} />
                    <div>
                      <span>2 · Evidence ledger</span>
                      <strong>SHA-256 chain &amp; replay lock</strong>
                    </div>
                    <ArrowRight size={14} />
                    <div>
                      <span>3 · Stripe Billing</span>
                      <strong>Sum meter reconciliation</strong>
                    </div>
                    <ArrowRight size={14} />
                    <div>
                      <span>4 · Buyer invoice</span>
                      <strong>Offline proof + hosted pay</strong>
                    </div>
                  </div>
                  <div className="stats">
                    <Stat
                      label="Verified usage"
                      value={view.calculation.minutes + " min"}
                      foot="Active spindle time"
                      icon={Clock3}
                    />
                    <Stat
                      label={
                        view.state === "OPEN"
                          ? "Projected invoice"
                          : "Verified invoice"
                      }
                      value={money(view.calculation.total_cents)}
                      foot="USD · current period"
                      icon={Wallet}
                    />
                    <Stat
                      label="Signed readings"
                      value={String(view.count)}
                      foot="Accepted by the evidence ledger"
                      icon={ShieldCheck}
                    />
                  </div>
                  <div className="grid">
                    {art}
                    <section className="panel">
                      <div className="panelhead">
                        <h2>Billing overview</h2>
                        <Wallet size={19} />
                      </div>
                      <Line name="Customer" value="Dubai Precision Works" />
                      <Line
                        name="Service plan"
                        value={
                          "CNC Care Pro · " +
                          (view.enrolled ? "Active" : "Available")
                        }
                      />
                      <Line name="Billing period" value={month} />
                      <Line
                        name="Service allowance"
                        value={
                          view.terms.included_minutes +
                          " min (" +
                          money(view.terms.base_cents) +
                          " + " +
                          money(view.terms.cents_per_minute) +
                          "/min)"
                        }
                      />
                      <Line
                        name="Period status"
                        value={view.state.replaceAll("_", " ")}
                      />
                      <Line
                        name="Stripe"
                        value={
                          view.stripe.invoice
                            ? view.state.replaceAll("_", " ") +
                              " · " +
                              view.stripe.invoice
                            : view.stripe_configured
                              ? "Sandbox configured"
                              : "Setup required"
                        }
                      />
                      <div className="actions">
                        <Link className="textlink" href="/billing">
                          View billing &amp; evidence <ArrowRight size={15} />
                        </Link>
                        {!view.enrolled && (
                          <Link className="textlink" href="/plans">
                            Activate CNC Care Pro <ArrowRight size={15} />
                          </Link>
                        )}
                      </div>
                    </section>
                  </div>
                  {evidence}
                  <div className="bottomline">
                    <Activity size={15} />
                    {view.incidents.length} recent security events{" "}
                    <Link href="/trust">Inspect playground →</Link>
                  </div>
                </>
              )}
              {section === "machine" && (
                <>
                  <div className="grid">
                    {art}
                    <section className="panel">
                      <h2>Controller</h2>
                      <Line name="Virtual date" value={date(view.clock)} />
                      <Line
                        name="Lifetime counter"
                        value={view.physical.toLocaleString("en-US") + " s"}
                      />
                      <Line
                        name="Unobserved runtime"
                        value={view.physical - view.verified + " s"}
                      />
                      <div className="actions">
                        {btn(
                          view.running ? "Stop spindle" : "Start spindle",
                          () =>
                            act(
                              "simulator/" + (view.running ? "stop" : "start"),
                            ),
                          false,
                          true,
                        )}
                        {btn(
                          view.connected ? "Disconnect" : "Reconnect",
                          () =>
                            act(
                              "simulator/" +
                                (view.connected ? "disconnect" : "reconnect"),
                            ),
                        )}
                      </div>
                      <label>
                        Advance virtual time
                        <select
                          value={seconds}
                          onChange={(e) => setSeconds(+e.target.value)}
                        >
                          {[35, 60, 600, 3600, 52200, 86400].map((s) => (
                            <option key={s} value={s}>
                              {s.toLocaleString("en-US")} seconds
                            </option>
                          ))}
                        </select>
                      </label>
                      <div className="actions">
                        {btn("Advance time", () =>
                          act("simulator/advance", { seconds }),
                        )}
                        {btn(
                          "Emit signed reading",
                          () => act("simulator/snapshot"),
                          !view.connected,
                        )}
                      </div>
                    </section>
                  </div>
                  <section className="panel">
                    <h2>Recent cumulative runtime</h2>
                    <div style={{ height: 160 }}>
                      <ResponsiveContainer width="100%" height="100%">
                        <AreaChart data={[...view.recent].reverse()}>
                          <XAxis dataKey="sequence" />
                          <YAxis domain={["dataMin", "dataMax"]} width={75} />
                          <Tooltip />
                          <Area
                            dataKey="counter_seconds"
                            name="Lifetime seconds"
                            stroke="#138470"
                            fill="#d8eae2"
                            isAnimationActive={false}
                          />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                    <Line
                      name="Last accepted signature"
                      value={<code>{view.recent[0]?.signature}</code>}
                    />
                  </section>
                  {evidence}
                </>
              )}
              {section === "contract" && (
                <div className="grid">
                  <section className="panel">
                    <div className="panelhead">
                      <h2>Monitoring & maintenance</h2>
                      <Badge>Version {view.terms.version}</Badge>
                    </div>
                    <Line name="Manufacturer" value="Precision CNC India" />
                    <Line name="Customer" value="Dubai Precision Works" />
                    <Line
                      name="Monthly service fee"
                      value={money(view.terms.base_cents)}
                    />
                    <Line
                      name="Included minutes"
                      value={view.terms.included_minutes}
                    />
                    <Line
                      name="Additional minute"
                      value={money(view.terms.cents_per_minute)}
                    />
                    <Line
                      name="Current projection"
                      value={money(view.calculation.total_cents)}
                    />
                  </section>
                  <section className="panel">
                    <h2>Evidence policy</h2>
                    <p>
                      Both month boundaries require a signed counter. Within the
                      period, a verified reading can recover up to{" "}
                      {view.terms.max_gap_seconds / 3600} hours across a gap.
                    </p>
                    <p>
                      Whole minutes are priced once at close. Remaining seconds
                      are recorded and waived.
                    </p>
                    <h3>Contract fingerprint</h3>
                    <code>{view.contract}</code>
                    <h3>Device key fingerprint</h3>
                    <code>{view.identity.public_key_fingerprint}</code>
                  </section>
                </div>
              )}
              {section === "trust" && (
                <>
                  <section className="panel">
                    <h2>Validation scenarios</h2>
                    {[
                      ["forged", "Unregistered signing key"],
                      ["replay", "Identical signed replay"],
                      ["conflict", "Conflicting sequence"],
                      ["rollback", "Counter rollback"],
                      ["impossible", "Impossible runtime"],
                      ["invoice-mismatch", "Invoice amount mismatch"],
                      ["recovery", "Disconnect and recover one active minute"],
                    ].map(([key, label]) => (
                      <div className="detail" key={key}>
                        <span>{label}</span>
                        {btn(
                          "Run check",
                          () =>
                            act("simulator/scenario", { scenario: key }, true),
                          !view.connected && key !== "invoice-mismatch",
                        )}
                      </div>
                    ))}
                    <div className="detail">
                      <span>Gateway disconnection and recovery</span>
                      <Link href="/machine">Machine controls →</Link>
                    </div>
                  </section>
                  <section className="panel">
                    <h2>Security events</h2>
                    {!view.incidents.length ? (
                      <p>No rejected readings recorded.</p>
                    ) : (
                      view.incidents.map((i) => (
                        <Line
                          key={i.id}
                          name={"#" + i.id + " · " + i.reason}
                          value={i.blocking ? "Blocking" : "Logged"}
                        />
                      ))
                    )}
                  </section>
                </>
              )}
              {["billing", "buyer"].includes(section) && (
                <>
                  <div className="grid">
                    {billing}
                    <section className="panel">
                      <h2>Independent verification</h2>
                      <p>
                        Retain the opening checkpoint through a trusted channel.
                        Verify the closed period against that saved file.
                      </p>
                      <div className="actions">
                        {sandbox && section === "billing" ? (
                          <Link className="button" href="/buyer">
                            Open Buyer View for live proof verification
                          </Link>
                        ) : (
                          <>
                            <a
                              download="anchor.json"
                              className="button"
                              href="/api/billing/current/anchor"
                            >
                              <ArrowDownToLine size={15} /> Save checkpoint
                            </a>
                            {view.state !== "OPEN" && (
                              <a
                                download="proof.json"
                                className="button"
                                href="/api/billing/current/proof"
                              >
                                <ArrowDownToLine size={15} /> Download proof
                              </a>
                            )}
                          </>
                        )}
                      </div>
                      <label>
                        Trusted checkpoint
                        <input
                          type="file"
                          accept=".json"
                          onChange={(e) =>
                            setAnchor(e.target.files?.[0] || null)
                          }
                        />
                      </label>
                      <label>
                        Invoice proof
                        <input
                          type="file"
                          accept=".json"
                          onChange={(e) =>
                            setProof(e.target.files?.[0] || null)
                          }
                        />
                      </label>
                      {btn(
                        "Verify files",
                        async () => {
                          try {
                            if (anchor && proof)
                              await act("billing/verify", {
                                anchor: JSON.parse(await anchor.text()),
                                bundle: JSON.parse(await proof.text()),
                              });
                          } catch {
                            setResult("Invalid JSON file");
                          }
                        },
                        !anchor || !proof,
                      )}
                    </section>
                  </div>
                  {section === "billing" && (
                    <section className="panel">
                      <h2>Period controls</h2>
                      <p>
                        {view.stripe_configured
                          ? "Controlled close uses real Stripe sandbox objects. Stripe reconciliation and finalization require operator sign-in on public deployments."
                          : "Stripe requires a sandbox key. Local proof and pricing are available."}
                      </p>
                      <div className="actions">
                        {btn(
                          "Run 870-minute reference",
                          () =>
                            act("simulator/scenario", {
                              scenario: "reference",
                            }),
                          view.state !== "OPEN",
                          true,
                        )}
                        {btn(
                          "Close period",
                          () => act("billing/close-period"),
                          view.state !== "OPEN",
                        )}
                        {btn(
                          "Reconcile Stripe",
                          () => act("billing/reconcile"),
                          !view.stripe_configured ||
                            !["EVIDENCE_VERIFIED", "SYNC_PENDING"].includes(
                              view.state,
                            ) ||
                            Boolean(sandbox),
                        )}
                        {btn(
                          "Finalize invoice",
                          () => act("billing/finalize"),
                          view.state !== "DRAFT" || Boolean(sandbox),
                        )}
                      </div>
                    </section>
                  )}
                  <section className="panel">
                    <h2>Payment activity</h2>
                    {view.webhook.length ? (
                      view.webhook.map((e) => (
                        <Line key={e.id} name={e.kind} value={e.result} />
                      ))
                    ) : (
                      <p>No authenticated invoice events received.</p>
                    )}
                  </section>
                </>
              )}
            </>
          )}
          {(result || busy) && (
            <div className="notice" role="status">
              {busy ? (
                "Processing…"
              ) : (
                <>
                  <div className="panelhead">
                    <b>Action result</b>
                    <button
                      onClick={() => setResult("")}
                      aria-label="Dismiss result"
                    >
                      <X size={14} />
                    </button>
                  </div>
                  <pre>{result}</pre>
                  {authPrompt && (
                    <form
                      className="authbox"
                      onSubmit={(e) => {
                        e.preventDefault();
                        if (!operatorPass) return;
                        setOperatorAuth(
                          "Basic " + btoa("operator:" + operatorPass),
                        );
                        setOperatorPass("");
                        setAuthPrompt(false);
                        setResult(
                          "Operator credentials saved for this browser session. Retry the action, or open Buyer View for public proof verification.",
                        );
                      }}
                    >
                      <label>
                        Public operator password (username: operator)
                        <input
                          type="password"
                          value={operatorPass}
                          onChange={(e) => setOperatorPass(e.target.value)}
                          placeholder="Enter showcase operator password"
                        />
                      </label>
                      <div className="actions">
                        <button type="submit" className="primary">
                          Unlock operator controls
                        </button>
                        <Link className="button" href="/buyer">
                          Open read-only Buyer View
                        </Link>
                      </div>
                    </form>
                  )}
                </>
              )}
            </div>
          )}
        </article>
      </main>
    </div>
  );
}
