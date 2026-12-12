# Understanding Odometer

Precision CNC India sells **CNC Care Pro**, a monitoring and maintenance service, to Dubai Precision Works. Both are fictional. The manufacturer is the merchant. Stripe collects its service invoice. The business case is that a factory can check its usage charge with evidence it retains, even after losing connectivity to the manufacturer.

## Follow one invoice

1. At enrollment, the buyer retains the device public key, contract fingerprint and signed opening checkpoint through a trusted channel. The opening lifetime counter is 3,600,000 seconds.
2. The simulator stores its running state and lifetime counter on its own volume. Advancing the virtual clock increases runtime only when the spindle runs. A disconnected gateway can keep counting.
3. The gateway signs the time, counter, identity, sequence, nonce and previous hash with Ed25519. The receiving API uses the enrolled public key to verify these fields. PostgreSQL serializes acceptance. A repeated signed reading returns its original hash. A conflicting sequence is logged.
4. The service accepts plausible counter growth within a 24-hour evidence gap. It needs readings at both UTC month boundaries. The closing counter of 3,652,200 proves a difference of 52,200 seconds. Dividing once at close gives 870 whole minutes. The contract waives any final fractional minute.
5. The bill is 3,000 cents plus 270 additional minutes at five cents each, or **4,350 cents**. A buyer can repeat that calculation with the records, the contract and the retained checkpoint.
6. The controlled-close route sends 870 minutes to Stripe. The included 600 minutes belong to pricing. The sum meter measures all verified minutes. A matching Stripe aggregate allows the application to assemble an invoice from base and overage prices.
7. The application checks the draft, explicitly finalizes it and exposes the hosted invoice link. A genuine signed payment event triggers a fresh lookup of the invoice and its card payment allocation. Only a complete match releases the paid state.

## Components

```mermaid
flowchart LR
    O[Local operator] --> W[Next.js console]
    B[Buyer] --> V[Offline verifier]
    W --> A[FastAPI]
    A --> G[Simulator and Ed25519 signer]
    G --> K[(Private key and controller volume)]
    A --> D[(PostgreSQL ledger and outbox)]
    A --> M[Stripe Billing Meter]
    M --> I[Stripe draft and hosted invoice]
    I --> H[Signed webhook]
    H --> A
    D --> P[Proof bundle]
    P --> V
    T[Buyer-held enrollment checkpoint] --> V
```

```mermaid
sequenceDiagram
    participant G as Gateway
    participant A as Odometer
    participant S as Stripe sandbox
    participant B as Buyer
    G->>A: Signed opening and subsequent cumulative counters
    A->>A: Verify signatures, continuity and period boundaries
    A->>S: Stable identifier and 870 whole minutes
    A->>S: Query meter summary for the isolated customer and interval
    S-->>A: Aggregated minutes
    A->>S: Create and check draft for 4350 cents
    B->>B: Recompute evidence against retained checkpoint
    A->>S: Explicit finalization
    B->>S: Pay on hosted invoice page
    S->>A: Signed invoice.paid delivery
    A->>S: Retrieve invoice and associated card payment
```

## What each system establishes

The CNC hardware and its accelerated November period are simulated. The SQLite controller, Ed25519 signatures, SHA-256 chain, PostgreSQL transactions, independent verifier and integer pricing run locally. In the API, a persisted outbox and stable Stripe operation keys support retries. A query of the actual meter summary checks aggregation. The local demo maps the frozen virtual month into the previous completed real UTC minute for the isolated sandbox customer.

A Stripe Product names the service. A Price represents the billable unit. A Meter aggregates reported usage. A native Subscription can generate recurring invoices automatically. This demonstration uses controlled close and creates invoice items explicitly. The implementation does not depend on a test clock. The current verification report identifies which external operations actually ran.

## Boundaries and next commercial steps

Possession of the signing key establishes provenance. A compromised controller can still invent runtime. An administrator with database ownership can replace history. Buyer-held checkpoints make later changes detectable. A key inside the proof cannot bootstrap trust by itself. The demo enrolls its gateway on the private Docker network. Production enrollment would require authenticated commissioning, protected hardware keys, rotation and recovery.

The simulator and billing store survive container restarts through named volumes. A lost signer volume cannot recreate the original enrolled key. The MVP runs a single machine and period. Production expansion would require tenant-scoped authorization and queries, period rollover, device fleet management, dispute resolution and a qualified native subscription lifecycle. The service export is illustrative. Actual India cross-border eligibility depends on the merchant's account and export onboarding. [Stripe India guidance](https://docs.stripe.com/india-accept-international-payments)
