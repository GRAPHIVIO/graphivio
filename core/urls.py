from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('orders/create/', views.create_order, name='order_create'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
]
