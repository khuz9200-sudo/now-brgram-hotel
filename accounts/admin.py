"""
Admin configuration for accounts app
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, AuditLog


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Custom User Admin
    """
    list_display = ['username', 'email', 'role', 'language_preference', 'is_active', 'date_joined']
    list_filter = ['role', 'is_active', 'language_preference']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        (_('معلومات إضافية / Additional Info'), {
            'fields': ('role', 'language_preference', 'phone', 'permissions')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (_('معلومات إضافية / Additional Info'), {
            'fields': ('role', 'language_preference', 'phone', 'permissions')
        }),
    )


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """
    Audit Log Admin
    """
    list_display = ['user', 'action', 'model_name', 'object_id', 'timestamp']
    list_filter = ['action', 'model_name', 'timestamp']
    search_fields = ['user__username', 'model_name']
    readonly_fields = ['user', 'action', 'model_name', 'object_id', 'changes', 'ip_address', 'timestamp']
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

