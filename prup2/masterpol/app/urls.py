from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('partners/', views.partners_list, name='partners_list'),
    path('partners/add/', views.add_partner, name='add_partner'),
    path('partners/export/', views.export_partners_csv, name='export_partners_csv'),
    path('partners/calculate-material/', views.calculate_material, name='calculate_material'),
    path('orders/', views.orders_list, name='orders_list'),
    path('orders/add/', views.add_order, name='add_order'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
]