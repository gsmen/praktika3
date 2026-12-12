from django.contrib import admin
from .models import Supplier, Material, Product, Partner, Order, OrderItem


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'inn')
    list_filter = ('type',)
    search_fields = ('name', 'inn')


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'stock_quantity', 'min_quantity', 'cost')
    list_filter = ('type',)
    search_fields = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('article', 'name', 'type', 'min_price', 'workshop_number', 'manufacturing_time')
    list_filter = ('type', 'workshop_number')
    search_fields = ('article', 'name')


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'rating', 'email', 'total_sales_volume')
    list_filter = ('type', 'rating')
    search_fields = ('name', 'inn', 'email')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'partner', 'status', 'total_amount', 'created_at', 'is_prepaid')
    list_filter = ('status', 'is_prepaid')
    search_fields = ('partner__name',)


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'product', 'quantity', 'unit_price')