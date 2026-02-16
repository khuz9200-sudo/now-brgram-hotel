from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Employee, Salary, Deduction


class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ['user', 'bank_account_number', 'bank_name', 'base_salary', 'position', 'hire_date', 'is_active']
        widgets = {
            'user': forms.Select(attrs={'class': 'form-select'}),
            'bank_account_number': forms.TextInput(attrs={'class': 'form-control'}),
            'bank_name': forms.TextInput(attrs={'class': 'form-control'}),
            'base_salary': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'position': forms.TextInput(attrs={'class': 'form-control'}),
            'hire_date': forms.DateInput(format='%d/%m/%Y', attrs={'class': 'form-control', 'type': 'text', 'placeholder': 'dd/mm/yyyy'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class SalaryForm(forms.ModelForm):
    class Meta:
        model = Salary
        fields = ['employee', 'month', 'base_amount', 'bonus', 'total_deductions', 'net_salary', 'is_paid', 'payment_date', 'notes']
        widgets = {
            'employee': forms.Select(attrs={'class': 'form-select'}),
            'month': forms.DateInput(format='%d/%m/%Y', attrs={'class': 'form-control', 'type': 'text', 'placeholder': 'dd/mm/yyyy'}),
            'base_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'bonus': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'total_deductions': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'net_salary': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'is_paid': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'payment_date': forms.DateInput(format='%d/%m/%Y', attrs={'class': 'form-control', 'type': 'text', 'placeholder': 'dd/mm/yyyy'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class DeductionForm(forms.ModelForm):
    class Meta:
        model = Deduction
        fields = ['salary', 'deduction_type', 'amount', 'description']
        widgets = {
            'salary': forms.Select(attrs={'class': 'form-select'}),
            'deduction_type': forms.Select(attrs={'class': 'form-select'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

