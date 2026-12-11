# Odometer build status

**December 11, 2026 · Phase 0 preparation**

Start here when resuming. The deliverables at this checkpoint are the [engineering instructions](AGENTS.md), [architecture decisions](docs/architecture.md) and a [PostgreSQL development service](docker-compose.yml). Product implementation awaits confirmation that the team's build window is open.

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
