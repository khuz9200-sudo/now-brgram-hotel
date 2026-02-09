"""
Admin configuration for invoices app
"""
from django.contrib import admin
from .models import Invoice, InvoiceItem


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 1


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'reservation', 'invoice_date', 'total', 'language']
    list_filter = ['invoice_type', 'language', 'invoice_date']
    search_fields = ['invoice_number', 'reservation__guest__name_ar']
    date_hierarchy = 'invoice_date'
    readonly_fields = ['invoice_number', 'created_at', 'updated_at']
    inlines = [InvoiceItemInline]


@admin.register(InvoiceItem)
class InvoiceItemAdmin(admin.ModelAdmin):
    list_display = ['invoice', 'description_ar', 'quantity', 'unit_price', 'total']
    list_filter = ['invoice']
    search_fields = ['description_ar', 'description_en']

