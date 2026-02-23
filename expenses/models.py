"""
Expense Models
"""
from django.db import models
from django.utils.translation import gettext_lazy as _
from decimal import Decimal
from django.utils import timezone
from django.conf import settings
from .image_compression import ImageCompressor
import logging

logger = logging.getLogger(__name__)


class ExpenseCategory(models.Model):
    """
    Expense categories for better organization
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
        max_length=20,
        unique=True,
        verbose_name=_('الرمز / Code')
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name=_('نشط / Active')
    )
    
    class Meta:
        verbose_name = _('فئة المصروف / Expense Category')
        verbose_name_plural = _('فئات المصاريف / Expense Categories')
        ordering = ['name_ar']
    
    def __str__(self):
        return f"{self.name_ar} | {self.name_en}"
    
    def get_name(self, language='ar'):
        """Get category name in specified language"""
        return self.name_ar if language == 'ar' else self.name_en


class Expense(models.Model):
    """
    Expense model for tracking all expenses
    """
    PAYMENT_METHOD_CHOICES = [
        ('cash', _('نقدي / Cash')),
        ('card', _('بطاقة / Card')),
        ('bank_transfer', _('تحويل بنكي / Bank Transfer')),
        ('cheque', _('شيك / Cheque')),
        ('custody', _('عهدة / Custody (Petty Cash)')),
    ]
    

    # Category
    category = models.ForeignKey(
        ExpenseCategory,
        on_delete=models.PROTECT,
        related_name='expenses',
        verbose_name=_('الفئة / Category')
    )
    
    # Description
    description = models.TextField(
        verbose_name=_('الوصف / Description')
    )
    
    # Amount
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        verbose_name=_('المبلغ / Amount')
    )
    
    # Payment
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='cash',
        verbose_name=_('طريقة الدفع / Payment Method')
    )
    
    # Date
    expense_date = models.DateField(
        default=timezone.now,
        verbose_name=_('تاريخ المصروف / Expense Date')
    )
    
    # Receipt
    receipt = models.FileField(
        upload_to='expenses/receipts/',
        null=True,
        blank=True,
        verbose_name=_('الإيصال / Receipt')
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
        related_name='created_expenses',
        verbose_name=_('أنشئ بواسطة / Created By')
    )

    modified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='modified_expenses',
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
        verbose_name = _('مصروف / Expense')
        verbose_name_plural = _('المصاريف / Expenses')
        ordering = ['-expense_date', '-created_at']
        indexes = [
            models.Index(fields=['expense_date']),
        ]

    def __str__(self):
        return f"{self.category.name_ar} - {self.amount}"
    
    def save(self, *args, **kwargs):
        """
        ضغط الصورة تلقائياً عند الحفظ
        """
        # ضغط الصورة إذا كانت موجودة
        if self.receipt and (not self.pk or self._state.adding or 'receipt' in self.get_dirty_fields()):
            try:
                compressor = ImageCompressor()
                compressed_file, original_size, compressed_size, was_compressed = compressor.compress_image(
                    self.receipt
                )
                
                if compressed_file:
                    self.receipt = compressed_file
                    
                    # تسجيل معلومات الضغط
                    if was_compressed:
                        logger.info(
                            f"✅ Image compressed for expense: "
                            f"Original: {original_size:.2f}MB → "
                            f"Compressed: {compressed_size:.2f}MB"
                        )
                        
            except Exception as e:
                logger.error(f"❌ Error compressing image: {str(e)}")
                # متابعة بدون الصورة إذا فشل الضغط
                pass
        
        super().save(*args, **kwargs)
    
    def get_dirty_fields(self):
        """الحصول على الحقول المعدلة"""
        if not self.pk:
            return set()
        
        existing = Expense.objects.filter(pk=self.pk).values()[0]
        dirty_fields = set()
        
        for field in self._meta.fields:
            if field.name not in existing or str(getattr(self, field.name)) != str(existing.get(field.name)):
                dirty_fields.add(field.name)
        
        return dirty_fields


class MunicipalFee(models.Model):
    """
    Municipal fees tracking
    """

    fee_type = models.CharField(
        max_length=100,
        verbose_name=_('نوع الرسم / Fee Type')
    )
    
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name=_('المبلغ / Amount')
    )
    
    period_start = models.DateField(
        verbose_name=_('بداية الفترة / Period Start')
    )
    
    period_end = models.DateField(
        verbose_name=_('نهاية الفترة / Period End')
    )
    
    paid = models.BooleanField(
        default=False,
        verbose_name=_('مدفوع / Paid')
    )
    
    payment_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_('تاريخ الدفع / Payment Date')
    )
    
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('ملاحظات / Notes')
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('رسم بلدي / Municipal Fee')
        verbose_name_plural = _('الرسوم البلدية / Municipal Fees')
        ordering = ['-period_start']

    def __str__(self):
        return f"{self.fee_type} - {self.amount}"


class ExpenseEditLog(models.Model):
    """
    Track expense edits
    """
    expense = models.ForeignKey(
        Expense,
        on_delete=models.CASCADE,
        related_name='edit_logs',
        verbose_name=_('المصروف / Expense')
    )
    edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='expense_edit_logs',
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
        verbose_name = _('سجل تعديل المصروف / Expense Edit Log')
        verbose_name_plural = _('سجلات تعديل المصاريف / Expense Edit Logs')
        ordering = ['-edited_at']

