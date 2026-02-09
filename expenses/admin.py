"""
Admin configuration for expenses app
"""
from django.contrib import admin
from .models import Expense, ExpenseCategory, MunicipalFee


@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    list_display = ['name_ar', 'name_en', 'code', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name_ar', 'name_en', 'code']


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ['category', 'amount', 'expense_date', 'payment_method', 'created_by']
    list_filter = ['category', 'payment_method', 'expense_date']
    search_fields = ['description']
    date_hierarchy = 'expense_date'
    readonly_fields = ['created_at', 'updated_at']


@admin.register(MunicipalFee)
class MunicipalFeeAdmin(admin.ModelAdmin):
    list_display = ['fee_type', 'amount', 'period_start', 'period_end', 'paid']
    list_filter = ['paid', 'period_start']
    search_fields = ['fee_type']
    date_hierarchy = 'period_start'

