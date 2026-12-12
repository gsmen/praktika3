from django import forms
from .models import Partner, Order, OrderItem, Product, Material
import re


class PartnerForm(forms.ModelForm):
    class Meta:
        model = Partner
        fields = [
            'type', 'name', 'legal_address', 'inn',
            'director', 'email', 'phone', 'sales_places', 'rating'
        ]
        widgets = {
            'type': forms.Select(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ООО "Окна-Сити"'}),
            'legal_address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'г. Абакан, ул. Пушкина, 10'}),
            'inn': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '1234567890'}),
            'director': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Иванов И.И.'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'info@okna.ru'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+7 (3902) 12-34-56'}),
            'sales_places': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Розничный салон, интернет-магазин'}),
            'rating': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email', '')
        if '@' not in email or '.' not in email.split('@')[-1]:
            raise forms.ValidationError('Некорректный формат email. Пример: info@okna.ru')
        return email

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '')
        if not re.match(r'^[\d\+\-\(\)\s]+$', phone):
            raise forms.ValidationError('Телефон должен содержать только цифры, +, -, (, ) и пробелы')
        return phone

    def clean_rating(self):
        rating = self.cleaned_data.get('rating', 0)
        if rating < 0:
            raise forms.ValidationError('Рейтинг не может быть отрицательным числом')
        return rating


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['partner', 'status']
        widgets = {
            'partner': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }


class OrderItemForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ['product', 'quantity']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }


class MaterialCalculationForm(forms.Form):
    product = forms.ModelChoiceField(
        queryset=Product.objects.all(),
        label='Продукция (окно/дверь)',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    material = forms.ModelChoiceField(
        queryset=Material.objects.all(),
        label='Материал (профиль/стеклопакет/фурнитура)',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    quantity = forms.IntegerField(
        label='Количество изделий',
        min_value=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 1})
    )
    waste_percent = forms.FloatField(
        label='Процент брака и отходов (%)',
        initial=5,
        min_value=0,
        max_value=100,
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100})
    )