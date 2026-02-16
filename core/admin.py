"""
Admin configuration for core app
"""
from django.contrib import admin
from .models import Room, SystemSettings


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['room_number', 'room_type', 'floor', 'price_per_day', 'status']
    list_filter = ['room_type', 'status', 'floor']
    search_fields = ['room_number']


@admin.register(SystemSettings)
class SystemSettingsAdmin(admin.ModelAdmin):
    list_display = ['company_name_ar', 'default_language', 'tax_percentage']
    
    def has_add_permission(self, request):
        # Only allow one instance
        return not SystemSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        # Don't allow deletion
        return False

