# Generated migration - Add database indexes for invoice performance

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('invoices', '0010_alter_invoice_hotel_choice'),
    ]

    operations = [
        # Add index on invoice_date for faster filtering (fixes server hang on old invoices)
        migrations.AlterField(
            model_name='invoice',
            name='invoice_date',
            field=models.DateField(
                db_index=True,
                default='django.utils.timezone.now',
                verbose_name='تاريخ الفاتورة / Invoice Date'
            ),
        ),
        # Add composite index for common queries
        migrations.AddIndex(
            model_name='invoice',
            index=models.Index(
                fields=['-invoice_date', '-invoice_number'],
                name='idx_invoices_date_num'
            ),
        ),
        migrations.AddIndex(
            model_name='invoice',
            index=models.Index(
                fields=['invoice_date'],
                name='idx_invoices_date'
            ),
        ),
    ]
