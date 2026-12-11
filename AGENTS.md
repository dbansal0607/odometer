# Odometer engineering guide

Read [build status](BUILD_STATUS.md) first for the authorized milestone, then the [architecture](docs/architecture.md) for the billing and evidence decisions. The status file records what has actually run.

## Product and scope

Precision CNC India provides monitoring and maintenance to Dubai Precision Works. Both organizations are fictional. The manufacturer collects its own service fees. The MVP covers one CNC machine, one gateway, one USD monthly service contract and one Stripe test environment approved for the event. Keep financing, escrow, payouts and live payments outside the product.

Keep product implementation within the organizer-confirmed build window. The December 11 checkpoint covers preparation. Update the status file when the team confirms its window.

## Engineering invariants

- Keep the simulator's clock, cumulative counter and private signing key independent of the accepted telemetry ledger. The browser can issue authorized demo commands and read state. Sign only in the gateway.
- Use Ed25519 over versioned canonical payloads. Validate device enrollment, ownership, sequence, nonce, previous hash, elapsed time and counter continuity under a database lock. Identical retries return the original result. Store rejected inputs separately and exclude them from usage.
- Freeze each period against signed boundary counters, an immutable contract fingerprint and an evidence checkpoint. Preserve cumulative seconds. Price whole period minutes once in integer USD cents. Missing evidence holds the bill, even if the estimate is the base fee.
- Keep one billing route, one frozen calculation and one Stripe invoice mapping per period. Persist the outbox operation before external calls. Stable identifiers survive retries and restarts.
- Reconcile the Stripe meter summary, all invoice lines, total and amount due before explicit finalization. Require an authenticated, matching webhook and a retrieved, paid sandbox invoice backed by the expected payment before reporting collection.
- The buyer's offline verifier must recompute the chain, signatures, usage and pricing against independently retained trust material. Obtain the Stripe collection status separately.
- Keep Stripe keys, webhook secrets and gateway private keys out of Git, logs, proof bundles and client builds. Bind demo mutation controls to authenticated local use. Expose the buyer view as read-only. Keyless mode must report that Stripe needs configuration.

## Delivery

Use a Next.js App Router frontend and a FastAPI modular monolith with PostgreSQL, SQLAlchemy and Alembic. Run Pytest concurrency tests against PostgreSQL. Use the official Stripe Python SDK, inspect its installed interface and record the tested API version. Use Docker Compose for repeatable local startup.

Finish the signed reading → verified minutes → price → independent proof slice first. Keep backend validation authoritative. Use negative test fixtures at the application boundary to exercise rejection paths. Keep demo inputs fictional and local.

At each milestone, review the staged diff, check for credentials, run the relevant acceptance tests and update BUILD_STATUS.md. Commit only intended files, push to the verified origin without rewriting history and compare the remote ref with the local commit. Distinguish sandbox observations, mocked tests and simulated machine inputs in results.
