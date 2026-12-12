# Verification record

## December 12 integration checkpoint

Verified local implementation commit `268cf5b3e900a3fba73f90e925f070365c2682b9` on GitHub main. The final documentation commit can be resolved with `git rev-parse HEAD`. This report describes observed behavior at each checkpoint.

| Scope | Observed result |
| --- | --- |
| Unit and PostgreSQL integration | 13 tests passed on the recovered build. One upstream Starlette test-client deprecation warning. Coverage includes signatures, sequence conflicts, replay, rollback, impossible growth, concurrency, missing boundaries, price thresholds and tampering. |
| Frontend production | Next.js 16.5.1 production build and TypeScript checking passed. |
| Browser acceptance | Six production routes passed in Edge. Exercised spindle controls, connectivity, seven trust cases, period close, reference run, trusted-checkpoint verification, tampering and mobile navigation. |
| Independent verifier | A separate process recomputed 870 minutes and 4350 cents from exported proof and a previously retained checkpoint. |
| Persistence | API and gateway restarts preserved the 3,652,200-second physical counter and frozen 4350-cent invoice. |
| Real Stripe account setup | The approved test key listed customers and meters. Two setup runs returned identical customer, product and meter IDs. Retrieved all four real sandbox price configurations. Registered the webhook destination and stored its signing secret in the ignored local configuration. |
| Public preparation deployment | External HTTPS GET returned 200 with the Odometer test page. The preview host returned 404 for the dashboard and 400 for an unsigned webhook POST. |
| Mocked Stripe lifecycle | Tests verified delayed aggregation, gated drafting/finalization, amount and currency mismatch, duplicate webhook delivery, stale sends and paid-state ordering. |
| Still pending external verification | Real period meter aggregation, finalized invoice, hosted test-card payment and authenticated delivery for that payment. |
| Deferred | Native subscription/test-clock qualification, credit notes, fleet scale, protected hardware keys and production onboarding. |

The hardware, customer identities and virtual November clock are simulated. Product signatures and persistence are genuine. The free HTTPS preview depends on the local machine, Docker and tunnel staying online. It is a test-page deployment. Full public product acceptance requires testing the deployed buyer surface once the official build window is open. [Public preview](https://acquired-acknowledge-asia-returned.trycloudflare.com) · [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)

Render's free web filesystem is ephemeral, which would lose the gateway's local state without a storage change. Its free PostgreSQL data expires after 30 days. The Docker deployment keeps controller and billing volumes on the demo host. [Render free restrictions](https://render.com/docs/free)

## December 12 · Final release verification

| Scope | Observed result |
| --- | --- |
| Unit and PostgreSQL integration | `14 passed` (`docker compose run --rm migrate python -m pytest -v`), covering Ed25519 signatures, sequence/nonce/replay/rollback/impossible-runtime checks, concurrency, boundary gate, price thresholds, tampering, mocked Stripe lifecycle, expired outbox hold, and sandbox account-switch protection. |
| Frontend production | `Next.js 16.5.1` webpack production build and TypeScript check passed inside `apps/web/Dockerfile` (`odometer-web:local`). |
| Isolated browser acceptance | `python scripts/acceptance.py` passed in Edge across all 7 routes (`Overview`, `Machine Studio`, `Service Plans`, `Contract Studio`, `Trust Playground`, `Billing & Evidence`, `Buyer View`), service enrollment, spindle controls, 7 trust cases, boundary gate, 870-minute reference, offline proof verification, tamper rejection, mobile viewport, and container restart persistence. |
| Live Stripe sandbox payment (`odo-showcase`) | Preserved period `c6d708b8-0c03-4f97-b8dd-4f7146194385`: Stripe Billing Meter aggregate `870` minutes, controlled-close invoice `in_1Uli218ey68in3P0AXq4KOKF` for `4350` cents (`usd`, `paid`), card payment `inpay_1Uli2F8ey68in3P0z6TTRaxg` (test Visa ending `4242`), and authenticated `invoice.paid` webhook `evt_1Uli8p8ey68in3P0woyxUkfE`. |
| Fresh staging run (`odo-stage`) | Isolated period `80f76ed6-52a9-4089-8f0b-3506ea70ee7a` in `OPEN` state (`3,600,000 s`), provisioned with dedicated Stripe customer `cus_VnIlV3qPIHOsFB`, product `prod_VnIlwkrGm9EoDs`, sum meter `mtr_test_61Vv67PyXBpSalBaC418ey68in3P0F3w`, and webhook `we_1Uli9p8ey68in3P0XKFM0RA7`. |
| Security and secret hygiene | Unsigned webhook POSTs to both public `/api/webhooks/stripe` endpoints returned `400`; anonymous public POSTs to operator routes returned `401`/`403`; public Buyer View verification (`POST /api/billing/verify`) succeeded (`$43.50 verified`); no secrets tracked in Git or exposed in public HTML/API responses. |

- **Live-judging public URL (`odo-stage`)**: `https://arrange-orlando-zealand-scuba.trycloudflare.com` (local operator console: `http://127.0.0.1:13001`)
- **Completed paid showcase URL (`odo-showcase`)**: `https://walker-bald-jacksonville-simultaneously.trycloudflare.com` (local operator console: `http://127.0.0.1:13000`)
- **Operational note**: Cloudflare Quick Tunnels (`trycloudflare.com`) are free temporary tunnels tied to the running local Docker containers and may experience occasional edge reconnect latency; the local operator URLs on `127.0.0.1` remain immediate and unaffected.
