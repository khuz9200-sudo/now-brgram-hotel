from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        ('reservations', '0004_update_checkin_datetime'),
    ]

    operations = [
        migrations.AddField(
            model_name='reservation',
            name='modified_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='تاريخ آخر تعديل / Last Modified At'),
        ),
        migrations.AddField(
            model_name='reservation',
            name='modified_by',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='modified_reservations', to=settings.AUTH_USER_MODEL, verbose_name='آخر تعديل بواسطة / Last Modified By'),
        ),
        migrations.CreateModel(
            name='ReservationEditLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('edited_at', models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التعديل / Edited At')),
                ('note', models.CharField(blank=True, max_length=255, null=True, verbose_name='ملاحظة / Note')),
                ('edited_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reservation_edit_logs', to=settings.AUTH_USER_MODEL, verbose_name='تم التعديل بواسطة / Edited By')),
                ('reservation', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='edit_logs', to='reservations.reservation', verbose_name='الحجز / Reservation')),
            ],
            options={
                'verbose_name': 'سجل تعديل الحجز / Reservation Edit Log',
                'verbose_name_plural': 'سجلات تعديل الحجوزات / Reservation Edit Logs',
                'ordering': ['-edited_at'],
            },
        ),
    ]
