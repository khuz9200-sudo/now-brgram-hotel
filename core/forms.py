"""
Forms for core app - Quick Booking
"""
from django import forms
from django.utils.translation import gettext_lazy as _
from guests.models import Guest
from reservations.models import Reservation
from invoices.models import Invoice, InvoiceItem
from core.models import Room
from decimal import Decimal


class QuickBookingForm(forms.Form):
    """
    Combined form for quick booking: Guest + Reservation + Invoice
    """
    
    # Guest Information
    guest_name_ar = forms.CharField(
        label=_('الاسم | Name'),
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('أدخل الاسم')
        })
    )
    
    guest_phone = forms.CharField(
        label=_('رقم الهاتف | Phone Number'),
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+968 XX XXX XXXX',
            'id': 'id_guest_phone',
            'autocomplete': 'off'
        })
    )
    
    guest_id_type = forms.ChoiceField(
        label=_('نوع الهوية | ID Type'),
        choices=[
            ('national_id', 'بطاقة الهوية | National ID'),
            ('passport', 'جواز سفر | Passport'),
            ('residence', 'بطاقة الإقامة | Residence Card'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    guest_id_number = forms.CharField(
        label=_('رقم الهوية | ID Number'),
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('رقم الهوية أو جواز السفر'),
            'id': 'id_guest_id_number',
            'autocomplete': 'off'
        })
    )
    
    guest_nationality = forms.ChoiceField(
        label=_('الجنسية'),
        required=False,
        choices=[('', '--- اختر الجنسية | Select Nationality ---')] + Guest.NATIONALITY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    # Reservation Information
    room = forms.ModelChoiceField(
        label=_('الغرفة'),
        queryset=Room.objects.filter(status='available'),
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    check_in = forms.DateField(
        label=_('تاريخ الدخول'),
        input_formats=['%d/%m/%Y', '%Y-%m-%d'],
        widget=forms.DateInput(format='%d/%m/%Y', attrs={
            'class': 'form-control',
            'type': 'text',
            'placeholder': 'dd/mm/yyyy'
        })
    )
    
    check_out = forms.DateField(
        label=_('تاريخ الخروج'),
        input_formats=['%d/%m/%Y', '%Y-%m-%d'],
        widget=forms.DateInput(format='%d/%m/%Y', attrs={
            'class': 'form-control',
            'type': 'text',
            'placeholder': 'dd/mm/yyyy'
        })
    )
    
    number_of_guests = forms.IntegerField(
        label=_('عدد النزلاء'),
        initial=1,
        min_value=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '1'
        })
    )
    
    price_per_day = forms.DecimalField(
        label=_('السعر اليومي'),
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01'
        })
    )
    
    discount = forms.DecimalField(
        label=_('الخصم'),
        max_digits=10,
        decimal_places=2,
        initial=Decimal('0.00'),
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'value': '0'
        })
    )
    
    additional_charges = forms.DecimalField(
        label=_('رسوم إضافية'),
        max_digits=10,
        decimal_places=2,
        initial=Decimal('0.00'),
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'value': '0'
        })
    )

    payment_method = forms.ChoiceField(
        label=_('طريقة الدفع | Payment Method'),
        choices=[
            ('', _('اختر طريقة الدفع | Choose payment method')),
            ('cash', _('نقداً | Cash')),
            ('visa', _('فيزا | Visa')),
            ('bank_transfer', _('تحويل بنكي | Bank Transfer')),
        ],
        initial='',
        widget=forms.Select(attrs={'class': 'form-select', 'required': 'required'}),
    )

    notes = forms.CharField(
        label=_('ملاحظات'),
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3
        })
    )


class RoomCreateForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = [
            'room_number',
            'room_type',
            'floor',
            'price_per_day',
            'status',
            'description',
        ]
        widgets = {
            'room_number': forms.TextInput(attrs={'class': 'form-control'}),
            'room_type': forms.Select(attrs={'class': 'form-select'}),
            'floor': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'price_per_day': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class RoomPriceForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ['price_per_day']
        widgets = {
            'price_per_day': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

