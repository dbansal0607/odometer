# Odometer build status

**December 12, 2026 · Public showcase paid ($43.50 verified) and fresh staging demo ready**

The dated sections below preserve milestone results. The latest local rehearsal covers the operator console, signed evidence, PostgreSQL, billing calculation and independent verifier. See [engineering instructions](AGENTS.md) and [architecture decisions](docs/architecture.md).

## Workspace and repository

- The workspace initially contained no files, Git metadata, branches, history or reusable code. The supplied GitHub remote returned no refs. Initialized `main` and configured `origin` as `https://github.com/dbansal0607/odometer.git`.
- Read the supplied master build brief. The referenced research DOCX was absent from the workspace and supplied attachment. A targeted filename search of common local document locations also found no matching proposal. Comparison with the original research remains open.
- The Delhi listing mentions online development and a December 12 building session. Section 4.2 requires original work within the official period. The team's specific December 11 permission is unconfirmed. Section 4.5 requires an approved test environment and synthetic data. [Organizer terms](https://www.theproductfolks.com/make-it-count-terms-and-conditions) · [Delhi event listing](https://luma.com/o6pn8l13)

## Environment

| Tool | Observed |
| --- | --- |
| Python | 3.14.0 default, 3.10.9 also available |
| Node / npm / pnpm | 24.11.1 / 11.6.2 / 11.25.0 |
| Git | 2.49.0.windows.1, commit identity configured |
| Docker Engine / Compose | 28.5.1 / 2.40.2-desktop.1. Engine responded after startup. |
| Default Python packages | FastAPI 0.111.0, Pydantic 2.12.5, SQLAlchemy 2.0.51, Alembic 1.18.4, cryptography 46.0.5, Pytest 9.0.2. Psycopg absent. |
| Stripe tooling | Python SDK absent on both host interpreters. Stripe CLI absent from PATH. |

The DB service uses a named volume and exposes no port on the host. To start it, copy `.env.example` to `.env`, set a private local `POSTGRES_PASSWORD` and run `docker compose up -d --wait db`. Inspect health with `docker compose ps`. Stop with `docker compose down` to retain data. Application services and migrations belong to the next milestone.

## Stripe readiness

The process and Windows user/machine environment checks found no configured Stripe API key or webhook signing secret. No workspace environment file or standard local Stripe CLI configuration was present. No secret values were printed. Reviewed the official meter, summary, invoice, webhook and India international payments documentation. The design records the current guidance, retry limits and exact reconciliation interval.

The assigned sandbox's capabilities, native subscription schedule, invoice finalization control, hosted test-card payment and webhook delivery are **unverified**. After authorization, configure the approved test key and signing secret locally. Exercise customer create/retrieve, product, fixed and graduated prices, meter create/event/summary, draft/finalize and signed delivery on isolated sandbox objects. Keep native subscription customers separate from controlled-close customers.

## Verification

| Check | Result |
| --- | --- |
| Arithmetic sanity check | Passed five integer examples including 600, 601 and 870 minutes, signed-counter subtraction and two sub-minute advances. These checks exercised the specified formula only. |
| Compose configuration | Passed. One database service and one persistent volume. |
| PostgreSQL runtime | Fresh isolated Compose project reached healthy. A SQL query returned database `odometer` and PostgreSQL 16.16. Removed the disposable project and its empty volume. Compose pins the tested image digest. |
| Ignore rules | Checked local environment files, keys and dumps. The example environment is trackable. |
| Source checks | Five local documentation links resolved. Scanned six intended files for common credential patterns. |
| Product tests | No application code, application tests or sandbox payment exist at this checkpoint. |

## Remaining milestones

| Phase | Exit condition |
| --- | --- |
| 1 · Evidence and pricing | PostgreSQL migrations, independent simulator state, genuine signed ingestion, locking and replay tests, frozen contract math and first offline proof for USD 43.50. |
| 2 · Stripe | Qualify native billing or select controlled close. Demonstrate outbox recovery, aggregation, gated finalization and authenticated payment in the approved sandbox. |
| 3 · Product UI | Six working API-backed routes, accessible demo controls, explicit keyless/pending/error states, typecheck and production build. |
| 4 · Integration | Fresh Compose startup, tampered-proof rejection, concurrent close tests, secret scan, end-to-end buyer verification and real hosted test-card payment. |
| 5 · Submission | Setup guide, three-minute demo, one-page judge summary, troubleshooting and verified milestone report. |

## Phase 1 · Verified core

The team confirmed permission for advance development on December 11. The scheduled launch was canceled. A separate gateway container owns the signing key and SQLite controller state. PostgreSQL owns enrollment, immutable evidence, contracts, incidents and period state. The offline verifier uses a retained buyer checkpoint.

`docker compose run --rm migrate python -m pytest -q` passed 8 tests against PostgreSQL, including concurrent duplicate acceptance, replay, invalid signatures, missing boundaries, hash and price tampering and append-only enforcement. The signed opening and closing readings produced 870 whole minutes and 4350 cents in the independent verifier. One upstream Starlette test-client deprecation warning. Next milestone is sandbox billing with keyless operation.

**Verified Phase 0 milestone.** Local HEAD and GitHub `refs/heads/main` both returned `a6e3d4b5a3a05ad25114c2532733467b6eef5b58` after the initial push. The subsequent documentation-only commit records that comparison. [Published preparation milestone](https://github.com/dbansal0607/odometer/commit/a6e3d4b5a3a05ad25114c2532733467b6eef5b58)

## Phase 2 · Controlled-close integration

Phase 1 push verified at `e19c156444ffe27d74ebb194f8a311305c7561e1`. Implemented the controlled-close route with the official Stripe Python SDK 14.1.0 and its 2025-12-15.clover API version. The outbox retains identifiers, tracks attempts and bounds retries. The worker waits for meter aggregation, validates invoice lines and amounts, then allows explicit finalization. A matching signed webhook and retrieved card payment drive collection status.

The PostgreSQL suite passed 13 tests, including mocked Stripe reconciliation, webhook signatures, idempotency, stale sends and out-of-order events. This is SDK integration with mocked Stripe responses. Sandbox credentials, hosted payment and delivery from an actual Stripe event are externally unverified. Native subscription timing is unqualified. The selected route is manually composed invoicing after a genuine meter reconciliation.

## Phases 3 and 4 · Product and integration rehearsal

Verified the Phase 2 GitHub commit `ca7ce05e85ae37f2c6c7f89442c4accca2693311`. The production Next.js 16.5.1 build and TypeScript check passed. A fresh Compose project passed the Edge browser rehearsal across six routes and seven trust cases. The browser exercised start, stop, signed delivery, disconnected runtime recovery, missing-boundary rejection, the reference bill, file verification, tampering and mobile navigation. A separate verifier process reproduced 4350 cents. The physical counter and frozen invoice survived API and gateway restarts. The test project was removed after verification.

The API now uses a separate PostgreSQL login with limited grants. The gateway signing volume is mounted only by the gateway. The retained local app runs at http://127.0.0.1:3000. The organizer sandbox test key was detected in the ignored environment file. Actual customer-list and meter-list requests succeeded. The webhook signing secret is still empty. No actual payment result has been verified.

## December 12 · Actual sandbox setup and public preview

GitHub main verified at `268cf5b3e900a3fba73f90e925f070365c2682b9` for the browser-tested implementation. The approved Hackathon Test sandbox now has the CNC Care Pro product, the Dubai Precision Works customer, a sum meter and four fixed, recurring and graduated price configurations. Executing the catalog setup twice retrieved the same object IDs. The signed webhook endpoint is enabled and its secret is configured in the ignored environment. External probes returned 200 for the preview, 404 for the dashboard and 400 for an unsigned webhook POST.

This public surface is a preparation page. The registered webhook has not yet verified a hosted test-card payment. The organizer's preparation email covers setup and planning. The public Delhi agenda schedules its build session for 10:30 IST. The core and browser tests were rerun on the recovered implementation. The next checkpoint is the real 870-minute meter summary, draft reconciliation, hosted payment and public product release during the authorized window.

## December 12 · New sandbox and reconciled invoice

The organizer build session was confirmed open. The new test credential could list customers, products, prices, meters, subscriptions and invoices. The old customer and webhook both returned resource_missing. A new isolated Compose project has separate PostgreSQL and signer volumes, new local secrets and a new signed webhook destination. Fourteen backend tests passed, including an account-switch regression. Activated CNC Care Pro for the new period, rejected a forged reading, deduplicated a replay and independently recomputed 870 minutes and 4350 cents.

Stripe accepted the meter event and returned a real aggregate of 870. The application created, reconciled and finalized sandbox invoice `in_1Uli218ey68in3P0AXq4KOKF` for USD 43.50. The signed invoice.created and invoice.finalized deliveries reached the matching period. This is controlled-close billing. Payment is tracked separately from finalization.

## December 12 · Handover verification and competition release

- **Preserved paid showcase (`odo-showcase`)**: Confirmed sandbox invoice `in_1Uli218ey68in3P0AXq4KOKF` is genuinely `paid` (`total: 4350`, `amount_paid: 4350`, `currency: usd`, `livemode: False`), backed by `inpay_1Uli2F8ey68in3P0z6TTRaxg` (test Visa ending `4242`), Stripe Billing Meter aggregate `870`, and signed webhook `evt_1Uli8p8ey68in3P0woyxUkfE` (`invoice.paid`). Independent offline verification of `.secrets/c6d708b8-0c03-4f97-b8dd-4f7146194385/proof.json` against `anchor.json` recomputed `870` minutes and `4350` cents both via `apps/api/proof.py` and in the public Buyer View.
- **Fresh staging run (`odo-stage`)**: Isolated run (`80f76ed6-52a9-4089-8f0b-3506ea70ee7a`) remains in `OPEN` state at `3,600,000 s` with its own Stripe customer (`cus_VnIlV3qPIHOsFB`), product (`prod_VnIlwkrGm9EoDs`), sum meter (`mtr_test_61Vv67PyXBpSalBaC418ey68in3P0F3w`), webhook endpoint (`we_1Uli9p8ey68in3P0XKFM0RA7`), and saved opening checkpoint in `.secrets/80f76ed6-52a9-4089-8f0b-3506ea70ee7a/anchor.json`.
- **Fixes applied**: Rebuilt `odometer-api:local` and `odometer-web:local` to include `Service Plans` (`/plans`), signed opening/closing counter display, overview 4-step verification/billing strip, collection status indicators, and `/icon.svg`. Fixed unsafe `Origin` URL parsing in `apps/web/app/api/[...path]/route.ts`, removed `WWW-Authenticate: Basic` from JSON `401` responses (preventing headless browser `fetch()` stalls), and added an in-memory operator sign-in prompt when `401` is returned on the public origin.
- **Final verification**: `docker compose run --rm migrate python -m pytest -v` passed all `14` PostgreSQL/mocked-Stripe tests; Next.js `16.5.1` production build and TypeScript check passed; `python scripts/acceptance.py` passed end-to-end across all seven routes, service enrollment, trust cases, reference run, buyer proof verification, tampering rejection, mobile navigation, and restart persistence; public endpoints rejected anonymous operator POSTs (`401`/`403`) and unsigned webhooks (`400`) with zero secrets leaked.
