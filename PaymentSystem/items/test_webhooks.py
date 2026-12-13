import hashlib
import hmac
import json
import time
from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase, override_settings

from .models import Item, PaymentEvent, PaymentSession


@override_settings(STRIPE_SECRET_KEY="test-only", STRIPE_WEBHOOK_SECRET="whsec_test")
class WebhookTests(TestCase):
    def setUp(self):
        PaymentSession.objects.create(session_id="cs_test")

    def send(self, event_id, event_type, payment_status="unpaid", session_id="cs_test"):
        event = {"id": event_id, "type": event_type, "data": {"object": {
            "id": session_id, "payment_status": payment_status,
            "amount_total": 12500, "currency": "rub",
            "metadata": {"portfolio_checkout": "1"},
        }}}
        with patch("items.webhooks.stripe.Webhook.construct_event", return_value=event):
            return self.client.post("/webhooks/stripe", b"{}", content_type="application/json")

    def test_bad_signature(self):
        response = self.client.post("/webhooks/stripe", b"{}", content_type="application/json",
                                    HTTP_STRIPE_SIGNATURE="bad")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(PaymentEvent.objects.count(), 0)

    def test_duplicate_and_late_failure(self):
        for _ in range(2):
            self.assertEqual(self.send("evt_paid", "checkout.session.completed", "paid").status_code, 200)
        self.assertEqual(PaymentEvent.objects.count(), 1)
        self.assertEqual(self.send("evt_failed", "checkout.session.async_payment_failed").status_code, 200)
        payment = PaymentSession.objects.get(pk="cs_test")
        self.assertEqual(payment.status, "paid")
        self.assertEqual(payment.amount_total, 12500)
        self.assertEqual(PaymentEvent.objects.count(), 2)

    def test_delayed_payment(self):
        self.send("evt_completed", "checkout.session.completed")
        self.assertEqual(PaymentSession.objects.get(pk="cs_test").status, "pending")
        self.send("evt_succeeded", "checkout.session.async_payment_succeeded", "paid")
        self.assertEqual(PaymentSession.objects.get(pk="cs_test").status, "paid")

    def test_unknown_local_session_retries(self):
        self.assertEqual(self.send("evt_early", "checkout.session.completed", "paid", "cs_unknown").status_code, 503)
        self.assertFalse(PaymentEvent.objects.exists())

    @patch("items.views.stripe.checkout.Session.create")
    def test_checkout_records_session(self, create):
        create.return_value = SimpleNamespace(id="cs_new", url="https://checkout.example/session")
        item = Item.objects.create(name="Tea", price=125)
        self.assertEqual(self.client.post(f"/buy-item/{item.pk}").status_code, 200)
        self.assertEqual(PaymentSession.objects.get(pk="cs_new").status, "pending")
        self.assertEqual(create.call_args.kwargs["metadata"]["portfolio_checkout"], "1")


    def test_real_signature_validation_and_replay(self):
        event = {"id": "evt_signed", "object": "event", "type": "checkout.session.completed",
                 "data": {"object": {"id": "cs_test", "object": "checkout.session",
                         "payment_status": "paid", "amount_total": 12500, "currency": "rub"}}}
        body = json.dumps(event).encode()
        timestamp = int(time.time())
        digest = hmac.new(b"whsec_test", str(timestamp).encode() + b"." + body, hashlib.sha256).hexdigest()
        header = f"t={timestamp},v1={digest}"
        for _ in range(2):
            response = self.client.post("/webhooks/stripe", body, content_type="application/json",
                                        HTTP_STRIPE_SIGNATURE=header)
            self.assertEqual(response.status_code, 200)
        self.assertEqual(PaymentEvent.objects.count(), 1)
        self.assertEqual(PaymentSession.objects.get(pk="cs_test").status, "paid")
        tampered = body.replace(b"12500", b"10000")
        self.assertEqual(self.client.post("/webhooks/stripe", tampered, content_type="application/json",
                                          HTTP_STRIPE_SIGNATURE=header).status_code, 400)
        self.assertEqual(PaymentSession.objects.get(pk="cs_test").amount_total, 12500)
