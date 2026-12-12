# Odometer demo runbook

## Before presenting

Start the services or use the prepared isolated `stage` run (`http://127.0.0.1:13001` locally for operator controls; `https://arrange-orlando-zealand-scuba.trycloudflare.com/buyer` for read-only judge viewing). Keep the preserved paid `showcase` run (`http://127.0.0.1:13000` / `https://walker-bald-jacksonville-simultaneously.trycloudflare.com`) untouched as completed payment evidence (`in_1Uli218ey68in3P0AXq4KOKF`, `$43.50 PAID`). For `stage`, the opening checkpoint is already saved at `.secrets/80f76ed6-52a9-4089-8f0b-3506ea70ee7a/anchor.json`. For any new local run, in Billing & Evidence choose **Save checkpoint** before operating the machine and keep that file outside the proof bundle.

## Three-minute presentation

| Time | Action and talking point |
| --- | --- |
| 0:00–0:25 | Open **Overview** and **Service Plans**. Show Precision CNC India's **CNC Care Pro** service for Dubai Precision Works ($30/month for 600 included minutes, $0.05/additional minute) and click **Activate CNC Care Pro**. |
| 0:25–0:55 | In **Machine Studio**, choose **Start spindle**, select 600 seconds, **Advance time**, then **Emit signed reading**. Show the lifetime counter, signed sequence and the 10 verified minutes on Overview. |
| 0:55–1:20 | Disconnect the gateway, advance another 600 seconds and show unobserved runtime. Reconnect and emit a reading. The authenticated cumulative difference recovers 10 more minutes. |
| 1:20–1:45 | In **Trust Playground**, run **Unregistered signing key** and **Identical signed replay**. Show each reason and before/after bill. Forgery is rejected and replay adds zero minutes. |
| 1:45–2:15 | In **Billing & Evidence**, run **Run 870-minute reference**. It fills the remaining reference usage and idle heartbeats up to the month boundary (`3,652,200 s` = 870 min). Download the proof. In **Buyer View**, select the saved checkpoint and proof, then click **Verify files** to show `$43.50 verified`. |
| 2:15–3:00 | Click **Reconcile Stripe** to submit 870 minutes, poll the real meter summary, and validate the $43.50 draft. Click **Finalize invoice**, then **Open Stripe invoice**. Complete the hosted test Visa (`4242`) payment and show the authenticated `invoice.paid` webhook updating the status to **PAID**. |

If aggregation or delivery outlasts the presentation, show the current pending state. A pre-rehearsed paid invoice is suitable only if its genuine payment and event were verified beforehand. The reference button completes an already-started scenario when its counter and remaining time allow it.

## Webhook setup

The configured sandbox webhook destinations are `https://walker-bald-jacksonville-simultaneously.trycloudflare.com/api/webhooks/stripe` (`showcase`, `we_1UlhzY8ey68in3P08rvpUBRn`) and `https://arrange-orlando-zealand-scuba.trycloudflare.com/api/webhooks/stripe` (`stage`, `we_1Uli9p8ey68in3P0XKFM0RA7`). In Stripe Workbench, select **Hackathon Test**, open **Webhooks**, locate the matching Odometer destination and inspect deliveries. For a new public hostname, register the exact HTTPS path, choose account snapshot events and enable `invoice.created`, `invoice.finalized`, `invoice.paid` and `invoice.payment_failed`. Put that destination's signing secret into the matching private environment and recreate the API service.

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
