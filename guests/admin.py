"""
Admin configuration for guests app
"""
from django.contrib import admin
from .models import Guest


@admin.register(Guest)
class GuestAdmin(admin.ModelAdmin):
    list_display = ['name_ar', 'phone', 'id_number', 'nationality', 'created_at']
    list_filter = ['nationality', 'id_type', 'created_at']
    search_fields = ['name_ar', 'name_en', 'phone', 'id_number', 'email']
    date_hierarchy = 'created_at'

