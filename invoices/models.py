"""
Invoice Models
"""
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from decimal import Decimal
from django.utils import timezone


class Invoice(models.Model):
    """
    Invoice model for billing
    """
    HOTEL_CHOICES = [
        ('hotel1', _('Hotel 1')),
        ('hotel2', _('Hotel 2')),
    ]

    TYPE_CHOICES = [
        ('daily', _('يومي / Daily')),
        ('monthly', _('شهري / Monthly')),
        ('quotation', _('عرض سعر / Quotation')),
    ]
    
    LANGUAGE_CHOICES = [
        ('ar', _('العربية')),
        ('en', _('English')),
    ]
    
    # Invoice Information
    invoice_number = models.CharField(
        max_length=50,
        unique=True,
        verbose_name=_('رقم الفاتورة / Invoice Number')
    )

    hotel_choice = models.CharField(
        max_length=20,
        choices=HOTEL_CHOICES,
        default='hotel1',
        verbose_name=_('الفندق / Hotel')
    )
    
    reservation = models.ForeignKey(
        'reservations.Reservation',
        on_delete=models.PROTECT,
        related_name='invoices',
        verbose_name=_('الحجز / Reservation')
    )

    PAYMENT_METHOD_UNPAID = 'unpaid'
    PAYMENT_METHOD_CHOICES = [
        ('cash', _('نقداً / Cash')),
        ('visa', _('فيزا / Visa')),
        ('bank_transfer', _('تحويل بنكي / Bank Transfer')),
        ('other', _('أخرى / Other')),
        ('unpaid', _('غير مدفوع / Unpaid')),
    ]

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='cash',
        verbose_name=_('طريقة الدفع / Payment Method')
    )

    amount_paid = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_('المبلغ المدفوع / Amount Paid')
    )
    
    remaining_balance = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_('المبلغ المتبقي / Remaining Balance'),
        editable=False
    )
    
    is_fully_paid = models.BooleanField(
        default=False,
        verbose_name=_('تم السداد بالكامل / Fully Paid')
    )


    
    invoice_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default='daily',
        verbose_name=_('نوع الفاتورة / Invoice Type')
    )
    
    language = models.CharField(
        max_length=5,
        choices=LANGUAGE_CHOICES,
        default='ar',
        verbose_name=_('اللغة / Language')
    )
    
    # Dates
    invoice_date = models.DateField(
        default=timezone.now,
        db_index=True,  # PERFORMANCE: Add index for fast date filtering
        verbose_name=_('تاريخ الفاتورة / Invoice Date')
    )
    
    due_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_('تاريخ الاستحقاق / Due Date')
    )
    
    # Amounts
    subtotal = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_('المجموع الفرعي / Subtotal')
    )
    
    tax_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_('الضريبة / Tax Amount')
    )
    
    discount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_('الخصم / Discount')
    )
    
    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_('الإجمالي / Total')
    )

    # Notes
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('ملاحظات / Notes')
    )
    
    # Metadata
    created_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_invoices',
        verbose_name=_('أنشئ بواسطة / Created By')
    )

    modified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='modified_invoices',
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
        verbose_name = _('فاتورة / Invoice')
        verbose_name_plural = _('الفواتير / Invoices')
        ordering = ['-invoice_date', '-created_at']
        # PERFORMANCE: Add indexes for faster filtering
        indexes = [
            models.Index(fields=['-invoice_date', '-invoice_number'], name='idx_invoices_date_num'),
            models.Index(fields=['invoice_date'], name='idx_invoices_date'),
        ]
    
    def __str__(self):
        return f"{self.invoice_number} - {self.reservation.guest.name_ar}"
    
    def calculate_totals(self):
        """Calculate invoice totals from items"""
        items = self.items.all()
        self.subtotal = sum(item.total for item in items)
        
        from core.models import SystemSettings
        settings = SystemSettings.load()
        self.tax_amount = self.subtotal * (settings.tax_percentage / 100)
        self.total = self.subtotal + self.tax_amount - self.discount
        
    def update_payment_status(self):
        """Recalculate paid amount from payment records"""
        total_paid = self.payments.aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
        self.amount_paid = total_paid
        # Save will handle remaining balance and status
        self.save()
        
    def save(self, *args, **kwargs):
        """Override save to generate invoice number and calculate status"""
        if not self.invoice_number:
            # Generate invoice number (per hotel)
            prefix = 'INV'
            if self.hotel_choice == 'hotel2':
                prefix = 'INV-A'

            current_year = timezone.now().year
            last_invoice = Invoice.objects.filter(
                invoice_number__startswith=f'{prefix}-{current_year}-'
            ).order_by('-invoice_number').first()

            if last_invoice:
                last_number = int(last_invoice.invoice_number.split('-')[-1])
                new_number = last_number + 1
            else:
                new_number = 1

            self.invoice_number = f"{prefix}-{current_year}-{new_number:06d}"

        # Ensure total is set
        if self.total is None:
             self.total = Decimal('0.00')
             
        # Auto-calculate remaining balance
        # If amount_paid is None (rare but possible), treat as 0
        current_paid = self.amount_paid if self.amount_paid is not None else Decimal('0.00')
        self.remaining_balance = self.total - current_paid
        
        # Determine fully paid status
        if current_paid >= self.total and self.total > 0:
            self.is_fully_paid = True
        else:
            self.is_fully_paid = False
        
        super().save(*args, **kwargs)


class InvoiceItem(models.Model):
    """
    Invoice line items
    """
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name=_('الفاتورة / Invoice')
    )
    
    description_ar = models.CharField(
        max_length=200,
        verbose_name=_('الوصف بالعربية / Description (Arabic)')
    )
    
    description_en = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name=_('الوصف بالإنجليزية / Description (English)')
    )

    quantity = models.IntegerField(
        default=1,
        verbose_name=_('الكمية / Quantity')
    )

    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name=_('سعر الوحدة / Unit Price')
    )

    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name=_('الإجمالي / Total')
    )

    class Meta:
        verbose_name = _('بند الفاتورة / Invoice Item')
        verbose_name_plural = _('بنود الفاتورة / Invoice Items')

    def __str__(self):
        return f"{self.description_ar} - {self.total}"

    def save(self, *args, **kwargs):
        """Calculate total and update invoice"""
        self.total = self.quantity * self.unit_price
        super().save(*args, **kwargs)
        
        # Update parent invoice totals
        self.invoice.calculate_totals()
        self.invoice.save()

    def delete(self, *args, **kwargs):
        """Update invoice on delete"""
        if self.invoice:
            invoice = self.invoice
            super().delete(*args, **kwargs)
            invoice.calculate_totals()
            invoice.save()
        else:
            super().delete(*args, **kwargs)


class Payment(models.Model):
    """
    Payment transaction model
    """
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name=_('الفاتورة / Invoice')
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name=_('المبلغ / Amount')
    )
    payment_method = models.CharField(
        max_length=50,
        choices=Invoice.PAYMENT_METHOD_CHOICES,
        verbose_name=_('طريقة الدفع / Payment Method')
    )
    payment_date = models.DateField(
        default=timezone.now,
        verbose_name=_('تاريخ الدفع / Payment Date')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('تم الإنشاء / Created At')
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processed_payments',
        verbose_name=_('الموظف / Processed By')
    )
    note = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('ملاحظة / Note')
    )

    class Meta:
        verbose_name = _('دفعة / Payment')
        verbose_name_plural = _('الدفعات / Payments')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.amount} - {self.payment_method}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update parent invoice paid amount
        self.invoice.update_payment_status()

    def delete(self, *args, **kwargs):
        invoice = self.invoice
        super().delete(*args, **kwargs)
        # Update parent invoice paid amount
        invoice.update_payment_status()


class InvoiceEditLog(models.Model):
    """
    Track invoice edits
    """
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='edit_logs',
        verbose_name=_('الفاتورة / Invoice')
    )
    edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='invoice_edit_logs',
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
        verbose_name = _('سجل تعديل فاتورة / Invoice Edit Log')
        verbose_name_plural = _('سجلات تعديل الفواتير / Invoice Edit Logs')
        ordering = ['-edited_at']

