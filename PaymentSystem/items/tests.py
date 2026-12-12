from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase, override_settings

from .models import Discount, Item, Order, OrderItem, Tax


@override_settings(STRIPE_SECRET_KEY="test-only")
class CheckoutTests(TestCase):
    @patch("items.views.stripe.checkout.Session.create")
    def test_order_sends_quantity_coupon_and_tax(self, create):
        create.return_value = SimpleNamespace(id="cs_example", url="https://checkout.example/session")
        order = Order.objects.create(
            tax=Tax.objects.create(name="Tax", percentage=5, stripe_id="txr_demo"),
            discount=Discount.objects.create(name="Coupon", percentage=10, stripe_id="coupon_demo"),
        )
        item = Item.objects.create(name="Чай", price=125)
        OrderItem.objects.create(order=order, item=item, quantity=3)

        response = self.client.post(f"/buy-order/{order.pk}")
        self.assertEqual(response.json(), {"session_id": "cs_example", "url": create.return_value.url})
        options = create.call_args.kwargs
        line, = options["line_items"]
        self.assertEqual((line["quantity"], line["price_data"]["unit_amount"]), (3, 12500))
        self.assertEqual(line["tax_rates"], ["txr_demo"])
        self.assertEqual(options["discounts"], [{"coupon": "coupon_demo"}])

    @patch("items.views.stripe.checkout.Session.create")
    def test_empty_order(self, create):
        response = self.client.post(f"/buy-order/{Order.objects.create().pk}")
        self.assertEqual(response.status_code, 400)
        create.assert_not_called()

    @patch("items.views.stripe.checkout.Session.create")
    def test_get_does_not_create_checkout(self, create):
        item = Item.objects.create(name="Tea", price=100)
        self.assertEqual(self.client.get(f"/buy-item/{item.pk}").status_code, 405)
        create.assert_not_called()
