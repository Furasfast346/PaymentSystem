# PaymentSystem — Stripe Checkout

[![CI](https://github.com/Furasfast346/PaymentSystem/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Furasfast346/PaymentSystem/actions/workflows/tests.yml)

A Django store demonstrating server-side checkout creation and asynchronous payment confirmation. The focus is handling payment events correctly, not building a complete e-commerce platform.

**Python · Django · Stripe · SQLite · Docker**

## Try it

```bash
cp PaymentSystem/.env.example PaymentSystem/.env
# Set SECRET_KEY and, for checkout, a Stripe test-mode secret key.
docker compose up --build
```

Generate the Django secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Open [the catalog](http://localhost:8000). The initial database includes sample products and orders.

Create an administrator with:

```bash
docker compose exec backend python manage.py createsuperuser
```

Open [Django Admin](http://localhost:8000/admin/) to inspect orders and the read-only payment session and event ledgers. Stripe test credentials are required for actual Checkout creation; a real payment is not needed to run the test suite.

## Payment flow

```mermaid
flowchart LR
    C[Customer] --> A[Django checkout]
    A --> S[Stripe Checkout]
    A --> P[(Payment sessions)]
    S --> W[Signed webhook]
    W --> V[Signature verification]
    V --> D[Event deduplication]
    D --> P
    D --> L[(Event ledger)]
```

The server calculates the order quantities, prices and configured tax or coupon references. A return to the store does not confirm payment. Only verified webhook events can update known payment sessions. Repeated events are deduplicated; a late failure cannot undo a confirmed payment.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| POST | /buy-item/{id} | Create an item checkout |
| POST | /buy-order/{id} | Create an order checkout |
| POST | /webhooks/stripe | Receive and verify Stripe events |

The checkout endpoints return a session ID and URL. Configure `STRIPE_WEBHOOK_SECRET` and subscribe to `checkout.session.completed`, `checkout.session.async_payment_succeeded` and `checkout.session.async_payment_failed`. Tax and coupon IDs must belong to the configured Stripe account.

## Development and verification

```bash
cd PaymentSystem
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set SECRET_KEY in .env
python manage.py migrate
python manage.py loaddata catalog
python manage.py runserver
```

```bash
python manage.py test
python manage.py makemigrations --check --dry-run
```

CI tests checkout requests, signed test webhooks, tampered payloads and repeated delivery. It also builds the image and checks the running application.

## Trade-offs

This is a payment integration demo, not a complete billing system. Order authorization, checkout creation idempotency, fulfillment and reconciliation against orders are not implemented. No real payments are executed in CI.
