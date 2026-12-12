# Odometer demo runbook

## Before presenting

Start the services using the README. Open the operator console and Buyer View in separate tabs. Confirm the API readiness endpoint returns `ready`. In Billing & Evidence, choose **Save checkpoint** before operating the machine. Keep that file outside the proof bundle. Use the event-approved Stripe sandbox. A judge can inspect Stripe's meter, customer, draft and payment against the invoice identifiers.

## Three-minute presentation

| Time | Action and talking point |
| --- | --- |
| 0:00–0:25 | Open Contract Studio. Precision CNC India sells CNC Care Pro to Dubai Precision Works. The price is USD 30 for 600 included minutes and five cents per additional minute. The factory can independently recalculate its invoice. |
| 0:25–0:55 | In Machine Studio, choose **Start spindle**, select 600 seconds, **Advance time**, then **Emit signed reading**. Show the lifetime counter, signed sequence and the 10 verified minutes on Overview. |
| 0:55–1:20 | Disconnect the gateway, advance another 600 seconds and show pending runtime. Reconnect and emit a reading. The authenticated cumulative difference recovers 10 more minutes. |
| 1:20–1:45 | In Trust Playground, run **Unregistered signing key** and **Identical signed replay**. Show each reason and before/after bill. Forgery is rejected and replay adds zero minutes. |
| 1:45–2:15 | In Billing & Evidence, run the 870-minute reference. It fills the remaining reference usage and idle heartbeats up to the month boundary. Download the proof. In Buyer View select the saved checkpoint and proof, then **Verify files**. Show USD 43.50. |
| 2:15–3:00 | With a real sandbox configured, click **Reconcile Stripe**. Show the actual aggregate and draft total. Select **Finalize invoice**, then **Open Stripe invoice**. The buyer completes the test-card payment. Show the matching authenticated event and paid state once delivered. |

If aggregation or delivery outlasts the presentation, show the current pending state. A pre-rehearsed paid invoice is suitable only if its genuine payment and event were verified beforehand. The reference button completes an already-started scenario when its counter and remaining time allow it.

## Webhook setup

The configured sandbox destination for this rehearsal is `https://acquired-acknowledge-asia-returned.trycloudflare.com/api/webhooks/stripe`. In Stripe Workbench, select **Hackathon Test**, open **Webhooks**, locate the Odometer destination and inspect deliveries. For a new public hostname, register the exact HTTPS path, choose account snapshot events and enable `invoice.created`, `invoice.finalized`, `invoice.paid` and `invoice.payment_failed`. Put that destination's signing secret into the matching private environment and recreate the API service.

For local forwarding in a separate demo environment, install the official CLI on Windows, choose the approved sandbox during browser pairing, then leave the listener running:

```powershell
winget install Stripe.StripeCLI
stripe login
stripe listen --events invoice.created,invoice.finalized,invoice.paid,invoice.payment_failed --forward-to http://127.0.0.1:8000/api/webhooks/stripe
```

Store the listener's signing secret in that demo's ignored environment file and run `docker compose up -d --wait api`. A CLI listener and a dashboard destination have different secrets. Verify the actual hosted invoice with the buyer and look up its matching event in Workbench. [Official CLI installation](https://github.com/stripe/stripe-cli#installation) · [Forwarding](https://docs.stripe.com/cli/listen) · [Test cards](https://docs.stripe.com/testing)

## Fresh independent run

For a repeatable keyless rehearsal, use `python scripts/acceptance.py`. For an interactive fresh local demo, set a new Compose project name and unused ports before starting. Keep the prior run's volumes if its invoices still need webhooks. For example, in PowerShell:

```powershell
$env:COMPOSE_PROJECT_NAME = 'odometer-rehearsal-02'
$env:ODO_WEB_PORT = '13002'
$env:ODO_API_PORT = '18002'
docker compose up -d --wait
```

Visit `http://localhost:13002`. Configure a separate destination or local listener for that run's API if exercising payment. Switching the application database underneath an existing invoice breaks its local mapping. Resetting a demo never requires deleting Stripe history.

## Recovery

| Symptom | Action |
| --- | --- |
| Aggregate pending | Inspect the run's meter, customer, real timestamp window and persisted status. Allow backoff. Preserve the operation identifier. After the retry limit, reconcile in Workbench before further action. |
| Payment failed | Open the same hosted invoice in the sandbox. Use an appropriate Stripe test card and inspect the matching invoice and latest event. |
| Webhook missing | Verify the public hostname still responds, the signing secret belongs to that destination, the four events are selected, and Workbench shows a delivery. Retry the **same** failed delivery once the receiver is restored. |
| Public page unavailable | Wake the Docker host. Check the proxy and tunnel. Quick Tunnel hostnames change when restarted. Update the judge link and Stripe destination together. Render free web services can also cold-start after inactivity. |
| Database unavailable | Run `docker compose ps` and `docker compose logs --tail 50 db migrate api`. Restore the existing database credentials and volume. |
| No internet | Continue with the local signed readings, arithmetic and offline proof. Leave Stripe actions pending until the real API can be reached. |
| Boundary or evidence gap rejected | Inspect the security event. Use a fresh isolated run for a clean rehearsal. Preserve the held period for investigation. |
