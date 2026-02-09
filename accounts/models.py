"""
User and Permission Models
"""
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class PermissionProxy:
    """
    Helper class to allow template access to permissions as properties
    """
    def __init__(self, user):
        self.user = user

    def __getattr__(self, name):
        return self.user.check_permission(name)


class User(AbstractUser):
    """
    Custom User model with role-based permissions
    """
    ROLE_CHOICES = [
        ('admin', _('مدير النظام / System Admin')),
        ('manager', _('مسؤول النظام / Manager')),
        ('employee', _('موظف / Employee')),
    ]
    
    LANGUAGE_CHOICES = [
        ('ar', _('العربية')),
        ('en', _('English')),
    ]
    
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='employee',
        verbose_name=_('الدور / Role')
    )
    
    language_preference = models.CharField(
        max_length=5,
        choices=LANGUAGE_CHOICES,
        default='ar',
        verbose_name=_('اللغة المفضلة / Preferred Language')
    )
    
    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name=_('رقم الهاتف / Phone')
    )
    
    # JSON field for granular permissions
    permissions = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('الصلاحيات / Permissions'),
        help_text=_('صلاحيات مخصصة للمستخدم / Custom user permissions')
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('تاريخ الإنشاء / Created At'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('تاريخ التحديث / Updated At'))
    
    class Meta:
        verbose_name = _('مستخدم / User')
        verbose_name_plural = _('المستخدمون / Users')
        ordering = ['-date_joined']
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    @property
    def has_permission(self):
        """
        Return a proxy object for template access to permissions
        """
        return PermissionProxy(self)

    def check_permission(self, permission_key):
        """
        Check if user has a specific permission
        (Used internally and in views)
        """
        if self.role == 'admin':
            return True

        return self.permissions.get(permission_key, False)
    
    def get_default_permissions(self):
        """
        Get default permissions based on role
        """
        if self.role == 'admin':
            return {
                'view_dashboard': True,
                'manage_users': True,
                'manage_guests': True,
                'manage_reservations': True,
                'manage_invoices': True,
                'manage_expenses': True,
                'view_reports': True,
                'manage_settings': True,
                'delete_data': True,
                'export_data': True,
            }
        elif self.role == 'manager':
            return {
                'view_dashboard': True,
                'manage_users': False,
                'manage_guests': True,
                'manage_reservations': True,
                'manage_invoices': True,
                'manage_expenses': True,
                'view_reports': True,
                'manage_settings': False,
                'delete_data': False,
                'export_data': True,
            }
        else:  # employee
            return {
                'view_dashboard': True,
                'manage_users': False,
                'manage_guests': True,
                'manage_reservations': True,
                'manage_invoices': False,
                'manage_expenses': False,
                'view_reports': False,
                'manage_settings': False,
                'delete_data': False,
                'export_data': False,
            }
    
    def save(self, *args, **kwargs):
        """
        Override save to set default permissions if not set
        """
        if not self.permissions:
            self.permissions = self.get_default_permissions()
        super().save(*args, **kwargs)


class AuditLog(models.Model):
    """
    Audit log for tracking all system changes
    """
    ACTION_CHOICES = [
        ('create', _('إنشاء / Create')),
        ('update', _('تحديث / Update')),
        ('delete', _('حذف / Delete')),
        ('view', _('عرض / View')),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name=_('المستخدم / User')
    )
    
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        verbose_name=_('الإجراء / Action')
    )
    
    model_name = models.CharField(
        max_length=100,
        verbose_name=_('اسم النموذج / Model Name')
    )
    
    object_id = models.IntegerField(
        null=True,
        blank=True,
        verbose_name=_('معرف الكائن / Object ID')
    )
    
    changes = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('التغييرات / Changes')
    )
    
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name=_('عنوان IP / IP Address')
    )
    
    timestamp = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('الوقت / Timestamp')
    )
    
    class Meta:
        verbose_name = _('سجل التدقيق / Audit Log')
        verbose_name_plural = _('سجلات التدقيق / Audit Logs')
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.user} - {self.action} - {self.model_name} - {self.timestamp}"

