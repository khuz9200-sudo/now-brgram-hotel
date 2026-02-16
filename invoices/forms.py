from django import forms
from django.utils.translation import gettext_lazy as _
from .models import InvoiceItem

class InvoiceItemForm(forms.ModelForm):
    class Meta:
        model = InvoiceItem
        fields = ['description_ar', 'description_en', 'quantity', 'unit_price']
        widgets = {
            'description_ar': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('الوصف بالعربية')}),
            'description_en': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('Description (English)')}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }
