from django.test import TestCase
from .models import Product, Customer, Order, OrderItem, finalize_order

class InventoryTest(TestCase):
    def setUp(self):
        self.prod = Product.objects.create(name='P1', price=10.00, quantity=20)
        self.cust = Customer.objects.create(name='C1')

    def test_order_finalization_decrements_stock(self):
        order = Order.objects.create(customer=self.cust)
        OrderItem.objects.create(order=order, product=self.prod, quantity=3, unit_price=10.00)
        finalize_order(order)
        prod = Product.objects.get(pk=self.prod.pk)
        self.assertEqual(prod.quantity, 17)
