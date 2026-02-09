"""
Core Models: Building, Room, SystemSettings
"""
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.core.validators import MinValueValidator
from decimal import Decimal


class Building(models.Model):
    """
    Building model for managing multiple buildings
    """
    name_ar = models.CharField(
        max_length=100,
        verbose_name=_('الاسم بالعربية / Name (Arabic)')
    )
    
    name_en = models.CharField(
        max_length=100,
        verbose_name=_('الاسم بالإنجليزية / Name (English)')
    )
    
    code = models.CharField(
        max_length=10,
        unique=True,
        verbose_name=_('الرمز / Code'),
        help_text=_('رمز فريد للمبنى / Unique building code')
    )
    
    address = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('العنوان / Address')
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name=_('نشط / Active')
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('تاريخ الإنشاء / Created At'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('تاريخ التحديث / Updated At'))
    
    class Meta:
        verbose_name = _('مبنى / Building')
        verbose_name_plural = _('المباني / Buildings')
        ordering = ['code']
    
    def __str__(self):
        return f"{self.name_ar} ({self.code})"
    
    def get_name(self, language='ar'):
        """Get building name in specified language"""
        return self.name_ar if language == 'ar' else self.name_en
    
    @property
    def total_rooms(self):
        """Get total number of rooms in building"""
        return self.rooms.count()
    
    @property
    def available_rooms(self):
        """Get number of available rooms"""
        return self.rooms.filter(status='available').count()


class Room(models.Model):
    """
    Room model for managing hotel rooms
    """
    STATUS_CHOICES = [
        ('available', _('متاح / Available')),
        ('occupied', _('مشغول / Occupied')),
        ('cleaning', _('قيد التنظيف / Cleaning')),
        ('maintenance', _('صيانة / Maintenance')),
        ('reserved', _('محجوز / Reserved')),
    ]
    
    ROOM_TYPE_CHOICES = [
        ('single', _('فردية / Single')),
        ('double', _('مزدوجة / Double')),
        ('suite', _('جناح / Suite')),
        ('family', _('عائلية / Family')),
    ]
    
    building = models.ForeignKey(
        Building,
        on_delete=models.CASCADE,
        related_name='rooms',
        verbose_name=_('المبنى / Building')
    )
    
    room_number = models.CharField(
        max_length=10,
        verbose_name=_('رقم الغرفة / Room Number')
    )
    
    room_type = models.CharField(
        max_length=20,
        choices=ROOM_TYPE_CHOICES,
        default='single',
        verbose_name=_('نوع الغرفة / Room Type')
    )
    
    floor = models.IntegerField(
        default=1,
        verbose_name=_('الطابق / Floor')
    )
    
    price_per_day = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name=_('السعر اليومي / Price per Day')
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='available',
        verbose_name=_('الحالة / Status')
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('الوصف / Description')
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('تاريخ الإنشاء / Created At'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('تاريخ التحديث / Updated At'))
    
    class Meta:
        verbose_name = _('غرفة / Room')
        verbose_name_plural = _('الغرف / Rooms')
        ordering = ['building', 'room_number']
        unique_together = ['building', 'room_number']
    
    def __str__(self):
        return f"{self.building.code}-{self.room_number}"

    def get_active_reservation(self):
        """Get the active (not checked out) reservation for this room"""

        # Active reservation should be based on actual (real) checkout, not planned check_out.
        # Otherwise extending check_out would incorrectly make the reservation appear inactive.
        return (
            self.reservations
            .filter(actual_check_out__isnull=True)
            .order_by('-check_in', '-created_at')
            .first()
        )


    def get_current_reservation(self):
        """Get a reservation that has started (today or earlier) and is not checked out.

        Used for UI actions like Renew/Checkout so they only appear when a guest should
        actually be in the room (not a future reservation).
        """
        # NOTE:
        # Avoid SQLite `__date` lookups on DateTimeField (e.g. check_in__date__lte)
        # because they rely on Django's custom SQLite functions and may crash with:
        # "OperationalError: user-defined function raised exception".
        # Also, we want *started* reservations only (check_in <= now).
        local_now = timezone.localtime(timezone.now())
        return (
            self.reservations
            .filter(actual_check_out__isnull=True, check_in__lte=local_now)
            .order_by('-check_in', '-created_at')
            .first()
        )


class SystemSettings(models.Model):
    """
    System-wide settings (Singleton model)
    """
    # Company Information
    company_name_ar = models.CharField(
        max_length=200,
        default='فندق برجرام',
        verbose_name=_('اسم الشركة بالعربية / Company Name (Arabic)')
    )

    company_name_en = models.CharField(
        max_length=200,
        default='Brgram Hotel',
        verbose_name=_('اسم الشركة بالإنجليزية / Company Name (English)')
    )

    logo = models.ImageField(
        upload_to='company/',
        blank=True,
        null=True,
        verbose_name=_('شعار الشركة / Company Logo')
    )

    address_ar = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('العنوان بالعربية / Address (Arabic)')
    )

    address_en = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('العنوان بالإنجليزية / Address (English)')
    )

    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name=_('رقم الهاتف / Phone Number')
    )

    email = models.EmailField(
        blank=True,
        null=True,
        verbose_name=_('البريد الإلكتروني / Email')
    )

    tax_number = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name=_('الرقم الضريبي / Tax Number')
    )

    # Centralization settings
    centralized_accounting = models.BooleanField(
        default=True,
        verbose_name=_('محاسبة مركزية / Centralized Accounting')
    )

    centralized_reports = models.BooleanField(
        default=True,
        verbose_name=_('تقارير مركزية / Centralized Reports')
    )

    centralized_invoices = models.BooleanField(
        default=False,
        verbose_name=_('فواتير مركزية / Centralized Invoices')
    )

    # Feature visibility
    visible_features = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('الميزات المرئية / Visible Features'),
        help_text=_('التحكم في إظهار/إخفاء ميزات النظام / Control feature visibility')
    )

    # Print Settings
    print_settings = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('إعدادات الطباعة / Print Settings'),
        help_text=_('إعدادات الطباعة والهوامش والرؤوس والتذييلات / Print margins, headers, footers')
    )

    # Tax and fees
    tax_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('15.00'),
        verbose_name=_('نسبة الضريبة / Tax Percentage')
    )
    
    municipal_fees = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('الرسوم البلدية / Municipal Fees')
    )
    
    # Default language
    default_language = models.CharField(
        max_length=5,
        choices=[('ar', 'العربية'), ('en', 'English')],
        default='ar',
        verbose_name=_('اللغة الافتراضية / Default Language')
    )
    
    # Company information
    company_name_ar = models.CharField(
        max_length=200,
        default='فندق برجرام',
        verbose_name=_('اسم الشركة بالعربية / Company Name (Arabic)')
    )
    
    company_name_en = models.CharField(
        max_length=200,
        default='Brgram Hotel',
        verbose_name=_('اسم الشركة بالإنجليزية / Company Name (English)')
    )

    tax_number = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name=_('الرقم الضريبي / Tax Number')
    )

    phone = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name=_('الهاتف / Phone')
    )

    email = models.EmailField(
        blank=True,
        null=True,
        verbose_name=_('البريد الإلكتروني / Email')
    )

    logo = models.ImageField(
        upload_to='company/',
        blank=True,
        null=True,
        verbose_name=_('الشعار / Logo')
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('تاريخ الإنشاء / Created At'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('تاريخ التحديث / Updated At'))

    class Meta:
        verbose_name = _('إعدادات النظام / System Settings')
        verbose_name_plural = _('إعدادات النظام / System Settings')

    def __str__(self):
        return "System Settings"

    def save(self, *args, **kwargs):
        """Ensure only one instance exists (Singleton pattern)"""
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        """Load or create the singleton instance"""
        obj, created = cls.objects.get_or_create(pk=1)
        return obj

