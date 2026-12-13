import stripe
from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from .models import Item, Order, PaymentSession


def item_view(request, pk):
    return render(request, "item.html", {"item": get_object_or_404(Item, pk=pk)})


def line_item(item, quantity, tax_id=None):
    product = {"name": item.name}
    if item.description:
        product["description"] = item.description
    line = {
        "price_data": {"currency": "rub", "unit_amount": item.price * 100, "product_data": product},
        "quantity": quantity,
    }
    if tax_id:
        line["tax_rates"] = [tax_id]
    return line


def checkout(request, lines, coupon=None):
    if not lines:
        return JsonResponse({"error": "В заказе нет товаров"}, status=400)
    if not settings.STRIPE_SECRET_KEY:
        return JsonResponse({"error": "Оплата не настроена"}, status=503)

    home = request.build_absolute_uri("/")
    options = {"mode": "payment", "line_items": lines, "success_url": home, "cancel_url": home,
               "metadata": {"portfolio_checkout": "1"}}
    if coupon:
        options["discounts"] = [{"coupon": coupon}]
    try:
        session = stripe.checkout.Session.create(api_key=settings.STRIPE_SECRET_KEY, **options)
    except stripe.StripeError:
        return JsonResponse({"error": "Не удалось открыть Stripe Checkout"}, status=502)
    PaymentSession.objects.get_or_create(session_id=session.id)
    return JsonResponse({"session_id": session.id, "url": session.url})


@require_POST
def buy_item(request, pk):
    item = get_object_or_404(Item, pk=pk)
    return checkout(request, [line_item(item, 1)])


def order_view(request, pk):
    orders = Order.objects.select_related("discount", "tax").prefetch_related("orderitem_set__item")
    return render(request, "order.html", {"order": get_object_or_404(orders, pk=pk)})


@require_POST
def buy_order(request, pk):
    order = get_object_or_404(Order.objects.select_related("discount", "tax"), pk=pk)
    tax_id = order.tax.stripe_id if order.tax else None
    lines = [
        line_item(row.item, row.quantity, tax_id)
        for row in order.orderitem_set.select_related("item")
    ]
    return checkout(request, lines, order.discount.stripe_id if order.discount else None)


def index_view(request):
    return render(request, "index.html", {"items": Item.objects.all(), "orders": Order.objects.all()})
