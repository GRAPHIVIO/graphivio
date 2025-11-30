from django.contrib import admin
from django.contrib import messages
from django.core.exceptions import ValidationError

from .models import Category, Product, Customer, Order, OrderItem, finalize_order

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'created_at', 'status', 'total')
    inlines = [OrderItemInline]
    readonly_fields = ('total',)
    actions = ['finalize_orders']

    @admin.action(description='Finalize selected orders (decrement stock and mark Paid)')
    def finalize_orders(self, request, queryset):
        for order in queryset:
            try:
                finalize_order(order)
                self.message_user(request, f"Order #{order.id} finalized.", level=messages.SUCCESS)
            except ValidationError as e:
                self.message_user(request, f"Order #{order.id}: {e.messages}", level=messages.ERROR)
            except Exception as e:
                self.message_user(request, f"Order #{order.id}: unexpected error {e}", level=messages.ERROR)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'category', 'price', 'quantity', 'sku', 'created_at')
    search_fields = ('name', 'sku')
    list_filter = ('category',)

admin.site.register(Category)
admin.site.register(Customer)
