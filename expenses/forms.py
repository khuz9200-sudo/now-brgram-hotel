"""
Forms for expenses app
"""
from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Expense, ExpenseCategory


class ExpenseCategoryWithOtherField(forms.ModelChoiceField):
    """ModelChoiceField that accepts a special sentinel value ('other')."""

    def to_python(self, value):
        if value in self.empty_values:
            return None
        if value == 'other':
            return 'other'
        return super().to_python(value)


class ExpenseForm(forms.ModelForm):
    """
    Form for creating and editing expenses
    """
    category = ExpenseCategoryWithOtherField(
        queryset=ExpenseCategory.objects.none(),
        required=True,
        label=_('الفئة / Category'),
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'id_category_select'
        }),
    )

    # Custom field for "Other" category
    other_category_name = forms.CharField(
        label=_('اسم الفئة الأخرى / Other Category Name'),
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('أدخل اسم الفئة الجديدة / Enter new category name'),
            'style': 'display: none;'
        })
    )

    class Meta:
        model = Expense
        fields = [
            'category', 'description', 'amount',
            'payment_method', 'expense_date', 'receipt', 'notes'
        ]
        widgets = {
            'category': forms.Select(attrs={
                'class': 'form-select',
                'id': 'id_category_select'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('وصف المصروف')
            }),
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.001',
                'min': '0',
                'placeholder': '0.000'
            }),
            'payment_method': forms.Select(attrs={
                'class': 'form-select'
            }),
            'expense_date': forms.DateInput(format='%d/%m/%Y', attrs={
                'class': 'form-control',
                'type': 'text',
                'placeholder': 'dd/mm/yyyy'
            }),
            'receipt': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*,.pdf'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': _('ملاحظات إضافية')
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add "Other" option to category choices
        field = self.fields['category']
        field.queryset = ExpenseCategory.objects.filter(is_active=True)
        # Display both Arabic and English names
        field.label_from_instance = lambda obj: f"{obj.name_ar} | {obj.name_en}"

        # Keep the model choices and append an extra "Other" option.
        field.choices = list(field.choices) + [('other', _('أخرى / Other'))]
        
        # Add help text for receipt field
        receipt_field = self.fields.get('receipt')
        if receipt_field:
            receipt_field.help_text = _('يمكن رفع صور بأي حجم - سيتم ضغطها تلقائياً لـ 300 KB | Upload any size - will be automatically compressed to 300 KB')

    def clean(self):
        cleaned_data = super().clean()
        category = cleaned_data.get('category')
        other_category_name = cleaned_data.get('other_category_name')

        # If the category field already has errors, it may be missing from cleaned_data.
        if category is None:
            return cleaned_data

        # If "Other" is selected, validate that a name is provided
        if category == 'other':
            if not other_category_name or other_category_name.strip() == '':
                # Prevent ModelForm's _post_clean from trying to assign the sentinel
                # string 'other' to the FK field (would raise ValueError).
                cleaned_data['category'] = None
                self.add_error(
                    'other_category_name',
                    _('يجب إدخال اسم الفئة الجديدة / Please enter a name for the new category')
                )
                return cleaned_data
            # Create or get the "Other" category
            other_cat, created = ExpenseCategory.objects.get_or_create(
                code='other',
                defaults={
                    'name_ar': other_category_name,
                    'name_en': other_category_name,
                    'is_active': True
                }
            )
            # If category already exists, update its name
            if not created:
                other_cat.name_ar = other_category_name
                other_cat.name_en = other_category_name
                other_cat.save()
            # Update the category in cleaned data
            cleaned_data['category'] = other_cat
        else:
            # Normal categories: the field usually returns an ExpenseCategory instance.
            if isinstance(category, ExpenseCategory):
                cleaned_data['category'] = category
            else:
                # Fallback if something provided an ID-like value.
                try:
                    cleaned_data['category'] = ExpenseCategory.objects.get(id=int(category))
                except (TypeError, ValueError, ExpenseCategory.DoesNotExist):
                    raise forms.ValidationError(_('فئة غير صحيحة / Invalid category'))

        return cleaned_data

