# Deployment and sandbox setup

## Public test page

The tested free preview runs Nginx on the Docker host behind Cloudflare HTTPS. The page responds at [the preview address](https://acquired-acknowledge-asia-returned.trycloudflare.com). The public proxy accepts the Stripe webhook and serves the static test page. It returns 404 for the operator dashboard and other paths. The gateway, database, operator token and private key stay on the private host.

From the repository root, the following PowerShell commands recreate this preview on a fresh host with the default Compose project `odometer`. The existing configured host already has the proxy and tunnel running.

```powershell
$preview = (Resolve-Path deploy/preview/index.html).Path
$config = (Resolve-Path deploy/preview/server.conf).Path
docker run -d --name odometer-prep-page --network odometer_default -p 127.0.0.1:18781:80 --mount "type=bind,source=$preview,target=/usr/share/nginx/html/index.html,readonly" --mount "type=bind,source=$config,target=/etc/nginx/conf.d/default.conf,readonly" nginx:stable-alpine
cloudflared tunnel --no-autoupdate --protocol http2 --url http://127.0.0.1:18781
```

Keep the tunnel running and use the exact HTTPS hostname it returns. The URL changes after a new Quick Tunnel starts. No account or paid service is required. It provides temporary demonstration availability without an uptime guarantee. [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)

Render free web services spin down after 15 minutes idle, have ephemeral local storage and cannot mount a persistent disk. Free PostgreSQL expires after 30 days. The gateway needs durable key and controller storage, so this rehearsal keeps it on the Docker host. [Render free restrictions](https://render.com/docs/free)

## Catalog setup

Run this after the API has a registered opening counter and the approved sandbox key is configured. The script provisions and then retrieves the same run-specific customer, product, sum meter, base price, per-minute price, monthly base price and graduated metered price. Each mapping is committed independently. The sample subscription prices support inspection. The actual controlled-close route uses the one-time base and overage prices.

```powershell
$catalog = (Resolve-Path scripts/provision_catalog.py).Path
docker compose run --rm --no-deps -v "${catalog}:/tmp/provision_catalog.py:ro" api python /tmp/provision_catalog.py
```

## Webhook setup

In the organizer's sandbox, the configured destination is `https://acquired-acknowledge-asia-returned.trycloudflare.com/api/webhooks/stripe`. The webhook setup script stored its secret locally without printing it. It registered four invoice events using API version `2025-12-15.clover`. An unsigned POST returned HTTP 400 through the public endpoint.

For a fresh deployment with a new hostname and an empty signing-secret field, supply the new URL at the last argument. The script reads the test key inside Docker and writes only the signing-secret field to the ignored environment file. Protect this file with the host user's access controls. Avoid sharing Compose config output, which can expand secrets.

```powershell
$settings = (Resolve-Path .env).Path
$setup = (Resolve-Path scripts/configure_webhook.py).Path
docker compose run --rm --no-deps -v "${settings}:/config/odo.env" -v "${setup}:/tmp/configure_webhook.py:ro" api python /tmp/configure_webhook.py https://YOUR-PUBLIC-HOST/api/webhooks/stripe
docker compose up -d --wait api
```

When switching an existing destination or recovering its secret, open that specific destination in **Hackathon Test → Workbench → Webhooks**, reveal its signing secret, save it locally, recreate the API container and recheck an authentic event delivery. The [demo runbook](DEMO_RUNBOOK.md) covers local CLI forwarding as an alternative.
