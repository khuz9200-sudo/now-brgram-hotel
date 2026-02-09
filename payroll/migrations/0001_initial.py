# Generated migration for payroll app

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.core.validators
from decimal import Decimal


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Employee',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('bank_account_number', models.CharField(max_length=50, verbose_name='رقم الحساب البنكي / Bank Account Number')),
                ('bank_name', models.CharField(blank=True, max_length=100, null=True, verbose_name='اسم البنك / Bank Name')),
                ('base_salary', models.DecimalField(decimal_places=2, max_digits=10, validators=[django.core.validators.MinValueValidator(Decimal('0.01'))], verbose_name='الراتب الأساسي / Base Salary')),
                ('position', models.CharField(blank=True, max_length=100, null=True, verbose_name='المنصب / Position')),
                ('hire_date', models.DateField(verbose_name='تاريخ التوظيف / Hire Date')),
                ('is_active', models.BooleanField(default=True, verbose_name='نشط / Active')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='employee_profile', to=settings.AUTH_USER_MODEL, verbose_name='المستخدم / User')),
            ],
            options={
                'verbose_name': 'موظف / Employee',
                'verbose_name_plural': 'الموظفون / Employees',
                'ordering': ['user__first_name'],
            },
        ),
        migrations.CreateModel(
            name='Salary',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('month', models.DateField(verbose_name='الشهر / Month')),
                ('base_amount', models.DecimalField(decimal_places=2, max_digits=10, validators=[django.core.validators.MinValueValidator(Decimal('0.01'))], verbose_name='المبلغ الأساسي / Base Amount')),
                ('bonus', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=10, verbose_name='المكافأة / Bonus')),
                ('total_deductions', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=10, verbose_name='إجمالي الخصومات / Total Deductions')),
                ('net_salary', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='الراتب الصافي / Net Salary')),
                ('payment_date', models.DateField(blank=True, null=True, verbose_name='تاريخ الدفع / Payment Date')),
                ('is_paid', models.BooleanField(default=False, verbose_name='مدفوع / Paid')),
                ('notes', models.TextField(blank=True, null=True, verbose_name='ملاحظات / Notes')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('employee', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='salaries', to='payroll.employee', verbose_name='الموظف / Employee')),
            ],
            options={
                'verbose_name': 'راتب / Salary',
                'verbose_name_plural': 'الرواتب / Salaries',
                'ordering': ['-month'],
                'unique_together': {('employee', 'month')},
            },
        ),
        migrations.CreateModel(
            name='Deduction',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('deduction_type', models.CharField(choices=[('tax', 'ضريبة / Tax'), ('insurance', 'تأمين / Insurance'), ('loan', 'قرض / Loan'), ('other', 'أخرى / Other')], max_length=20, verbose_name='نوع الخصم / Deduction Type')),
                ('amount', models.DecimalField(decimal_places=2, max_digits=10, validators=[django.core.validators.MinValueValidator(Decimal('0.01'))], verbose_name='المبلغ / Amount')),
                ('description', models.TextField(blank=True, null=True, verbose_name='الوصف / Description')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('salary', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='deductions', to='payroll.salary', verbose_name='الراتب / Salary')),
            ],
            options={
                'verbose_name': 'خصم / Deduction',
                'verbose_name_plural': 'الخصومات / Deductions',
            },
        ),
    ]

