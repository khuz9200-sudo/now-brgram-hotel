"""
Reservation Model
"""
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.core.validators import MinValueValidator
from django.conf import settings
from decimal import Decimal
from datetime import timedelta


class Reservation(models.Model):
    """
    Reservation model for managing room bookings
    """
    PAYMENT_METHOD_CHOICES = [
        ('cash', _('نقداً / Cash')),
        ('visa', _('فيزا / Visa')),
        ('bank_transfer', _('تحويل بنكي / Bank Transfer')),
        ('unpaid', _('غير مدفوع / Not Paid')),
    ]

    # Booking types
    BOOKING_TYPE_NIGHT = 'night'
    BOOKING_TYPE_HOURLY_5 = 'hourly_5'
    BOOKING_TYPE_CHOICES = [
        (BOOKING_TYPE_NIGHT, _('ليلة / Night')),
        (BOOKING_TYPE_HOURLY_5, _('5 ساعات / 5 Hours')),
    ]
    
    # Guest and Room
    guest = models.ForeignKey(
        'guests.Guest',
        on_delete=models.PROTECT,
        related_name='reservations',
        verbose_name=_('النزيل / Guest')
    )
    
    room = models.ForeignKey(
        'core.Room',
        on_delete=models.PROTECT,
        related_name='reservations',
        verbose_name=_('الغرفة / Room')
    )
    
    # Dates
    booking_type = models.CharField(
        max_length=20,
        choices=BOOKING_TYPE_CHOICES,
        default=BOOKING_TYPE_NIGHT,
        verbose_name=_('نوع الحجز / Booking Type'),
    )

    check_in = models.DateTimeField(
        verbose_name=_('تاريخ ووقت الدخول / Check-in Date & Time')
    )

    check_out = models.DateField(
        null=True,
        blank=True,
        verbose_name=_('تاريخ الخروج / Check-out Date')
    )

    # For hourly bookings (e.g., 5 hours)
    planned_check_out_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('وقت انتهاء الحجز (بالساعات) / Hourly Planned End'),
    )
    
    actual_check_in = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('وقت الدخول الفعلي / Actual Check-in')
    )
    
    actual_check_out = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('وقت الخروج الفعلي / Actual Check-out')
    )
    
    # Pricing
    price_per_day = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name=_('السعر اليومي / Price per Day')
    )
    
    number_of_guests = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name=_('عدد النزلاء / Number of Guests')
    )
    
    discount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_('الخصم / Discount')
    )
    
    additional_charges = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_('رسوم إضافية / Additional Charges')
    )

    # Payment Method
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='cash',
        verbose_name=_('طريقة الدفع / Payment Method')
    )
    
    # Notes
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('ملاحظات / Notes')
    )

    id_image_front = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('صورة الهوية الأمامية / ID Front Image')
    )

    id_image_back = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('صورة الهوية الخلفية / ID Back Image')
    )

    id_image_combined = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('صورة الهوية المجمعة / Combined ID Image')
    )
    
    # Metadata
    created_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_reservations',
        verbose_name=_('أنشئ بواسطة / Created By')
    )

    modified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='modified_reservations',
        verbose_name=_('آخر تعديل بواسطة / Last Modified By')
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('تاريخ الإنشاء / Created At')
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('تاريخ التحديث / Updated At')
    )

    modified_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('تاريخ آخر تعديل / Last Modified At')
    )
    
    class Meta:
        verbose_name = _('حجز / Reservation')
        verbose_name_plural = _('الحجوزات / Reservations')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['check_in', 'check_out']),
        ]
    
    def __str__(self):
        check_out_display = self.check_out if self.check_out else _('غير محدد / N/A')
        return f"{self.guest.name_ar} - {self.room} ({self.check_in} to {check_out_display})"
    
    @property
    def duration_days(self):
        """Calculate duration in days"""
        if not self.check_out:
            return 1
        check_in_date = self.check_in.date() if hasattr(self.check_in, 'date') else self.check_in
        days = (self.check_out - check_in_date).days
        return days if days > 0 else 1

    @property
    def is_hourly_booking(self):
        return self.booking_type == self.BOOKING_TYPE_HOURLY_5

    @property
    def planned_end_at(self):
        """Planned end datetime for hourly bookings (None for nightly bookings)."""
        return self.planned_check_out_at if self.is_hourly_booking else None
    
    @property
    def subtotal(self):
        """Calculate subtotal before tax"""
        return (self.price_per_day * self.duration_days) - self.discount + self.additional_charges
    
    @property
    def total_amount(self):
        """Calculate total amount including tax"""
        from core.models import SystemSettings
        settings = SystemSettings.load()
        tax = self.subtotal * (settings.tax_percentage / 100)
        return self.subtotal + tax
    
    def save(self, *args, **kwargs):
        """Override save to set default price"""
        # Set price_per_day from room if not set
        if not self.price_per_day:
            self.price_per_day = self.room.price_per_day

        # Keep hourly booking timing consistent
        if self.booking_type == self.BOOKING_TYPE_HOURLY_5 and self.check_in:
            # Fixed-duration hourly booking (5 hours)
            self.planned_check_out_at = self.check_in + timedelta(hours=5)
            # Maintain check_out date for legacy date-based flows/filters
            self.check_out = self.planned_check_out_at.date()
        else:
            # Night bookings do not use planned_check_out_at
            self.planned_check_out_at = None

        super().save(*args, **kwargs)


class ReservationEditLog(models.Model):
    """
    Track reservation edits
    """
    reservation = models.ForeignKey(
        Reservation,
        on_delete=models.CASCADE,
        related_name='edit_logs',
        verbose_name=_('الحجز / Reservation')
    )
    edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reservation_edit_logs',
        verbose_name=_('تم التعديل بواسطة / Edited By')
    )
    edited_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('تاريخ التعديل / Edited At')
    )
    note = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name=_('ملاحظة / Note')
    )

    class Meta:
        verbose_name = _('سجل تعديل الحجز / Reservation Edit Log')
        verbose_name_plural = _('سجلات تعديل الحجوزات / Reservation Edit Logs')
        ordering = ['-edited_at']

