from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('reservations', '0009_fix_check_in_date_only_values'),
    ]

    operations = [
        migrations.AddField(
            model_name='reservation',
            name='booking_type',
            field=models.CharField(
                choices=[('night', 'ليلة / Night'), ('hourly_5', '5 ساعات / 5 Hours')],
                default='night',
                max_length=20,
                verbose_name='نوع الحجز / Booking Type',
            ),
        ),
        migrations.AddField(
            model_name='reservation',
            name='planned_check_out_at',
            field=models.DateTimeField(
                blank=True,
                null=True,
                verbose_name='وقت انتهاء الحجز (بالساعات) / Hourly Planned End',
            ),
        ),
    ]
