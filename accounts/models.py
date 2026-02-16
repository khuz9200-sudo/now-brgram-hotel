"""
User and Permission Models
"""
from django.contrib.auth.models import AbstractUser, Group
from django.db import models
from django.utils.translation import gettext_lazy as _


class GroupMeta(models.Model):
    """
    Extension for Django Group to support JSON permissions
    """
    group = models.OneToOneField(Group, on_delete=models.CASCADE, related_name='groupmeta')
    permissions = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('الصلاحيات / Permissions')
    )
    
    def __str__(self):
        return f"Meta for {self.group.name}"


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
            
        # 1. Check user-specific permission override
        if self.permissions.get(permission_key):
            return True
            
        # 2. Check group permissions
        # Use simple iteration to avoid duplicate queries if groups are prefetched
        for group in self.groups.all():
            if hasattr(group, 'groupmeta'):
                if group.groupmeta.permissions.get(permission_key):
                    return True
                    
        return False
    
    def get_default_permissions(self):
        """
        Get default permissions based on role
        """
        if self.role == 'admin':
            return {
                'view_dashboard': True,
                # Users
                'view_user': True, 'add_user': True, 'change_user': True, 'delete_user': True,
                # Guests
                'view_guest': True, 'add_guest': True, 'change_guest': True, 'delete_guest': True,
                # Rooms
                'view_room': True, 'add_room': True, 'change_room': True, 'delete_room': True,
                # Reservations
                'view_reservation': True, 'add_reservation': True, 'change_reservation': True, 'delete_reservation': True,
                # Invoices
                'view_invoice': True, 'add_invoice': True, 'change_invoice': True, 'delete_invoice': True,
                # Expenses
                'view_expense': True, 'add_expense': True, 'change_expense': True, 'delete_expense': True,
                # Reports
                'view_reports': True, 'print_reports': True, 'export_reports': True,
                # Settings
                'view_settings': True, 'change_settings': True, 'delete_data': True, 'export_data': True,
                # Templates
                'open_invoice_template': True,
                'open_reservation_template': True,
                'open_guest_template': True,
                'open_expense_template': True,
                'open_report_template': True,
            }
        elif self.role == 'manager':
            return {
                'view_dashboard': True,
                # Users - No access
                'view_user': False, 'add_user': False, 'change_user': False, 'delete_user': False,
                # Guests - Full
                'view_guest': True, 'add_guest': True, 'change_guest': True, 'delete_guest': True,
                # Rooms - Full
                'view_room': True, 'add_room': True, 'change_room': True, 'delete_room': True,
                # Reservations - Full
                'view_reservation': True, 'add_reservation': True, 'change_reservation': True, 'delete_reservation': True,
                # Invoices - Full
                'view_invoice': True, 'add_invoice': True, 'change_invoice': True, 'delete_invoice': True,
                # Expenses - Full
                'view_expense': True, 'add_expense': True, 'change_expense': True, 'delete_expense': True,
                # Reports
                'view_reports': True, 'print_reports': True, 'export_reports': True,
                # Settings - No access
                'view_settings': False, 'change_settings': False, 'delete_data': False, 'export_data': True,
                # Templates
                'open_invoice_template': True, 'open_reservation_template': True, 'open_guest_template': True, 
                'open_expense_template': True, 'open_report_template': True,
            }
        else:  # employee
            return {
                'view_dashboard': True,
                # Users
                'view_user': False, 'add_user': False, 'change_user': False, 'delete_user': False,
                # Guests - Add/View/Edit
                'view_guest': True, 'add_guest': True, 'change_guest': True, 'delete_guest': False,
                # Rooms - View only
                'view_room': True, 'add_room': False, 'change_room': False, 'delete_room': False,
                # Reservations - Add/View/Edit
                'view_reservation': True, 'add_reservation': True, 'change_reservation': True, 'delete_reservation': False,
                # Invoices - No access
                'view_invoice': False, 'add_invoice': False, 'change_invoice': False, 'delete_invoice': False,
                # Expenses - No access
                'view_expense': False, 'add_expense': False, 'change_expense': False, 'delete_expense': False,
                # Reports
                'view_reports': False, 'print_reports': False, 'export_reports': False,
                # Settings
                'view_settings': False, 'change_settings': False, 'delete_data': False, 'export_data': False,
                # Templates
                'open_invoice_template': False, 'open_reservation_template': False, 'open_guest_template': False,
                'open_expense_template': False, 'open_report_template': False,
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

