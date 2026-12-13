import stripe
from django.conf import settings
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import PaymentEvent, PaymentSession


EVENT_TYPES = {
    "checkout.session.completed",
    "checkout.session.async_payment_succeeded",
    "checkout.session.async_payment_failed",
}


def field(obj, key, default=None):
    """Stripe objects support item access but are not plain dictionaries."""
    try:
        return obj[key]
    except KeyError:
        return default


@csrf_exempt
@require_POST
def stripe_webhook(request):
    if not settings.STRIPE_WEBHOOK_SECRET:
        return JsonResponse({"error": "Webhook not configured"}, status=503)
    try:
        event = stripe.Webhook.construct_event(
            request.body, request.headers.get("Stripe-Signature", ""),
            settings.STRIPE_WEBHOOK_SECRET,
        )
    except (ValueError, stripe.SignatureVerificationError):
        return JsonResponse({"error": "Invalid webhook"}, status=400)

    if event["type"] not in EVENT_TYPES:
        return JsonResponse({"received": True})

    checkout = event["data"]["object"]
    with transaction.atomic():
        payment = PaymentSession.objects.select_for_update().filter(
            session_id=checkout["id"]
        ).first()
        if payment is None:
            # Stripe may deliver the event before the local session is committed.
            if field(field(checkout, "metadata") or {}, "portfolio_checkout") == "1":
                return JsonResponse({"error": "Session not recorded yet"}, status=503)
            return JsonResponse({"received": True})

        _, created = PaymentEvent.objects.get_or_create(
            event_id=event["id"],
            defaults={"session": payment, "event_type": event["type"]},
        )
        if not created:
            return JsonResponse({"received": True})

        if payment.status not in {"paid", "no_payment_required"}:
            payment_status = field(checkout, "payment_status")
            if payment_status in {"paid", "no_payment_required"}:
                payment.status = payment_status
                payment.amount_total = field(checkout, "amount_total")
                payment.currency = field(checkout, "currency") or ""
            elif event["type"] == "checkout.session.async_payment_failed":
                payment.status = "failed"
            payment.save()
    return JsonResponse({"received": True})
