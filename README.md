# Odometer

**Every hour accounted for.** Odometer lets a factory check a machine-service invoice against signed operating counters. Precision CNC India sells monitoring and maintenance to Dubai Precision Works. The manufacturer collects the service revenue. Both organizations are fictional.

![Odometer command centre showing the CNC twin, signed readings and billing overview](docs/command-centre.png)

## Run the local console

Install Docker with Compose and Python 3. From a fresh checkout, run:

```sh
python scripts/setup.py
docker compose build migrate web
docker compose up -d --wait
```

Open [the operator console](http://localhost:3000), [the buyer view](http://localhost:3000/buyer) or [the API reference](http://localhost:8000/docs). Setup generates random local credentials in the ignored environment file. PostgreSQL and the simulator use separate named volumes. The runtime database role has limited grants. Use `docker compose down` to stop services while retaining evidence.

## Reproduce the bill

In Billing & Evidence, save the opening checkpoint and select **Run 870-minute reference**. The gateway emits genuine Ed25519 signatures while advancing its virtual month. An accepted closing counter of 3,652,200 seconds minus the signed opening of 3,600,000 gives 870 minutes. The illustrative USD 30.00 service charge includes 600 minutes. The remaining 270 cost USD 13.50. The expected invoice is **USD 43.50**.

Download the proof, then verify it with the saved checkpoint in Buyer View or with the standalone verifier. A buyer should receive the enrollment checkpoint through an independently trusted channel. With Python and the `cryptography` package installed:

```sh
python apps/api/proof.py proof.json --anchor anchor.json
```

## Stripe and deployment

Keyless mode supports the simulator, evidence, billing estimate and verifier. Configure only an approved sandbox test key and endpoint signing secret in `.env`, then run `docker compose up -d --wait api`. The implemented controlled-close route submits verified minutes to a sum meter, waits for the actual summary, constructs a draft invoice, checks the financial details and explicitly finalizes. A matching signed webhook and retrieved card payment are required for a paid state.

The public preparation page uses free HTTPS tunneling. Its hostname lasts for the life of the tunnel process. The local Docker host must remain awake. The public preview is isolated from operator controls. Consult the dated verification report for the actual public surface and sandbox results. [Verification report](docs/FINAL_VERIFICATION.md)

## Tests and presentation

```sh
docker compose run --rm migrate python -m pytest -q
```

The optional browser rehearsal requires Python Playwright, cryptography and a matching installed browser. On Windows with Edge, run `python scripts/acceptance.py` after building the images. It starts a uniquely named, keyless deployment on ports 13123 and 18123, tests the real browser and offline verifier, restarts services and removes only its own resources. The normal console keeps its state.

- [Project walkthrough and diagrams](docs/PROJECT_UNDERSTANDING.md)
- [Public deployment and Stripe setup](docs/DEPLOYMENT.md)
- [Three-minute demo, reset and recovery](docs/DEMO_RUNBOOK.md)
- [Judge questions and answers](docs/JUDGE_QA.md)
- [Architecture decisions](docs/architecture.md)
- [Milestones and current status](BUILD_STATUS.md)
