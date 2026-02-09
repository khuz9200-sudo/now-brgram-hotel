# Generated migration

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('reservations', '0001_initial'),
    ]

    operations = [
        # Remove index on status field first
        migrations.RemoveIndex(
            model_name='reservation',
            name='reservation_status_f1a03a_idx',
        ),

        # Remove old fields
        migrations.RemoveField(
            model_name='reservation',
            name='status',
        ),
        migrations.RemoveField(
            model_name='reservation',
            name='payment_status',
        ),
        migrations.RemoveField(
            model_name='reservation',
            name='paid_amount',
        ),

        # Add payment_method field
        migrations.AddField(
            model_name='reservation',
            name='payment_method',
            field=models.CharField(
                choices=[
                    ('cash', 'نقداً / Cash'),
                    ('visa', 'فيزا / Visa'),
                    ('bank_transfer', 'تحويل بنكي / Bank Transfer')
                ],
                default='cash',
                max_length=20,
                verbose_name='طريقة الدفع / Payment Method'
            ),
        ),
    ]

