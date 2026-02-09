from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('invoices', '0002_remove_invoice_status'),
    ]

    operations = [
        migrations.AddField(
            model_name='invoice',
            name='hotel_choice',
            field=models.CharField(choices=[('hotel1', 'فندق 1 / Hotel 1'), ('hotel2', 'فندق 2 / Hotel 2')], default='hotel1', max_length=20, verbose_name='الفندق / Hotel'),
        ),
    ]
