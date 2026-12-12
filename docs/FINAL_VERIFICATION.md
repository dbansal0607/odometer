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
