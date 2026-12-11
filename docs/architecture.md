# Odometer architecture

**Decision record · December 11, 2026 · proposed implementation**

Precision CNC India sells a monthly service to Dubai Precision Works. The buyer should be able to answer two questions independently: how many minutes did the evidence establish, and does the invoice charge the agreed price?

## One billing period

| Illustrative contract v1 | Reference run |
| --- | ---: |
| Machine / gateway | CNC-001 / GW-001 |
| Signed opening lifetime counter | 3,600,000 seconds |
| Signed closing lifetime counter | 3,652,200 seconds |
| Verified period usage | 52,200 seconds = 870 minutes |
| Base charge, including 600 minutes | USD 30.00 |
| Overage | 270 minutes × 5 cents = USD 13.50 |
| Expected total | **USD 43.50** |

Define one UTC calendar month by its start and next month's start. Obtain signed cumulative readings at both instants. The closing instant also supplies the next period's opening counter. Store the exact counter delta in seconds. During a month, display the difference from the opening counter divided into whole minutes and remaining seconds. At close, waive the final 0–59 seconds for that month and record them in the proof. Each new period starts at its exact opening counter. This rounding rule is part of the contract fingerprint.

Compute cents as `3000 + max(0, whole_minutes - 600) * 5`. Acceptance cases for 0, 600, 601 and 870 verified minutes are 3000, 3000, 3005 and 4350 cents. With a valid opening, two consecutive 35-second advances give 1 minute and 10 residual seconds. An absent closing observation holds the invoice regardless of estimated usage.

## Components and storage

| Component | Responsibility |
| --- | --- |
| Next.js App Router | Overview, machine and contract studios, trust demonstrations, billing and read-only buyer view. Read estimates and reconciliation state from the API. |
| Simulator / gateway | Persist virtual clock, running state and hardware counter independently. Disconnecting stops deliveries. Running advances the counter even when disconnected. Keep the private key in a simulator-only volume. |
| FastAPI / PostgreSQL | Store organizations, machines, public-key enrollments, immutable contract versions, accepted evidence, rejected-input audit, billing periods, outbox, Stripe mappings and webhook inbox. |
| Outbox worker | Lease committed operations, submit verified usage and reconcile asynchronous Stripe responses. Renew or recover leases after crashes. Reuse the API image and database. |
| Offline proof verifier | Accept a bundle and buyer-held trust material. Recompute signatures, ordered hashes, period bounds, counter delta, rounding and total. Report the exact failing check. |

Compose should run PostgreSQL on an internal network with a named volume, a migration job, the API, worker, simulator and web frontend. Wait for database health and successful migrations before starting application services. Publish only loopback ports for the local demo. Database migration ownership and runtime access use separate roles. Disable demo mutations outside local demo mode. Reserve a separate read-only buyer surface and expose only the webhook path where forwarding is required.

Use a Python 3.12 container, PostgreSQL 16 and Node 24 as initial compatibility targets. Resolve and lock Python dependencies in the container for both API and tests. Commit an npm lockfile and use `npm ci` for the web build. Pin tested image versions and Stripe SDK/API versions at the first working build. Reuse host tools without changing the user's global Python installation.

## Evidence and independent verification

1. Enroll the device under the customer and machine. Give the buyer a trusted enrollment record covering the gateway public-key fingerprint, machine, contract fingerprint and opening checkpoint. A fingerprint from the downloaded bundle alone proves no identity.
2. Define v1 signed bytes as UTF-8 canonical JSON with sorted ASCII field names, no whitespace and a fixed schema. Use restricted ASCII identifiers, integer seconds, whole-second UTC timestamps ending in Z and a protocol version. Reject duplicate or unknown fields and alternate encodings. Sign the identity, sequence, counter, observed time, nonce and previous evidence hash. Hash the canonical envelope including the signature with SHA-256. Publish golden byte vectors for independent implementations.
3. Lock the device head and period in a fixed order. Check enrollment, signature, replay/conflict, nonce, hash link, increasing observation time and plausible counter growth. Insert accepted evidence and advance the head in one transaction. Enforce per-device sequence and nonce uniqueness. Preserve the rejected-input audit separately. Use append-only privileges and triggers on evidence and published contracts.
4. Allow recovery across a disconnect from a signed cumulative delta within one contract and period. Proposed demo policy permits a gap of at most 24 virtual hours. Seed daily signed idle heartbeats for the rest of the virtual month. Hold gaps above the threshold or across an unobserved boundary. Mark late evidence for explicit review after a period freezes.
5. Export the signed opening, closing and intervening envelopes, previous and current hashes, key identity, canonical contract and fingerprint, period and route identifiers, integer calculation, Stripe invoice reference and latest reconciliation observation. Verify all against the buyer's retained enrollment and period identity. Record a hash of the frozen evidence and pricing manifest on the Stripe invoice. Keep later payment observations outside that immutable manifest to avoid a circular digest.

The signature establishes which enrolled key produced the reading. A compromised controller can still report false physical usage. A privileged database operator can rewrite local history. A buyer-held checkpoint helps detect later changes. Offline proof verifies the evidence and calculation. Current payment status requires authenticated Stripe data.

## Stripe route and clocks

Prefer a sandbox subscription with a fixed USD 30 monthly price and a separate graduated metered price charging zero for the first 600 minutes and five cents per minute thereafter. Verify first-invoice timing, invoice-period alignment of fixed and arrears items, zero usage, overage and control over automatic finalization. Adopt this route only if the sandbox demonstrates all of them. The official guide now recommends Metronome for new integrations. The locked hackathon brief specifically selects Billing Meters when the assigned account supports them. [Stripe guidance](https://docs.stripe.com/billing/subscriptions/usage-based/recording-usage)

For controlled close, reserve an isolated sandbox customer per demo run and use a sum meter without a subscription for that customer. Freeze one local virtual month and persist a unique real, minute-aligned reconciliation interval. For an accelerated rehearsal, choose the last completed UTC minute at close, put the frozen minute delta at the last second of that window, and show both clocks in the proof. Store this mapping before the first send and reuse it on retries. For native subscriptions, qualify a mapping inside the actual Stripe service period separately. The accelerated month alone cannot advance Stripe's billing clock. [Meter events](https://docs.stripe.com/api/billing/meter-event/create) · [Meter summaries](https://docs.stripe.com/api/billing/meter-event-summary/list)

Send whole verified minutes, including the allowance, with a deterministic event ID and HTTP idempotency key. Acknowledgement starts reconciliation. Query the correct customer, meter and inclusive-start/exclusive-end interval, reading all pages. Independently establish complete evidence for a zero-usage month. A missing summary for a positive submission stays pending. Bound retries with backoff and move unresolved ambiguous sends to review before 24 hours from the first attempt. Stripe documents at least 24 hours of event-identifier uniqueness and accepts timestamps within the previous 35 calendar days or up to five minutes ahead. Odometer's proposed mapping only uses past timestamps. [Recording usage](https://docs.stripe.com/billing/subscriptions/usage-based/recording-usage) · [Event limits](https://docs.stripe.com/api/billing/meter-event/create) · [API idempotency](https://docs.stripe.com/api/idempotent_requests)

After summary equality, create an application-owned draft with automatic advancement disabled, exclude pending items and explicitly attach the base fee and applicable overage. Label this path **controlled close**. Serialize close/finalize by period, enforce one invoice mapping and persist a stable key per external operation. Check test mode, ownership, customer, contract, period, price configuration, all lines, currency, credits, discounts, taxes, total, amount due, complete boundaries and open challenges. Re-fetch immediately before explicit finalization. Store the returned hosted URL only after the gate succeeds. A privileged Stripe user can still edit a draft between validation and finalization. Re-check the resulting invoice and hold any discrepancy. [Draft invoice](https://docs.stripe.com/api/invoices/create) · [Finalization](https://docs.stripe.com/api/invoices/finalize)

Accept signed raw-body webhooks for invoice creation, finalization, payment and payment failure. Persist event ID and recoverable processing state, then retrieve and match the current Stripe invoice. A dashboard out-of-band settlement can emit `invoice.paid`. For the test-card demo, verify the invoice payment allocation and succeeded sandbox card payment before recording collection. A late failure cannot regress a verified payment. The buyer completes the hosted payment. Keyless mode ends at the local proof and displays the missing configuration. [Webhooks](https://docs.stripe.com/webhooks) · [Invoice events](https://docs.stripe.com/api/invoices) · [Invoice Payments](https://docs.stripe.com/api/invoice-payment)

The fictional service export uses a synthetic Dubai billing address and service description. Confirm the assigned India sandbox's USD and international card settings. Live export onboarding and acquiring are outside this demo. [Stripe India international payments](https://docs.stripe.com/india-accept-international-payments)

## Release gates

| State transition | Required evidence |
| --- | --- |
| OPEN → CLOSING → EVIDENCE_VERIFIED | Lock period, freeze exact boundaries, verify full chain and immutable contract. |
| EVIDENCE_VERIFIED → SYNC_PENDING → RECONCILED | Persist outbox and clock mapping. Match actual meter aggregate. |
| RECONCILED → DRAFT → FINALIZED | Find or create the unique draft. Revalidate all financial checks before release. |
| FINALIZED → PAID | Matching signed event plus current invoice and payment verification. |
| HELD / PAYMENT_FAILED | Surface reason and last observation. Preserve evidence and require a documented resolution. |

Test period rounding, contract immutability, rejected inputs, concurrent acceptance/close and crash recovery on PostgreSQL. Rehearse Stripe separately with an approved sandbox customer, product, prices, meter, event, summary, draft and signed webhook. Run a fresh Compose start, production UI build, read-only buyer verification and one real hosted test-card payment before declaring the demo ready.
