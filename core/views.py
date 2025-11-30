from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.contrib import messages
from django.core.exceptions import ValidationError

from .models import Order, OrderItem, Product, Customer, finalize_order
from .forms import OrderForm, OrderItemFormSet

@login_required
def create_order(request):
    """
    Create order view (auto-finalizes after creation).
    Keeps the finalize inside a transaction so stock updates are safe.
    """
    if request.method == 'POST':
        form = OrderForm(request.POST)
        formset = OrderItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    order = form.save(commit=False)
                    order.created_by = request.user
                    order.save()

                    formset.instance = order
                    formset.save()

                    # Auto-finalize (decrease stock & mark Paid)
                    finalize_order(order)

                messages.success(request, f"Order #{order.id} created and finalized.")
                return redirect('core:order_detail', pk=order.pk)

            except ValidationError as e:
                messages.error(request, f"Could not finalize order: {e.messages}")
            except Exception as e:
                messages.error(request, f"Unexpected error: {e}")
    else:
        form = OrderForm()
        formset = OrderItemFormSet()

    return render(request, 'core/order_create.html', {
        'form': form,
        'formset': formset
    })

@login_required
def order_detail(request, pk):
    """
    Show order details and allow admin/staff to finalize/cancel order.
    """
    order = get_object_or_404(Order.objects.prefetch_related('items__product'), pk=pk)

    if request.method == 'POST':
        if 'finalize' in request.POST:
            try:
                finalize_order(order)
                messages.success(request, f"Order #{order.id} finalized and stock updated.")
            except ValidationError as e:
                messages.error(request, f"Cannot finalize order: {e.messages}")
            except Exception as e:
                messages.error(request, f"Unexpected error: {e}")
            return redirect('core:order_detail', pk=order.pk)

        if 'cancel' in request.POST:
            order.status = 'CANCELLED'
            order.save()
            messages.info(request, f"Order #{order.id} cancelled.")
            return redirect('core:order_detail', pk=order.pk)

    items = order.items.select_related('product')
    total = order.recalc_total()

    context = {
        'order': order,
        'items': items,
        'total': total,
    }
    return render(request, 'core/order_detail.html', context)
