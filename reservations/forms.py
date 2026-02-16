"""
Forms for reservations app
"""
from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Reservation
from guests.models import Guest
from django.core.validators import MinValueValidator, MaxValueValidator
from datetime import time, timedelta


class ReservationForm(forms.ModelForm):
    """
    Form for creating and editing reservations
    """
    # Guest Information Fields
    guest_name_ar = forms.CharField(
        label=_('الاسم | Name'),
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('أدخل الاسم')
        })
    )

    EARLY_MORNING_CHECKOUT_CHOICES = [
        ('same_day', _('اليوم الساعة 1 ظهرًا | Today 1 PM')),
        ('next_day', _('اليوم التالي الساعة 1 ظهرًا | Next day 1 PM')),
    ]

    early_morning_checkout_choice = forms.ChoiceField(
        label=_('موعد الخروج (دخول بين 1–6 صباحًا) | Checkout choice (1–6 AM check-in)'),
        required=False,
        choices=EARLY_MORNING_CHECKOUT_CHOICES,
        widget=forms.RadioSelect,
        help_text=_('عند تسجيل الدخول بين 1:00 و 6:00 صباحًا سيطلب النظام تحديد هل الخروج اليوم 1 ظهرًا أم اليوم التالي 1 ظهرًا.')
    )

    guest_tribe = forms.CharField(
        label=_('القبيلة | Last Name'),
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('القبيلة'),
            'id': 'id_guest_tribe'
        })
    )

    guest_phone = forms.CharField(
        label=_('رقم الهاتف | Phone Number'),
        max_length=20,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+968 XX XXX XXXX',
            'required': 'required'
        })
    )

    guest_id_type = forms.ChoiceField(
        label=_('نوع الهوية | ID Type'),
        required=False,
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
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('رقم الهوية أو جواز السفر'),
            'id': 'id_guest_id_number'
        })
    )

    guest_date_of_birth = forms.DateField(
        label=_('تاريخ الميلاد | Date of Birth'),
        required=False,
        input_formats=['%d/%m/%Y', '%Y-%m-%d'],
        widget=forms.DateInput(format='%d/%m/%Y', attrs={
            'class': 'form-control',
            'type': 'text',
            'placeholder': 'dd/mm/yyyy',
            'id': 'id_guest_date_of_birth'
        })
    )

    guest_id_issue_date = forms.DateField(
        label=_('تاريخ الإصدار | Issue Date'),
        required=False,
        input_formats=['%d/%m/%Y', '%Y-%m-%d'],
        widget=forms.DateInput(format='%d/%m/%Y', attrs={
            'class': 'form-control',
            'type': 'text',
            'placeholder': 'dd/mm/yyyy',
            'id': 'id_guest_id_issue_date'
        })
    )

    guest_id_expiry_date = forms.DateField(
        label=_('تاريخ الانتهاء | Expiry Date'),
        required=False,
        input_formats=['%d/%m/%Y', '%Y-%m-%d'],
        widget=forms.DateInput(format='%d/%m/%Y', attrs={
            'class': 'form-control',
            'type': 'text',
            'placeholder': 'dd/mm/yyyy',
            'id': 'id_guest_id_expiry_date'
        })
    )

    guest_nationality = forms.ChoiceField(
        label=_('الجنسية | Nationality'),
        required=False,
        choices=[('', '--- اختر الجنسية | Select Nationality ---')] + Guest.NATIONALITY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    # Optional: when creating a reservation from an existing guest (e.g. from guest detail page)
    guest_pk = forms.IntegerField(
        required=False,
        widget=forms.HiddenInput()
    )

    invoice_hotel_choice = forms.ChoiceField(
        label=_('الفندق للفاتورة | Invoice Hotel'),
        required=True,
        choices=[
            ('', _('--- اختر الفندق | Select Hotel ---')),
            ('hotel1', _('Hotel 1')),
            ('hotel2', _('Hotel 2')),
        ],
        widget=forms.Select(attrs={'class': 'form-select', 'required': 'required'})
    )

    check_in = forms.DateTimeField(
        label=_('تاريخ ووقت الدخول | Check-in Date & Time'),
        input_formats=['%d/%m/%Y %H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
        widget=forms.DateTimeInput(format='%d/%m/%Y %H:%M', attrs={
            'class': 'form-control',
            'type': 'text',
            'placeholder': 'dd/mm/yyyy HH:MM',
        })
    )

    class Meta:
        model = Reservation
        fields = [
            'room', 'booking_type', 'check_in', 'check_out',
            'number_of_guests', 'price_per_day',
            'payment_method', 'notes',
            'id_image_front', 'id_image_back'
        ]
        widgets = {
            'room': forms.Select(attrs={
                'class': 'form-select'
            }),
            'booking_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'check_in': forms.DateTimeInput(format='%d/%m/%Y %H:%M', attrs={
                'class': 'form-control',
                'type': 'text',
                'placeholder': 'dd/mm/yyyy HH:MM',
            }),
            'check_out': forms.DateInput(format='%d/%m/%Y', attrs={
                'class': 'form-control',
                'type': 'text',
                'placeholder': 'dd/mm/yyyy',
            }),
            'number_of_guests': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'value': '1'
            }),
            'price_per_day': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'payment_method': forms.Select(attrs={
                'class': 'form-select'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('ملاحظات إضافية')
            }),
            'id_image_front': forms.HiddenInput(),
            'id_image_back': forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'check_out' in self.fields:
            self.fields['check_out'].required = False

        # Force an explicit choice for payment_method on CREATE (avoid auto-selecting "cash")
        if 'payment_method' in self.fields:
            pm_field = self.fields['payment_method']
            pm_field.required = True
            pm_field.widget.attrs.setdefault('required', 'required')

            choices = list(pm_field.choices)
            if not choices or choices[0][0] != '':
                pm_field.choices = [('', _('اختر طريقة الدفع | Choose payment method'))] + choices

            # On create (new instance + GET), don't preselect the model default.
            if not getattr(self.instance, 'pk', None) and not self.is_bound:
                self.initial['payment_method'] = ''
                pm_field.initial = ''

    def clean(self):
        cleaned = super().clean()
        booking_type = cleaned.get('booking_type') or Reservation.BOOKING_TYPE_NIGHT
        check_in = cleaned.get('check_in')
        check_out = cleaned.get('check_out')
        choice = cleaned.get('early_morning_checkout_choice')

        # Hourly (5 hours) bookings:
        # - Ignore nightly-only checkout logic (date field + early-morning rule)
        # - Model.save() will compute planned_check_out_at and set check_out date for legacy flows
        if booking_type == Reservation.BOOKING_TYPE_HOURLY_5:
            cleaned['booking_type'] = booking_type
            cleaned['check_out'] = None
            cleaned['early_morning_checkout_choice'] = None
            return cleaned

        # Business rule:
        # If check-in time is between 01:00 and 06:00 and staff didn't set check-out date,
        # staff must choose whether checkout is same day 1 PM or next day 1 PM.
        if check_in and not check_out:
            ci_time = check_in.time()
            if time(1, 0) <= ci_time < time(6, 0):
                if not choice:
                    self.add_error(
                        'early_morning_checkout_choice',
                        _('يرجى تحديد موعد الخروج | Please choose checkout'),
                    )
                else:
                    base_date = check_in.date()
                    cleaned['check_out'] = base_date if choice == 'same_day' else (base_date + timedelta(days=1))

        return cleaned


class ReservationRenewForm(forms.Form):
    """Simple form to renew/extend stay by N days."""

    days = forms.IntegerField(
        label=_('عدد الأيام | Days'),
        initial=1,
        validators=[MinValueValidator(1), MaxValueValidator(365)],
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '1',
            'max': '365',
        })
    )

    PAID_NOW_CHOICES = [
        ('yes', _('نعم، تم الدفع الآن | Yes, paid now')),
        ('no', _('لا، لم يتم الدفع الآن | No, not paid now')),
    ]

    paid_now = forms.ChoiceField(
        label=_('هل تم الدفع الآن؟ | Paid now?'),
        choices=PAID_NOW_CHOICES,
        required=False,
        initial='yes',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )


    PAYMENT_METHOD_CHOICES = [
        ('', _('اختر طريقة الدفع | Choose payment method')),
        ('cash', _('نقداً / Cash')),
        ('visa', _('فيزا / Visa')),
        ('bank_transfer', _('تحويل بنكي / Bank Transfer')),
    ]

    payment_method = forms.ChoiceField(
        label=_('طريقة الدفع | Payment method'),
        choices=PAYMENT_METHOD_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=False,
        initial='',
    )

    def clean(self):
        cleaned = super().clean()
        paid_now = (cleaned.get('paid_now') or 'yes')
        cleaned['paid_now'] = paid_now

        if paid_now == 'yes':
            if not cleaned.get('payment_method'):
                self.add_error('payment_method', _('اختر طريقة الدفع | Choose payment method'))
        else:
            # Ignore payment method when not paid now.
            cleaned['payment_method'] = None

        return cleaned


class ReservationLateChargeForm(forms.Form):
    """Employee-driven late checkout charge (available after 3 PM)."""

    CHARGE_TYPE_CHOICES = [
        ('half_day', _('نصف يوم | Half day')),
        ('full_day', _('يوم كامل | Full day')),
        ('extra_day', _('يوم إضافي (تمديد الخروج) | Extra day (extend checkout)')),
        ('custom', _('مبلغ مخصص | Custom amount')),
    ]

    charge_type = forms.ChoiceField(
        label=_('نوع الاحتساب | Charge type'),
        choices=CHARGE_TYPE_CHOICES,
        widget=forms.RadioSelect,
        initial='half_day',
        required=True,
    )

    custom_amount = forms.DecimalField(
        label=_('المبلغ | Amount'),
        required=False,
        min_value=0.01,
        decimal_places=2,
        max_digits=10,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'placeholder': _('مثال: 5.000 | e.g. 5.000'),
        })
    )

    PAID_NOW_CHOICES = [
        ('yes', _('نعم، تم الدفع الآن | Yes, paid now')),
        ('no', _('لا، لم يتم الدفع الآن | No, not paid now')),
    ]

    paid_now = forms.ChoiceField(
        label=_('هل تم الدفع الآن؟ | Paid now?'),
        choices=PAID_NOW_CHOICES,
        required=False,
        initial='yes',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )


    PAYMENT_METHOD_CHOICES = [
        ('', _('اختر طريقة الدفع | Choose payment method')),
        ('cash', _('نقداً / Cash')),
        ('visa', _('فيزا / Visa')),
        ('bank_transfer', _('تحويل بنكي / Bank Transfer')),
    ]

    payment_method = forms.ChoiceField(
        label=_('طريقة الدفع | Payment method'),
        choices=PAYMENT_METHOD_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=False,
        initial='',
    )

    def clean(self):
        cleaned = super().clean()
        paid_now = (cleaned.get('paid_now') or 'yes')
        cleaned['paid_now'] = paid_now

        charge_type = cleaned.get('charge_type')
        custom_amount = cleaned.get('custom_amount')

        if charge_type == 'custom' and not custom_amount:
            self.add_error('custom_amount', _('يرجى إدخال مبلغ مخصص | Please enter a custom amount'))

        if paid_now == 'yes':
            if not cleaned.get('payment_method'):
                self.add_error('payment_method', _('اختر طريقة الدفع | Choose payment method'))
        else:
            cleaned['payment_method'] = None

        return cleaned

