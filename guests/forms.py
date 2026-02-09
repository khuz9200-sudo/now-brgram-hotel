"""
Forms for guests app
"""
from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Guest


class GuestForm(forms.ModelForm):
    """
    Form for creating and editing guests
    """
    class Meta:
        model = Guest
        fields = [
            'name_ar', 'tribe', 'gender', 'phone',
            'id_type', 'id_number', 'date_of_birth', 'id_issue_date',
            'id_expiry_date', 'nationality', 'address', 'notes'
        ]
        widgets = {
            'name_ar': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('أدخل الاسم')
            }),
            'tribe': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('القبيلة')
            }),
            'gender': forms.Select(attrs={
                'class': 'form-select'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+966 XX XXX XXXX'
            }),
            'id_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'id_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('رقم الهوية أو جواز السفر')
            }),
            'date_of_birth': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'id_issue_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'id_expiry_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'nationality': forms.Select(attrs={
                'class': 'form-select'
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('العنوان الكامل')
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('ملاحظات إضافية')
            }),
        }

