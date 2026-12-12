# Rocking Rigs Store API (`store-api`)

Cloudflare Worker + D1 backend powering pre-order checkout, Stripe webhooks, and admin order exports for `https://rockingrigs.com`.

## Architecture

- The origin **nginx** server serves the static site built from `site/`.
- **Cloudflare** (with the `rockingrigs.com` zone proxied, orange cloud) intercepts `rockingrigs.com/api/*` and routes it to this Worker **before** requests reach the origin nginx server.
- All product definitions and USD prices come from the shared catalog at [`site/src/store/catalog.ts`](../site/src/store/catalog.ts). Client-submitted prices are never trusted.

### Endpoints

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/checkout` | Same-origin (`Origin` == `SITE_URL`) | Validates cart SKUs/quantities and creates a Stripe Checkout Session; returns `{ url }`. |
| `POST` | `/api/stripe-webhook` | `Stripe-Signature` HMAC-SHA256 | Verifies webhook signatures (300 s tolerance) and records orders idempotently into D1. |
| `GET` | `/api/admin/orders.csv` | `X-Admin-Token` header | Exports all D1 orders as RFC 4180 CSV. |

### `price_data` vs. `lookup_key` Tradeoff

`POST /api/checkout` builds Stripe line items with inline `price_data` directly from `site/src/store/catalog.ts`:

- **Why:** The server-side TypeScript catalog is always authoritative even before running `site/scripts/stripe-sync.ts`, avoids extra Stripe Price lookup roundtrips per checkout, and guarantees prices cannot drift from the site.
- **Tradeoff:** Stripe Dashboard revenue reports are grouped by inline prices rather than pre-created Stripe Product/Price IDs. Running `site/scripts/stripe-sync.ts` keeps canonical Stripe Products and `lookup_key = SKU` Prices synced so you can switch checkout to `price` IDs later if you want Stripe Product-level analytics or Stripe Payment Links.

## Nginx Content-Security-Policy (CSP)

Current origin nginx header:

```nginx
add_header Content-Security-Policy "frame-ancestors 'none'; form-action 'none'; object-src 'none'; base-uri 'self'" always;
```

- Because `/build/` submits `{ items }` with same-origin `fetch("/api/checkout")` and redirects using `window.location.assign(url)` (never an HTML `<form>` post), `form-action 'none'` does **not** interfere with redirecting to `https://checkout.stripe.com`. **No change is strictly required today.**
- If you add `connect-src` or `default-src` to nginx later, ensure `connect-src 'self'` is included so same-origin `POST /api/checkout` continues working. Exact minimal header with explicit `connect-src`:

```nginx
add_header Content-Security-Policy "frame-ancestors 'none'; form-action 'none'; object-src 'none'; base-uri 'self'; connect-src 'self'" always;
```

## Local Development & Verification

```bash
cd store-api
npm install
cp .dev.vars.example .dev.vars
npm run typecheck
npm test
```

Never commit `.dev.vars` or real keys (`.dev.vars` and `.wrangler/` are gitignored).

## Go-Live Steps

### 1. Create and Activate Stripe Account

1. Create a US Stripe account and complete business verification details.
2. Set the **Statement descriptor** to `ROCKING RIGS` (and short descriptor `ROCKINGRIGS`).
3. Set the customer support email to `support@rockingrigs.com` (replace placeholder with your monitored inbox before launch).
4. Toggle **Test mode** on and copy the test secret key (`sk_test_...`).

### 2. Provision Cloudflare Worker & D1 Database

The D1 database `rockingrigs-store` (`2b05db74-9181-4dfd-a525-77afde46001b`) is already created on Will's personal Cloudflare account, configured in `store-api/wrangler.toml`, and migration `0001` has already been applied remotely.

To apply future migrations (or provision a fresh environment):

```bash
cd store-api
npx wrangler login
npx wrangler d1 migrations apply rockingrigs-store --remote
```

### 3. Configure Worker Secrets (Test Mode First)

Generate a strong random `ADMIN_TOKEN` (e.g., `openssl rand -hex 32`) and set all three secrets:

```bash
npx wrangler secret put STRIPE_SECRET_KEY
npx wrangler secret put STRIPE_WEBHOOK_SECRET
npx wrangler secret put ADMIN_TOKEN
```

(If you haven't created the Stripe webhook endpoint yet, deploy first, create the webhook, then run `npx wrangler secret put STRIPE_WEBHOOK_SECRET`.)

### 4. Sync Products & Prices to Stripe (Dry Run First)

From the repo root:

```bash
STRIPE_SECRET_KEY=sk_test_... node site/scripts/stripe-sync.ts --dry-run
STRIPE_SECRET_KEY=sk_test_... node site/scripts/stripe-sync.ts
```

### 5. Deploy Worker & Verify Cloudflare Route

```bash
cd store-api
npx wrangler deploy
```

Confirm in Cloudflare Dashboard that:
- `rockingrigs.com` DNS is **Proxied** (orange cloud).
- Worker route `rockingrigs.com/api/*` on zone `rockingrigs.com` points to `rockingrigs-store-api`.

### 6. Create the Stripe Webhook Endpoint

In Stripe Dashboard (**Developers → Webhooks → Add endpoint**, Test mode first):

- **Endpoint URL:** `https://rockingrigs.com/api/stripe-webhook`
- **Events to listen to:**
  - `checkout.session.completed`
  - `checkout.session.async_payment_succeeded`
  - `checkout.session.async_payment_failed`
  - `checkout.session.expired`

Copy the signing secret (`whsec_...`) and set it with:

```bash
npx wrangler secret put STRIPE_WEBHOOK_SECRET
```

### 7. Test End-to-End (Test Mode)

- Place a test pre-order on `https://rockingrigs.com/build/` using Stripe test card `4242 4242 4242 4242` (any future expiry and 3-digit CVC).
- Verify redirect to `/store/success/?session_id=...` clears the localStorage cart and cancel path `/store/cancel/` preserves the cart.
- Optional CLI webhook replay test:

```bash
stripe listen --forward-to https://rockingrigs.com/api/stripe-webhook
stripe trigger checkout.session.completed
```

- Verify order export:

```bash
curl -H "X-Admin-Token: <YOUR_ADMIN_TOKEN>" https://rockingrigs.com/api/admin/orders.csv
```

### 8. Switch to Live Keys

1. Turn **Test mode** off in Stripe Dashboard.
2. Sync the live catalog (dry run first):

```bash
STRIPE_SECRET_KEY=sk_live_... node site/scripts/stripe-sync.ts --dry-run
STRIPE_SECRET_KEY=sk_live_... node site/scripts/stripe-sync.ts
```

3. Create the **live** webhook endpoint `https://rockingrigs.com/api/stripe-webhook` with the same four events and copy the live `whsec_...`.
4. Update the Worker secrets to live values:

```bash
npx wrangler secret put STRIPE_SECRET_KEY
npx wrangler secret put STRIPE_WEBHOOK_SECRET
```

5. Place one small real-card test order and refund it to confirm live webhooks and receipts work end to end.

## Optional Modes & Operations

### Stripe Tax

To enable automatic sales tax calculation in `PREORDER_CHARGE_MODE="now"`:
1. Configure Stripe Tax registrations in Stripe Dashboard.
2. Set `AUTOMATIC_TAX = "true"` in `store-api/wrangler.toml` and redeploy.

### Charge Later Mode (`PREORDER_CHARGE_MODE = "later"`)

If you switch `PREORDER_CHARGE_MODE = "later"`, Checkout runs in `mode = "setup"` to save a payment method without charging immediately and records orders as `status = "card_saved"`. When ready to charge before shipment:

```bash
npx wrangler d1 execute rockingrigs-store --remote --json \
  --command "SELECT * FROM orders WHERE status = 'card_saved'" > saved-orders.json

# Dry run (default — makes no Stripe charges):
STRIPE_SECRET_KEY=sk_live_... node store-api/scripts/charge-saved.ts --orders saved-orders.json

# Execute off-session charges (uses Idempotency-Key: charge-saved-<order.id>):
STRIPE_SECRET_KEY=sk_live_... node store-api/scripts/charge-saved.ts --orders saved-orders.json --execute
```

### Refunds

Pre-orders are eligible for a 100% full refund any time before shipping when the customer emails `support@rockingrigs.com`. Issue the refund from Stripe Dashboard and update the order's `status` to `'refunded'` in D1.

### Marketplace & Stripe Connect (Future)

Each `CatalogItem` already supports optional `sellerAccountId` and `platformFeeBps`:

- **Single-seller carts:** When all cart lines share one `sellerAccountId`, `POST /api/checkout` automatically passes `payment_intent_data.transfer_data.destination` and `payment_intent_data.application_fee_amount` (computed per line as `round(lineTotalCents * platformFeeBps / 10000)`).
- **Mixed-seller carts:** Currently rejected with HTTP `400`. When the community marketplace launches, enable **Stripe Connect** (Express or Standard accounts) and switch mixed-seller checkouts to Stripe's **Separate Charges and Transfers** pattern (charge the buyer on the platform account and create per-seller `Transfer` objects in the `checkout.session.completed` webhook handler).
