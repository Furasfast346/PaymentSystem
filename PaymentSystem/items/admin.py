from django.contrib import admin
from .models import Item, Order, Tax, Discount, OrderItem, PaymentSession, PaymentEvent

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    inlines = [OrderItemInline]

admin.site.register(Item)
admin.site.register(Tax)
admin.site.register(Discount)

class LedgerAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PaymentSession)
class PaymentSessionAdmin(LedgerAdmin):
    list_display = ("session_id", "status", "amount_total", "currency", "updated_at")
    search_fields = ("session_id",)
    list_filter = ("status", "currency")


@admin.register(PaymentEvent)
class PaymentEventAdmin(LedgerAdmin):
    list_display = ("event_id", "session", "event_type", "received_at")
    search_fields = ("event_id", "session__session_id")
    list_filter = ("event_type",)
    list_select_related = ("session",)
