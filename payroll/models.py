"""
Payroll Models: Employee, Salary, Deduction
"""
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.core.validators import MinValueValidator
from decimal import Decimal
from accounts.models import User


class Employee(models.Model):
    """
    Employee model for payroll management
    """
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='employee_profile',
        verbose_name=_('المستخدم / User')
    )
    
    bank_account_number = models.CharField(
        max_length=50,
        verbose_name=_('رقم الحساب البنكي / Bank Account Number')
    )
    
    bank_name = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_('اسم البنك / Bank Name')
    )
    
    base_salary = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name=_('الراتب الأساسي / Base Salary')
    )
    
    position = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_('المنصب / Position')
    )
    
    hire_date = models.DateField(
        verbose_name=_('تاريخ التوظيف / Hire Date')
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name=_('نشط / Active')
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('موظف / Employee')
        verbose_name_plural = _('الموظفون / Employees')
        ordering = ['user__first_name']
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.position}"


class Salary(models.Model):
    """
    Salary model for tracking employee salaries
    """
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='salaries',
        verbose_name=_('الموظف / Employee')
    )
    
    month = models.DateField(
        verbose_name=_('الشهر / Month')
    )
    
    base_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name=_('المبلغ الأساسي / Base Amount')
    )
    
    bonus = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_('المكافأة / Bonus')
    )
    
    total_deductions = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_('إجمالي الخصومات / Total Deductions')
    )
    
    net_salary = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name=_('الراتب الصافي / Net Salary')
    )
    
    payment_date = models.DateField(
        null=True,
        blank=True,
        verbose_name=_('تاريخ الدفع / Payment Date')
    )
    
    is_paid = models.BooleanField(
        default=False,
        verbose_name=_('مدفوع / Paid')
    )
    
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('ملاحظات / Notes')
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('راتب / Salary')
        verbose_name_plural = _('الرواتب / Salaries')
        ordering = ['-month']
        unique_together = ['employee', 'month']
    
    def __str__(self):
        return f"{self.employee.user.get_full_name()} - {self.month}"


class Deduction(models.Model):
    """
    Deduction model for tracking salary deductions
    """
    DEDUCTION_TYPE_CHOICES = [
        ('tax', _('ضريبة / Tax')),
        ('insurance', _('تأمين / Insurance')),
        ('loan', _('قرض / Loan')),
        ('other', _('أخرى / Other')),
    ]
    
    salary = models.ForeignKey(
        Salary,
        on_delete=models.CASCADE,
        related_name='deductions',
        verbose_name=_('الراتب / Salary')
    )
    
    deduction_type = models.CharField(
        max_length=20,
        choices=DEDUCTION_TYPE_CHOICES,
        verbose_name=_('نوع الخصم / Deduction Type')
    )
    
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name=_('المبلغ / Amount')
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('الوصف / Description')
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = _('خصم / Deduction')
        verbose_name_plural = _('الخصومات / Deductions')
    
    def __str__(self):
        return f"{self.get_deduction_type_display()} - {self.amount}"

