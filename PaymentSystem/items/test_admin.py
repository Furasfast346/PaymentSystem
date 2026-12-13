from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import PaymentSession


class LedgerAdminTests(TestCase):
    def test_ledger_is_read_only_even_for_superuser(self):
        user = get_user_model().objects.create_superuser("admin", "admin@example.com", "test-password")
        self.client.force_login(user)
        payment = PaymentSession.objects.create(session_id="cs_test")
        self.assertEqual(self.client.get(reverse("admin:items_paymentsession_changelist")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:items_paymentsession_add")).status_code, 403)
        self.assertEqual(self.client.post(reverse("admin:items_paymentsession_change", args=[payment.pk]),
                                          {"status": "paid"}).status_code, 403)
        payment.refresh_from_db()
        self.assertEqual(payment.status, "pending")
