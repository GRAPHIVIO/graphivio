from decimal import Decimal
from django.db import models, transaction
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

User = get_user_model()

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

class Product(models.Model):
    name = models.CharField(max_length=150)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.IntegerField(default=0)  # current stock
    description = models.TextField(blank=True)
    sku = models.CharField(max_length=50, blank=True, null=True, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.quantity})"

class Customer(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Order(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('CANCELLED', 'Cancelled'),
    ]
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    def __str__(self):
        return f"Order #{self.id} - {self.customer or 'Walk-in'}"

    def recalc_total(self):
        total = Decimal('0.00')
        for item in self.items.all():
            total += item.subtotal()
        self.total = total
        return self.total

    def clean(self):
        # ensure total is consistent
        self.recalc_total()

class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        unique_together = ('order', 'product')

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    def subtotal(self):
        price = self.unit_price if self.unit_price is not None else self.product.price
        return price * self.quantity

    def clean(self):
        # validate stock
        if self.quantity > self.product.quantity:
            raise ValidationError(f"Not enough stock for {self.product.name}. Available: {self.product.quantity}")

    def save(self, *args, **kwargs):
        # ensure unit_price set
        if self.unit_price is None:
            self.unit_price = self.product.price
        super().save(*args, **kwargs)

def finalize_order(order: Order):
    """
    Safely decrement product stocks for all items in the order.
    Uses a transaction and SELECT FOR UPDATE to avoid races.
    Marks order as PAID and recalculates total.
    Raises ValidationError on insufficient stock.
    """
    with transaction.atomic():
        # lock product rows
        for item in order.items.select_related('product').select_for_update():
            product = item.product
            if item.quantity > product.quantity:
                raise ValidationError(f"Not enough stock for {product.name}. Available: {product.quantity}")
            product.quantity -= item.quantity
            product.save()
        order.recalc_total()
        order.status = 'PAID'
        order.save()
    return order

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)

    def get_total(self):
        return self.quantity * self.price_at_purchase

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
