from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Sum, Count, Q, F
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.http import HttpResponse
from datetime import timedelta
import csv

from .models import Partner, Product, Material, Order, OrderItem
from .forms import PartnerForm, OrderForm, OrderItemForm, MaterialCalculationForm


def home(request):
    """Главная страница (Дашборд)"""
    context = {
        'partners_count': Partner.objects.count(),
        'orders_count': Order.objects.count(),
        'active_orders': Order.objects.filter(
            status__in=['awaiting_payment', 'in_production']
        ).count(),
        'low_stock_materials': Material.objects.filter(
            stock_quantity__lt=F('min_quantity')
        ).count(),
        'recent_orders': Order.objects.select_related('partner').order_by('-created_at')[:5],
    }
    return render(request, 'home.html', context)


def partners_list(request):
    """Список партнёров с поиском и фильтрацией"""
    partners = Partner.objects.all()

    # Поиск по наименованию или ФИО директора
    search_query = request.GET.get('search', '')
    if search_query:
        partners = partners.filter(
            Q(name__icontains=search_query) |
            Q(director__icontains=search_query)
        )

    # Фильтрация по типу партнёра
    partner_type = request.GET.get('type', '')
    if partner_type:
        partners = partners.filter(type=partner_type)

    stats = {
        'total': partners.count(),
        'total_orders': Order.objects.filter(partner__in=partners).count(),
        'total_revenue': Order.objects.filter(
            partner__in=partners, status='fulfilled'
        ).aggregate(total=Sum('total_amount'))['total'] or 0,
    }

    context = {
        'partners': partners,
        'stats': stats,
        'search_query': search_query,
        'current_type': partner_type,
    }
    return render(request, 'partners.html', context)


@login_required
def add_partner(request):
    """Создание нового партнёра с валидацией"""
    if request.method == 'POST':
        form = PartnerForm(request.POST, request.FILES)
        if form.is_valid():
            partner = form.save()
            messages.success(request, f'Партнёр «{partner.name}» успешно добавлен!')
            return redirect('partners_list')
        else:
            messages.error(request, 'Ошибка при заполнении формы. Проверьте данные.')
    else:
        form = PartnerForm()

    return render(request, 'add_partner.html', {'form': form})


def orders_list(request):
    """Реестр заявок"""
    orders = Order.objects.select_related('partner').all()

    status_filter = request.GET.get('status')
    if status_filter:
        orders = orders.filter(status=status_filter)

    context = {
        'orders': orders,
        'current_status': status_filter,
    }
    return render(request, 'orders.html', context)


@login_required
def add_order(request):
    """Создание новой заявки"""
    if request.method == 'POST':
        order_form = OrderForm(request.POST)
        item_form = OrderItemForm(request.POST)

        if order_form.is_valid() and item_form.is_valid():
            order = order_form.save(commit=False)
            order.manager = request.user
            order.payment_deadline = timezone.now() + timedelta(days=3)
            order.save()

            item = item_form.save(commit=False)
            item.order = order
            item.save()

            order.total_amount = item.quantity * item.unit_price
            order.save()

            messages.success(request, f'Заявка #{order.id} успешно создана! Дедлайн оплаты: {order.payment_deadline.strftime("%d.%m.%Y")}.')
            return redirect('orders_list')
        else:
            messages.error(request, 'Ошибка при заполнении формы. Проверьте данные.')
    else:
        order_form = OrderForm()
        item_form = OrderItemForm()

    context = {
        'order_form': order_form,
        'item_form': item_form,
    }
    return render(request, 'add_order.html', context)


def order_detail(request, order_id):
    """Детальная страница заявки"""
    order = get_object_or_404(
        Order.objects.select_related('partner', 'manager'),
        pk=order_id
    )
    items = order.items.select_related('product').all()
    items_total = sum(item.quantity * item.unit_price for item in items)

    context = {
        'order': order,
        'items': items,
        'items_total': items_total,
    }
    return render(request, 'order_detail.html', context)


@login_required
def export_partners_csv(request):
    """Экспорт списка партнёров в CSV"""
    partners = Partner.objects.all()

    search_query = request.GET.get('search', '')
    if search_query:
        partners = partners.filter(
            Q(name__icontains=search_query) |
            Q(director__icontains=search_query)
        )

    partner_type = request.GET.get('type', '')
    if partner_type:
        partners = partners.filter(type=partner_type)

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="partners_export.csv"'

    # BOM для корректного отображения кириллицы в Excel
    response.write('\ufeff')

    writer = csv.writer(response, delimiter=';')
    writer.writerow(['Тип', 'Наименование', 'Юридический адрес', 'ИНН',
                     'Директор', 'Телефон', 'Email', 'Рейтинг', 'Каналы продаж'])

    for partner in partners:
        writer.writerow([
            partner.get_type_display(),
            partner.name,
            partner.legal_address,
            partner.inn,
            partner.director,
            partner.phone,
            partner.email,
            partner.rating,
            partner.sales_places
        ])

    return response


@login_required
def calculate_material(request):
    """Расчёт потребности в материале для производства окон/дверей"""
    result = None
    error = None

    if request.method == 'POST':
        form = MaterialCalculationForm(request.POST)

        if form.is_valid():
            try:
                product = form.cleaned_data['product']
                material = form.cleaned_data['material']
                quantity = form.cleaned_data['quantity']
                waste_percent = form.cleaned_data.get('waste_percent', 5)

                # Проверяем, используется ли материал в продукции
                if material not in product.materials.all():
                    error = f"Материал «{material.name}» не используется в продукции «{product.name}»"
                else:
                    # Нормы расхода материала на 1 изделие в зависимости от типа
                    # Для ПВХ-профиля: ~6 погонных метров на 1 окно
                    # Для стеклопакета: 1 шт на 1 изделие
                    # Для фурнитуры: 1 комплект на 1 изделие
                    consumption_per_unit = 1
                    if material.type == 'pvc_profile':
                        consumption_per_unit = 6  # 6 погонных метров профиля на 1 окно
                    elif material.type == 'sealant':
                        consumption_per_unit = 12  # 12 метров уплотнителя на 1 окно
                    elif material.type == 'screw':
                        consumption_per_unit = 24  # 24 крепёжных элемента

                    base_amount = quantity * consumption_per_unit
                    total_with_waste = base_amount * (1 + waste_percent / 100)

                    result = {
                        'product': product.name,
                        'material': material.name,
                        'quantity': quantity,
                        'waste_percent': waste_percent,
                        'consumption_per_unit': consumption_per_unit,
                        'total_required': round(total_with_waste, 2),
                        'unit': material.unit,
                    }

            except Exception as e:
                error = "Ошибка расчёта: проверьте корректность введённых ID и параметров"
    else:
        form = MaterialCalculationForm()

    context = {
        'form': form,
        'result': result,
        'error': error,
    }
    return render(request, 'calculate_material.html', context)