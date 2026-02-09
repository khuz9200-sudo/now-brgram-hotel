"""
Admin configuration for core app
"""
from django.contrib import admin
from .models import Building, Room, SystemSettings


@admin.register(Building)
class BuildingAdmin(admin.ModelAdmin):
    list_display = ['name_ar', 'name_en', 'code', 'is_active', 'total_rooms', 'available_rooms']
    list_filter = ['is_active']
    search_fields = ['name_ar', 'name_en', 'code']


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['room_number', 'building', 'room_type', 'floor', 'price_per_day', 'status']
    list_filter = ['building', 'room_type', 'status']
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

